"""独立数据库下测试服务边界、持久化与收款竞争。"""
from concurrent.futures import ThreadPoolExecutor
import contextlib, http.client, json, tempfile, threading, unittest
from pathlib import Path
import server

class ShopService(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=server.DB
        server.DB=Path(self.tmp.name)/'store.sqlite'
        server.init()
    def tearDown(self):
        server.DB=self.old
        self.tmp.cleanup()
    def run_action(self,a,d=None,admin=False,dev='one'):
        return server.run(a,d or {},dev,admin,0)
    def test_guest_api_limit(self):
        for a in ['menu.save','notify','summary','reviews.get','reviews.import','ledger.voice','ledger.add','ledger.get','network','advance']:
            with self.assertRaises(PermissionError):self.run_action(a)
    def test_double_pay_and_restart(self):
        self.run_action('join')
        order={'items':[dict(id=1,price=1800,name='鱼籽炸酱面',qty=1)],'mode':'堂食','total':1800,'nonce':'testing7654321'}
        with ThreadPoolExecutor(max_workers=4) as pool:
            replies=list(pool.map(lambda _:self.run_action('order',order),range(4)))
        self.assertEqual([x['id'] for x in replies],[1]*4)
        def advance(status):
            try:self.run_action('advance',dict(id=1,status=status),True)
            except ValueError:return False
            return True
        advance('cooking');advance('ready')
        with ThreadPoolExecutor(max_workers=3) as pool:
            self.assertEqual(sum(pool.map(advance,['done']*3)),1)
        server.init()
        self.assertEqual(self.run_action('mine')['member']['points'],18)
        self.assertEqual(self.run_action('mine',dev='two')['orders'],[])
        self.assertEqual(self.run_action('ledger.get',admin=True)['daily']['sell'],1800)
        self.assertEqual(len(self.run_action('reviews.get',admin=True)['rows']),50)
    def test_bad_total_doesnt_lose_voucher(self):
        from datetime import date
        self.run_action('join',{'birth':date.today().month})
        order={'items':[dict(id=5,price=1200,name='财鱼烧麦',qty=1)],'mode':'打包','total':1,'nonce':'testing7654321','use':'birthday'}
        with self.assertRaises(ValueError):self.run_action('order',order)
        self.assertTrue(self.run_action('mine')['member']['voucher'])
    def test_http_guards(self):
        httpd=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        t=threading.Thread(target=httpd.serve_forever,daemon=True)
        t.start()
        try:
            def fetch(method,path,headers={}):
                with contextlib.closing(http.client.HTTPConnection(*httpd.server_address,timeout=5)) as h:
                    h.request(method,path,json.dumps({'action':'summary','data':{}}) if method=='POST' else None,headers)
                    r=h.getresponse();r.read()
                    return r.status
            self.assertEqual(fetch('GET','/owner'),200)
            self.assertEqual(fetch('GET','/../store.py'),404)
            self.assertEqual(fetch('GET','/',{'Host':'example.invalid'}),403)
            base={'Content-Type':'application/json','X-TXJ':'1'}
            self.assertEqual(fetch('POST','/api',base),403)
            self.assertEqual(fetch('POST','/api',dict(base,**{'X-Owner':'1'})),200)
            self.assertEqual(fetch('POST','/api',dict(base,**{'X-Owner':'1','Origin':'https://example.invalid'})),403)
        finally:
            httpd.shutdown();httpd.server_close();t.join()
