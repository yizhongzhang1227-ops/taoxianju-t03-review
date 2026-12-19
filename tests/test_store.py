import sqlite3,unittest
from datetime import datetime
import store
class Shop(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.row_factory=sqlite3.Row
        store.init(self.db)
        self.d={'items':[dict(id=1,price=1800,name='鱼籽炸酱面',qty=1)],'mode':'堂食','seat':'06','total':1800,'nonce':'xyz1234567890'}
    def tearDown(self): self.db.close()
    def call(self,a,d=None,dev='aa',admin=True):
        with self.db:return store.handle(self.db,a,d or {},dev,admin)
    def step(self,s,i=1):return self.call('advance',dict(status=s,id=i))
    def test_price(self):
        self.d['items'][0]['price']=10
        with self.assertRaises(ValueError):self.call('order',self.d)
    def test_update(self):
        x=self.call('menu')['items'][0];x.update(price=1950,available=True)
        self.call('menu.save',x)
        with self.assertRaises(ValueError):self.call('order',self.d)
        x.update(available=False,price=1800)
        self.call('menu.save',x)
        with self.assertRaises(ValueError):self.call('order',self.d)
    def test_idempotence(self):
        for _ in range(3):self.assertEqual(self.call('order',self.d)['id'],1)
        self.assertEqual(len(self.call('mine')['orders']),1)
        self.assertEqual(len(self.call('mine',dev='b')['orders']),0)
    def test_workflow(self):
        self.call('join')
        self.call('order',self.d)
        with self.assertRaises(ValueError):self.step('done')
        for s in ('cooking','ready','done'):self.step(s)
        with self.assertRaises(ValueError):self.step('done')
        self.assertEqual(self.call('mine')['member']['points'],18)
        self.d.update(use='points',total=1700,nonce='xxx1234567890')
        self.call('order',self.d)
        self.assertEqual(self.call('mine')['member']['points'],8)
        self.step('cancel',2)
        self.assertEqual(self.call('mine')['member']['points'],18)
    def test_birthday(self):
        self.call('join',dict(birth=datetime.now().month))
        self.d.update(use='birthday',total=1300)
        self.call('order',self.d)
        self.d.update(nonce='xxxx234567890')
        with self.assertRaises(ValueError):self.call('order',self.d)
        self.step('cancel')
        self.call('order',self.d)
        self.assertFalse(self.call('mine')['member']['voucher'])
    def test_consent(self):
        self.call('join')
        body=dict(approve=True,body='今日有面')
        self.assertEqual(self.call('notify',body)['count'],0)
        self.call('consent',dict(allow=True))
        self.assertEqual(self.call('notify',body)['count'],1)
        self.call('consent',dict(allow=False))
        body.update(body='今日有面有汤')
        self.assertEqual(self.call('notify',body)['count'],0)
        self.assertEqual(len(self.call('mine')['member']['messages']),1)
    def test_recommend(self):
        self.assertEqual(self.call('suggest',{'q':'想吃清淡的'})['ids'][0],5)
        self.assertEqual(self.call('suggest',{'q':'花生过敏能吃吗'})['ids'],[])
    def test_signatures(self):
        self.assertEqual(self.call('suggest',{'q':'招牌怎么搭'})['ids'],[1,5])
        self.assertEqual(self.call('suggest',{'q':'财鱼烧卖'})['ids'],[5])
    def test_boundary(self):
        for a in ('advance','menu.save','summary','notify'):
            with self.assertRaises(PermissionError):self.call(a,admin=False)
