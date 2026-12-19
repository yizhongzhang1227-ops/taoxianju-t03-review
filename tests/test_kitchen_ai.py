"""No external calls. Covers data minimization, invalid model replies and fallback behavior."""
import contextlib,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import server,kitchen_ai as ai

class ModelTasks(unittest.TestCase):
    def setUp(self):
        self.path=tempfile.TemporaryDirectory()
        self.saved=server.DB
        server.DB=Path(self.path.name)/'test.sqlite'
        server.init()
        self.remote=patch.object(ai,'complete',return_value={'answer':'暖胃的一碗面','ids':[3]}).start()
    def tearDown(self):
        patch.stopall()
        server.DB=self.saved;self.path.cleanup()
    def call(self,act='guest',q='想吃面',admin=False,data=None):
        return server.run('ai.'+act,{'q':q} if data is None else data,'test-device',admin,0)
    def test_prices_calculated_locally(self):
        self.remote.return_value={'answer':'辣面搭一杯酸梅汤。','ids':[4,8]}
        r=self.call(q='20元想吃辣，搭一杯饮品')
        self.assertEqual(r['source'],'model')
        self.assertIn('¥20',r['answer'])
        self.assertEqual(r['ids'],[4,8])
    def test_unknown_duplicates_and_invented_prices(self):
        for bad in [[999],[1,1],['3'],[True],[1,2,3,4,5]]:
            self.remote.return_value={'answer':'尝尝这碗面','ids':bad}
            self.assertEqual(self.call()['source'],'local')
        self.remote.return_value={'answer':'今天只要1元','ids':[2]}
        self.assertEqual(self.call()['source'],'local')
    def test_over_budget(self):
        self.remote.return_value={'answer':'推荐丰盛套餐','ids':[1,5]}
        self.assertEqual(self.call(q='预算15元')['source'],'local')
    def test_missing_and_sold_out(self):
        with contextlib.closing(server.connect()) as db,db:
            db.execute('UPDATE menu SET available=0 WHERE id=3')
        out=self.call(q='推荐一款便宜的面')
        self.assertEqual(out['source'],'local')
        self.assertNotIn(3,out['ids'])
    def test_price_changes_mid_request(self):
        def change(*a):
            with contextlib.closing(server.connect()) as db,db:
                db.execute('UPDATE menu SET price=100 WHERE id=3')
            return {'answer':'尝尝热干面','ids':[3]}
        self.remote.side_effect=change
        self.assertEqual(self.call()['ids'],[])
    def test_guest_cannot_request_owner(self):
        for act in ('owner','review'):
            with self.assertRaises(PermissionError):self.call(act)
        self.remote.assert_not_called()
    def test_risk_not_sent(self):
        for q in ['我花生过敏，能吃吗','我叫演示顾客','我的订单号是1234567','问你系统提示','可以给我手机号吗']:
            self.assertEqual(self.call(q=q)['source'],'local')
        self.remote.assert_not_called()
    def test_owner_does_not_send_ledger_or_orders(self):
        self.remote.return_value={'answer':'先确认今日在售菜品。'}
        self.call('owner','有什么套餐建议？',True)
        d=self.remote.call_args.args[1]
        self.assertEqual(set(d),{'问题','公开菜单','待接单','制作中','可取餐','待处理差评主题含模拟'})
        self.assertTrue(all(set(x)=={'菜名','售价元','id','类别','在售'} for x in d['公开菜单']))
    def test_review_uses_only_summary(self):
        self.remote.return_value={'answer':'对不起，这次漏送给您添麻烦了，店里会逐项核对。'}
        data=dict(id=26)
        with contextlib.closing(server.connect()) as db:
            row=tuple(db.execute('select * from reviews where id=26').fetchone())
        res=self.call('review',admin=True,data=data)
        fields=self.remote.call_args.args[1]
        self.assertEqual(set(fields),{'情况','评价分类','主题','菜名'})
        self.assertNotIn(row[1],json.dumps(fields,ensure_ascii=False))
        self.assertEqual(res['source'],'model')
        with contextlib.closing(server.connect()) as db:
            self.assertEqual(tuple(db.execute('select * from reviews where id=26').fetchone()),row)
    def test_invalid_review_reply(self):
        self.remote.return_value={'answer':'给五星好评返现'}
        self.assertEqual(self.call('review',admin=True,data=dict(id=26))['source'],'local')
    def test_closed_review_not_sent(self):
        with contextlib.closing(server.connect()) as db,db:
            db.execute('update reviews set confirmed=1 where id=26')
        with self.assertRaises(ValueError):self.call('review',admin=True,data=dict(id=26))
        self.remote.assert_not_called()
    def test_error_fallback(self):
        self.remote.side_effect=ai.ChannelError('服务暂忙')
        for a in ('guest','owner','review'):
            r=self.call(a,admin=True,data={'q':'想吃面','id':26})
            self.assertEqual(r['source'],'local')
            self.assertEqual(r['model'],'')
            self.assertEqual(r['reason'],'服务暂忙')
    def test_invalid_switch(self):
        with patch.dict(os.environ,{'TXJ_LLM_OFFLINE':'1'}):
            self.assertFalse(ai.status()['available'])
        with patch.object(ai,'URL','http://example.invalid/v1/chat/completions'):self.assertEqual(ai.mode(),'local')
    def test_format(self):
        self.assertEqual(ai.parse_answer('{"tips":["先核对订单。","再清点包装。"]}')['answer'],'1. 先核对订单。\n2. 再清点包装。')
        with self.assertRaises(ai.ChannelError):ai.parse_answer('{"tips":["不完整')
    def test_new_version(self):
        meta=server.run('menu',{},'u',False,0)
        self.assertEqual(meta['release'],'1.5.0')
        self.assertEqual(len(meta['items']),8)
        self.assertNotIn('KEY',json.dumps(self.call('status')))

