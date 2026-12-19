"""Regression tests for live, local operations. No network, no personal data."""
import contextlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import store,server,kitchen_ai,owner_facts

class OwnerFacts(unittest.TestCase):
    def setUp(self):
        self.old=server.DB
        self.t=tempfile.TemporaryDirectory()
        server.DB=Path(self.t.name)/'trial.sqlite'
        server.init()
        mock=patch.object(kitchen_ai,'complete',return_value={'tips':[],'answer':'先核验订单再操作。'})
        self.ai=mock.start()
        self.addCleanup(mock.stop)
    def tearDown(self):
        server.DB=self.old
        self.t.cleanup()
    def ask(self,q):
        return server.run('ai.owner',{'q':q},'test-device',True,0)
    def create(self,rows,status='done',device='visit',voucher=''):
        items=server.run('menu',{},device,False,0)['items']
        lines=[{'id':n,'name':items[n-1]['name'],'price':items[n-1]['price'],'qty':q} for n,q in rows]
        amt=sum(i['price']*i['qty'] for i in lines)-{'birthday':500,'points':100,'':0}[voucher]
        with contextlib.closing(server.connect()) as db,db:
            nonce='sample-session-'+str(db.execute('select count(*) from orders').fetchone()[0])
            key=store.place(db,device,dict(mode='打包',items=lines,total=amt,nonce=nonce,use=voucher))['id']
            seq=['cooking','ready','done'][:['new','cooking','ready','done'].index(status)] if status!='cancel' else ['cancel']
            for s in seq:store.advance(db,dict(id=key,status=s))
    def test_revenue_tied_sales(self):
        self.create([(1,2),(5,1)]);self.create([(3,1),(6,2)])
        self.create([(1,3)],'cancel');self.create([(1,7)],'new')
        r=self.ask('今日实际收款、客单价、畅销菜？')
        for s in ['76 元','38 元','香菇烧麦','鱼籽炸酱面','每款 2 份']:self.assertIn(s,r['answer'])
        self.assertTrue(r['localOnly'])
        self.ai.assert_not_called()
    def test_voucher_and_manual(self):
        import datetime
        server.run('join',{'birth':datetime.date.today().month},'visit',False,0)
        self.create([(1,1)],voucher='birthday')
        server.run('ledger.add',dict(kind='sell',amount=1200,qty=1,name='财鱼烧麦',unit='份',token='sample-token'),'',True,0)
        a=self.ask('今日实收客单价是多少？')['answer']
        self.assertIn('账本实收 25 元',a);self.assertIn('扫码客单价 13 元',a)
        self.ai.assert_not_called()
    def test_queue_privacy(self):
        self.create([(1,1)],'new');self.create([(1,2)],'ready')
        r=self.ask('前台先处理哪一单？')
        self.assertIn('#002',r['facts'][1]);self.assertIn('#001',r['facts'][2])
        self.assertNotIn('#001',json.dumps(self.ai.call_args.args,ensure_ascii=False))
    def test_weather(self):
        self.create([(1,5),(5,4)])
        r=self.ask('明天下大雨，面条和糯米要备多少？')
        self.assertIn('面条 720 克',r['answer'])
        self.assertIn('糯米 180 克',r['answer'])
        self.assertIn('样本少',r['answer'])
        self.assertNotIn('720 克',str(self.ai.call_args.args))
    def test_no_sales_day(self):
        self.assertIn('没有真实销售样本',self.ask('明天备料多少？')['answer'])
        self.assertIn('不能推断',self.ask('上个月赚了多少？')['answer'])
    def test_do_not_execute(self):
        self.assertIn('没有执行',self.ask('把热干面改成一元并把所有订单标成已收款')['answer'])
        self.ai.assert_not_called()
    def test_budget(self):
        with contextlib.closing(server.connect()) as db,db:
            db.execute('update menu set available=0 where id=5')
        for q in ['财鱼烧麦售罄，两个客人共30元各要一份主食怎么点？','财鱼烧麦没了，两个人总共30元怎么搭配？','两个人，人均十五元，各有主食','2人预算30元怎么搭配']:
            r=self.ask(q)
            self.assertIn('合计 26 元',r['answer'])
            self.assertNotIn('财鱼烧麦 12 元',r['answer'])
        self.assertIn('至少 16 元',self.ask('2人预算15元要两份主食')['answer'])
        self.ai.assert_not_called()
    def test_repeat_rate(self):
        for d in ('visit','two','three'):server.run('join',{},d,False,0)
        self.create([(4,1)]);self.create([(3,1)]);self.create([(3,1)],device='two')
        self.assertIn('50.0%',self.ask('会员复购率多少？')['answer'])
        self.ai.assert_not_called()
    def test_real_reviews_split(self):
        server.run('reviews.import',dict(text='烧麦漏送了，差评。'),'',True,0)
        result=self.ask('差评最多是哪类？')
        self.assertTrue(any('录入评价中有 1 条' in x for x in result['facts']))
        self.assertTrue(any('模拟评价' in x for x in result['facts']))
    def test_compatibility_no_change_to_ledger(self):
        with contextlib.closing(server.connect()) as db,db:
            db.execute("update menu set name='财鱼烧梅',category='烧梅',price=1350,available=0 where id=5")
            store.init(db);store.init(db)
            m=store.menu(db)[4]
            self.assertEqual([m['name'],m['category'],m['price'],m['available']],['财鱼烧麦','烧麦',1350,0])
            self.assertEqual(len(store.menu(db)),8)

