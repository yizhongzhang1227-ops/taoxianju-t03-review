"""Table assignment, separate trial receipts, idempotency and monotonic timestamps."""
from pathlib import Path
import contextlib,sqlite3,tempfile,unittest
import server,store,table_trial

class TableTest(unittest.TestCase):
    def setUp(self):
        self.path=tempfile.TemporaryDirectory()
        self.db=server.DB
        server.DB=Path(self.path.name)/'test.sqlite'
        server.init()
        self.old=server.TRIAL
        self.t=1000.0
        server.TRIAL=table_trial.TimedTable(lambda:self.t)
        self.ticket={'mode':'堂食','nonce':'test-demo-nonce','note':'不加葱','use':'','seat':'A03','scanSeat':'A03',
                     'items':[dict(id=5,name='财鱼烧麦',qty=1,price=1200)],'total':1200}
    def tearDown(self):
        server.TRIAL=self.old
        server.DB=self.db
        self.path.cleanup()
    def call(self,a,d=None,owner=False,device='table-device'):
        return server.run(a,d or {},device,owner,18000)
    def open(self):
        self.key=self.call('trial.start',{'seat':'a03'},True)['trial']
        self.ticket['trial']=self.key
        self.t+=2
        server.TRIAL.land(self.key,'table-device',False)
        self.t+=0.750
        return self.call('trial.open',self.ticket)
    def paid(self):
        with contextlib.closing(server.connect()) as db:
            return db.execute('SELECT count(*) FROM orders').fetchone()[0]
    def test_normalize(self):
        self.assertEqual(store.table_number(' a03 '),'A03')
        self.assertEqual(store.table_number('08'),'08')
        self.assertEqual(store.table_number(''),'')
        for source in [' ','ABCDEFGH3','A&5','<script>',None,False,95,'ß']:
            with self.assertRaises(ValueError):store.table_number(source,True)
    def test_ordinary_wrong_seat(self):
        with self.assertRaises(ValueError):self.call('order',dict(self.ticket,seat='A01'))
        self.assertEqual(self.paid(),0)
    def test_takeout(self):
        result=self.call('order',dict(self.ticket,mode='打包'))
        self.assertEqual(result['seat'],'')
        self.assertEqual(self.call('summary',owner=True)['orders'][0]['seat'],'')
    def test_guest_denied(self):
        for action in ['trial.state','trial.start','trial.accept','trial.seen','trial.stop']:
            with self.assertRaises(PermissionError):self.call(action,dict(seat='A03'))
    def test_bound(self):
        self.assertEqual(self.open()['seat'],'A03')
        with self.assertRaises(ValueError):self.call('trial.open',self.ticket,device='other')
        with self.assertRaises(PermissionError):self.call('order',self.ticket,device='other')
        with self.assertRaises(PermissionError):self.call('mine',self.ticket,device='other')
        with self.assertRaises(ValueError):self.call('trial.open',dict(self.ticket,seat='A06'))
        self.assertEqual(self.paid(),0)
    def test_trial_not_a_normal_order(self):
        self.open()
        self.call('join')
        a=self.call('order',self.ticket)
        replay=self.call('order',self.ticket)
        self.assertTrue(a['trial'])
        self.assertEqual(a,replay)
        with self.assertRaises(ValueError):self.call('order',dict(self.ticket,nonce='new-different-order'))
        with self.assertRaises(ValueError):self.call('advance',dict(id=a['id'],status='cooking'),True)
        self.assertEqual(self.call('mine')['orders'],[])
        self.assertEqual(self.call('mine',self.ticket)['orders'],[a])
        self.assertEqual(self.paid(),0)
        self.assertEqual(self.call('mine')['member']['points'],0)
        self.assertEqual(self.call('ledger.get',owner=True)['daily']['sell'],0)
    def test_validation(self):
        self.open()
        for amendment in [dict(use='birthday'),dict(mode='打包'),dict(scanSeat='A04'),dict(seat='A04'),dict(total=1),dict(trial='')]:
            with self.assertRaises(ValueError):self.call('order',dict(self.ticket,**amendment))
        with contextlib.closing(server.connect()) as db,db:
            db.execute('UPDATE menu SET available=0 WHERE id=5')
        with self.assertRaises(ValueError):self.call('order',self.ticket)
        self.assertEqual(self.paid(),0)
    def test_once(self):
        self.open()
        t0=self.t
        self.t+=7
        self.call('trial.open',self.ticket)
        a=self.call('order',self.ticket)
        d={'id':a['id'],'trial':self.key}
        self.t+=0.125
        self.call('trial.seen',d,True)
        self.t+=1
        r=self.call('trial.accept',d,True)
        self.assertTrue(r['within'])
        self.assertEqual((r['landed'],r['opened'],r['ordered'],r['seen'],r['accepted']),(2000,2750,9750,9875,10875))
        self.t+=2
        self.assertEqual(self.call('trial.accept',d,True)['accepted'],10875)
        self.assertEqual(len(self.call('trial.state',{},True)['history']),1)
        self.assertEqual(self.call('mine',d)['orders'][0]['status'],'cooking')
    def test_boundary(self):
        for delay,expected in [(60.0,True),(60.001,False)]:
            start=self.t
            self.open()
            a=self.call('order',self.ticket)
            self.t=start+delay
            r=self.call('trial.accept',dict(id=a['id'],trial=self.key),True)
            self.assertEqual(r['within'],expected)
    def test_stale(self):
        self.open()
        self.t+=601
        with self.assertRaises(ValueError):self.call('order',self.ticket)
        self.assertTrue(self.call('trial.state',owner=True)['expired'])
        self.open()
        key=self.key
        self.call('trial.stop',self.ticket,True)
        with self.assertRaises(ValueError):self.call('order',self.ticket)
        self.assertFalse(self.call('trial.state',owner=True)['active'])
        self.open()
        self.assertNotEqual(key,self.key)
        with self.assertRaises(ValueError):self.call('order',dict(self.ticket,trial=key))
    def test_new_code_does_not_hide_unseen_order(self):
        self.open()
        self.call('order',self.ticket)
        with self.assertRaises(ValueError):self.call('trial.start',dict(seat='A01'),True)
        self.assertTrue(self.call('trial.state',owner=True)['active'])

