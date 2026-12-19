"""Run from project root: python3 -m unittest discover -s tests -p test_reviews.py -v"""
import unittest, sqlite3
import reviews as v

# 与预装演示集无逐字重叠，原 30 条合成句用于回归。
LABELED = {
    '好评': ['酱香十足，下次要带同事来。','打包得真好，干净又方便。',
        '没洒出来，谢谢老板。','面很好吃，今天正好赶上活动。','份量足足的，上班族的午饭有着落了！',
        '味道确实不错，准备介绍给室友。','热干面还是那么筋道。','超级喜欢他们家的拌面！',
        '没漏汤，送得挺快的，满意。','炸酱拌匀特别香，值得回购。'],
    '中评': ['中规中矩的一餐。','这价格还可以，饭量大要加份面。','这周有新品吗？',
        '总体一般，可以改进。','有点偏辣了。','不是很惊艳，也不算差。','建议提供儿童份。',
        '下次能否给我带把勺子','米酒还好，酱汁稍微有些淡。','今天口味挺普通的，和附近几家差不多。'],
    '差评': ['味道尚可，包装却漏汤了。','整单等了快一小时。','不推荐，大份也没吃饱。',
        '餐盒都破损了，这让我怎么吃。','怎么又送错餐了啊','本来很喜欢这家，但这次吃到了异物。',
        '面条凉透了完全拌不开。','又少给一份炸酱。','这碗齁得我喝了两杯水。','午饭点的，超时好久才到！']
}

class TestReviews(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.row_factory=sqlite3.Row
        v.init(self.db)
    def tearDown(self):
        self.db.close()
    def call(self,action,**data):return v.handle(self.db,'reviews.'+action,data)
    def rows(self):return self.call('get')['rows']
    def test_classification(self):
        self.assertFalse(set(v.SAMPLES).intersection(s for arr in LABELED.values() for s in arr))
        wrong=[(s,l,v.classify(s)) for l,arr in LABELED.items() for s in arr if v.classify(s)!=l]
        self.assertLessEqual(len(wrong),3,wrong)
    def test_seed(self):
        v.init(self.db)
        self.assertEqual(len(self.rows()),50)
        self.assertEqual(sum(x['confirmed'] for x in self.rows()),0)
        for r in self.rows():
            self.assertTrue(r['reply'])
            self.assertFalse(v.PRIVATE.search(r['reply']))
    def test_redaction(self):
        self.call('import',text='林先生，电话是135 0000 0000，微信 txj_priv，收货地址演示小区3栋，送错了！')
        line=self.rows()[0]
        for word in ('林先生','135','txj_priv','演示小区'):
            self.assertNotIn(word,str(line))
        self.assertEqual(line['sentiment'],'差评')
    def test_alert(self):
        text='面条够劲道\n味道一般吧\n面坨了，太咸！'
        self.assertEqual(self.call('import',text=text),dict(added=3,bad=1))
        self.assertEqual(self.call('import',text=text),dict(added=0,bad=0))
    def test_approve_only(self):
        self.call('save',id=1,reply='感谢反馈。')
        for flag in (None,False,'true',1):
            with self.assertRaises(ValueError):
                self.call('confirm',id=1,reply='谢谢',approve=flag)
        self.assertFalse(any(i['confirmed'] for i in self.rows()))
        self.call('confirm',id=1,reply='感谢反馈。',approve=True)
        for a in ['save','correct','confirm']:
            with self.assertRaises(ValueError):
                self.call(a,id=1,reply='谢谢',sentiment='中评',approve=True)
        self.assertEqual(sum(i['confirmed'] for i in self.rows()),1)
    def test_correct(self):
        self.call('correct',id=1,sentiment='差评')
        row=next(i for i in self.rows() if i['id']==1)
        self.assertEqual(row['sentiment'],'差评')
        self.assertFalse(row['confirmed'])
        self.assertIn('抱歉',row['reply'])
    def test_block(self):
        for s in (' ','请加微信','李小姐您好','号码 136-0000-0000','改好评有奖励','邮箱 demo@example.test','x'*301):
            with self.assertRaises(ValueError):
                self.call('confirm',id=1,reply=s,approve=True)
        for s in ('\n','x'*501,'x\n'*101):
            with self.assertRaises(ValueError):
                self.call('import',text=s)
        self.assertEqual(len(self.rows()),50)
    def test_signal(self):
        before=self.call('signal')
        self.call('import',text='怎么打包的，盒盖破了！')
        after=self.call('signal')
        self.assertEqual(after['count'],before['count']+1)
        self.assertGreater(after['latest'],before['latest'])
        self.call('confirm',id=after['latest'],approve=True,reply='抱歉，我们会检查封口。')
        self.assertEqual(self.call('signal'), before)
    def test_demo_switch(self):
        with sqlite3.connect(':memory:') as db:
            v.init(db,demo=False)
            self.assertEqual(v.handle(db,'reviews.get',{})['rows'],[])

# 单独拟写并预先标注的模拟评价。固定标签后才运行首轮，之后只调规则。
AUDIT50 = {
    '好评': [
        '赶早八来得及，送得飞快！',
        '两碗面一开盖就闻见香，家里人都说好吃。',
        '财鱼烧麦真香，连吃了三个。',
        '蟹黄拌进去太香了，这个组合值得。',
        '香菇烧麦还冒着热气，软糯可口。',
        '给同事带了一份，她已经问我要链接了，推荐！',
        '盒盖卡得严实，一路都没漏。',
        '没想到连送的筷子都单独包了，细节满分。',
        '热干面拌起来特别顺，五星！',
        '老板照顾了我们不吃辣的要求，感谢。',
        '分装的酱没洒，面条有嚼劲，喜欢。',
        '这次送得比预计早十分钟，非常满意。',
        '吃完很舒服，准备明天再点。',
        '出餐够快，鱼糊粉鲜得很。',
        '酸梅汤没有过甜，刚刚好，赞一个！',
        '老街坊常点的味道，百吃不厌呀。',
    ],
    '中评': [
        '整体还行，想要汤再稠一点。',
        '酱包能单独多买一份吗？',
        '香菇烧麦吃起来一般般。',
        '鸡肉的辣度比想象中高，能接受。',
        '第一次吃财鱼馅，没有特别的感觉。',
        '午饭随便对付一下，普通快餐水平。',
        '价格倒也正常，就是选项不太多。',
        '没有之前惊艳，算过得去。',
        '面还好，份量再多一点会更合适。',
        '味道不差，也没有太突出。',
        '建议加个多人份的选项。',
        '烧麦有点凉，热过之后还行。',
        '上午几点可以订第二天的早餐？',
        '辣油和葱花可否分开放。',
        '整体无功无过，和其他店差不多。',
        '一碗面配一杯酸梅汤，普普通通。',
    ],
    '差评': [
        '袋子一打开就一股馊味，根本没敢吃。',
        '面只有半盒，太少了！',
        '居然漏发了整份财鱼烧麦。',
        '备注不加辣，收到还是辣的。',
        '说好半小时，一小时都没送到。',
        '塑料盖子开裂，汤全洒出来了。',
        '我点的是鱼籽，给我送成了热干面。',
        '味道还行，但送来的面坨成一团。',
        '连续两次都少装了烧麦，失望。',
        '酸梅汤忘记放了，钱照收。',
        '第一次吃到这么难吃的热干面。',
        '没给筷子，在外面没法吃。',
        '糯米还是夹生的，一点都不软。',
        '鱼糊粉里有一根头发，麻烦查下。',
        '味道真不错，可是等了五十分钟，冷了。',
        '点的微辣，辣得根本咽不下。',
        '外袋全湿，酱汁还漏到了桌上。',
        '一笼烧麦只收到一半，申请退款。',
    ]
}


# 规则调整后另外写下的 50 例。与首轮及演示数据分开计分，保留误判供复核。
CHECK50 = {
    '好评': [
        '没想到外送的面也这么劲道，吃得很舒坦。',
        '清早一碗鱼糊粉，热乎乎的，真好。',
        '同事第一次来武汉，给这家的鱼籽炸酱面点赞。',
        '这家过早从来没让我失望过！',
        '蟹黄味很浓，已经第三次回购啦。',
        '香菇烧麦口感软糯，打包也干净。',
        '给娃点的那碗不辣，孩子说好吃。',
        '天气这么差也准时送到，多谢师傅。',
        '两份都单独装了小料，够贴心。',
        '酱包开起来很方便，推荐给加班的朋友。',
        '这批鱼籽没有腥味，挺新鲜的。',
        '今天分量足，吃着很过瘾。',
        '热干面的芝麻香太诱人了。',
        '财鱼烧卖还是熟悉的味道，下次带爸妈去店里吃。',
        '餐盒到手没漏，筷子勺子也都有，谢谢。',
        '刚到公司就能吃，出餐很快。',
        '酸梅汤够冰，开胃又清爽。',
    ],
    '中评': [
        '想问一下香菇馅里还放什么？',
        '不算难吃，但没有想象的香。',
        '个人口味偏淡，这碗对我来说略咸。',
        '能不能把两份烧麦拼成一盒？',
        '份量和别的店差不多。',
        '小朋友吃着还行，大人觉得清淡。',
        '没什么大毛病，就是价格偏高了点。',
        '酱的味道中规中矩，面偏硬。',
        '堂食和外卖分量一样吗？',
        '味道可以，包装一般。',
        '给个中评，吃完就忘了味道。',
        '希望明天早点开外卖。',
        '面稍微软了些，酱还可以。',
        '出餐时间正常，没有特别的印象。',
        '大碗不大，小碗不小，就那样。',
        '这个价位算是凑合。',
    ],
    '差评': [
        '财鱼烧麦点了两份，少送了一份！',
        '说了两遍不要葱，还是放了一把进去。',
        '面条里怎么会有塑料碎片？',
        '包装盒边上破了个洞，汤全洒了。',
        '骑手准时到了，可惜米粉已经冷透。',
        '点的是香菇烧麦，却给我装错成财鱼的。',
        '送过来完全结块，拌着费劲。',
        '这口感太硬，根本咬不动。',
        '酸梅汤没送，能不能退钱？',
        '等了四十分钟才到，耽误上课了。',
        '以前一直点，今天这碗酱太油，真的吃不下。',
        '筷子和纸巾一件没给，差评！',
        '热干面有股怪味，没法下咽。',
        '我点了三份，收到的却只有两份。',
        '备注让面酱分装，店家完全没看备注。',
        '长头发缠在鱼糊粉上，太倒胃口。',
        '袋子是干净的，面却煮烂了，不推荐。',
    ]
}

# 冻结本轮分类规则后拟写的新批次，记首次成绩，不按本组误判再调参。
FINAL50 = {
    '好评': [
        '面刚好送到，和早上的咖啡很搭，喜欢！',
        '财鱼烧麦的糯米粒粒分明，真好吃。',
        '吃到一半就想再来一份了。',
        '蟹黄鱼籽那款很香，世上还是好吃的面多。',
        '本来只想随便垫垫，这份香菇烧麦很惊喜。',
        '终于找到一家吃得惯的热干面，必须五星。',
        '汤很鲜，鱼糊粉这回没踩雷。',
        '周末也能这么准时送来，辛苦了。',
        '少放了辣椒正合我意，多谢店家！',
        '点了两碗，妈妈说下回还要这家。',
        '面酱分开很贴心，开会晚了也好拌。',
        '盒饭的外袋扎得很结实，里头一点没洒。',
        '上个月来武汉吃过，这回依然满意。',
        '没有失望，果然值得排队。',
        '这碗炸酱面量足，酱香也够，吃完有精神。',
        '筷子纸巾齐全，五星给这份细心。',
        '鱼籽在嘴里一颗颗的口感绝了。',
        '刚蒸出来的香菇烧麦，吃得出新鲜。',
    ],
    '中评': [
        '没有特别喜欢的，味道普普通通。',
        '酱和面比例稍微调整一下可能更好。',
        '可以再加一个双人份选项吗？',
        '有点偏甜，我个人更爱酸口。',
        '没吃出鱼籽的颗粒感，其他还行。',
        '今天的鱼糊粉和上回差不多。',
        '有机会想试试另一款烧麦。',
        '味道一般，外卖单子上字倒是写得清楚。',
        '份量正常，酱汁有点稀。',
        '今天取餐时间能提前一点吗？',
        '感觉性价比中等，偶尔吃吃没问题。',
        '建议菜单标下辣度，第一次点不太懂。',
        '第一次点这种，算不上好也算不上坏。',
        '汤面和炸酱面的粗细是一样的吗？',
        '包装正常，面条的口感稍硬。',
    ],
    '差评': [
        '晚到了四十分钟，拌面早就凉了。',
        '买了2份香菇烧麦，只送来1份。',
        '袋子里都是汤，餐盒破损严重。',
        '点的财鱼烧麦怎么又给我拿错了？',
        '酱料浓得发苦，没法吃。',
        '完全没有餐具，只能干瞪眼。',
        '今天出餐太慢，午休都快过了。',
        '送到的时候糯米还是夹生，这笼吃不成。',
        '备注免葱，还是放了一堆葱花。',
        '一打开就有异味，已经申请退款。',
        '大份的面也太少，吃不饱。',
        '鱼籽那碗太咸了，喝了好多水。',
        '收到的汤粉里有小石子，店家注意一下。',
        '打包仔细，可惜这次漏发了酸梅汤。',
        '份量足是足，面粘成一块根本挑不开。',
        '连着两次装错口味，真的失望。',
        '吃完肚子疼，想请店家核查一下。',
    ],
}

class IncomingReviewAudit(unittest.TestCase):
    def check_batch(self, batch):
        target={s:k for k,group in batch.items() for s in group}
        self.assertEqual(len(target),50)
        self.assertTrue(set(target).isdisjoint(v.SAMPLES))
        self.assertTrue(set(target).isdisjoint(s for group in LABELED.values() for s in group))
        with sqlite3.connect(':memory:') as db:
            db.row_factory=sqlite3.Row
            v.init(db,demo=False)
            payload={'text':'\n'.join(target)}
            alert=v.handle(db,'reviews.import',payload)
            rows=v.handle(db,'reviews.get',{})['rows']
            signal=v.handle(db,'reviews.signal',{})
            self.assertEqual(len(rows),50)
            self.assertEqual(alert['added'],50)
            self.assertEqual(alert['bad'],signal['count'])
            self.assertEqual(v.handle(db,'reviews.import',payload),dict(added=0,bad=0))
            self.assertEqual(signal,v.handle(db,'reviews.signal',{}))
            self.assertEqual(sum(r['confirmed'] for r in rows),0)
            wrong=[(r['body'],target[r['body']],r['sentiment']) for r in rows
                   if r['sentiment']!=target[r['body']]]
            self.assertLessEqual(len(wrong),5,wrong)
            for r in rows:
                self.assertTrue(r['reply'])
                self.assertNotRegex(r['reply'],r'烧[梅卖]')
                self.assertFalse(v.PRIVATE.search(r['reply']))
    def test_first_fifty(self):
        self.check_batch(AUDIT50)
    def test_second_fifty(self):
        self.assertTrue(set(s for group in AUDIT50.values() for s in group).isdisjoint(
            s for group in CHECK50.values() for s in group))
        self.check_batch(CHECK50)
    def test_third_fifty(self):
        others={s for batch in (AUDIT50,CHECK50) for group in batch.values() for s in group}
        self.assertTrue(others.isdisjoint(s for group in FINAL50.values() for s in group))
        self.check_batch(FINAL50)
    def test_qty_safety_and_negation(self):
        for s in ('点了三份财鱼烧卖，只收到两份。','买2杯酸梅汤，送来1杯'):
            self.assertEqual(v.classify(s),'差评')
            self.assertEqual(v.draft(s,'差评')[0],'漏送错送')
        self.assertFalse(v.missing_serving('订了三盒，收到三盒。'))
        self.assertFalse(v.missing_serving('点了两份，收到了两份。'))
        self.assertEqual(v.classify('没有让人失望，打包很干净。'),'好评')
        self.assertEqual(v.classify('上次很好，这次发现有玻璃渣！'),'差评')
        self.assertEqual(v.draft('漏送了汤，还发现塑料碎片。','差评')[0],'食安')
    def test_names_and_existing_database(self):
        with sqlite3.connect(':memory:') as db:
            db.row_factory=sqlite3.Row
            v.init(db)
            self.assertEqual(len(v.SAMPLES),50)
            self.assertFalse(any('烧梅' in b for b in v.SAMPLES))
            # 重建旧版行，检查读展示、启动均不写回。
            for rid in [6,15,16,26,28,35]:
                db.execute("""UPDATE reviews SET body=replace(body,'烧麦','烧梅'),
                    topic=replace(topic,'烧麦','烧梅'),reply=replace(reply,'烧麦','烧梅') WHERE id=?""",(rid,))
            db.execute("UPDATE reviews SET reply='店主原稿，想聊聊烧梅。' WHERE id=15")
            db.execute("UPDATE reviews SET confirmed=1,confirmed_at='2026-12-01T00:01:00' WHERE id=16")
            v.add(db,'收到一份烧梅，多谢。','录入')
            all_sql='SELECT * FROM reviews ORDER BY id'
            original=[dict(r) for r in db.execute(all_sql)]
            v.init(db)
            rows={r['id']:r for r in v.handle(db,'reviews.get',{})['rows']}
            self.assertEqual(rows[16],original[15])
            self.assertEqual(rows[51],original[50])
            self.assertEqual(rows[15]['reply'],original[14]['reply'])
            for rid in [6,26,28,35]:
                self.assertIn('烧麦',rows[rid]['body'])
                self.assertNotIn('烧梅',str(rows[rid]))
            self.assertEqual(original,[dict(r) for r in db.execute(all_sql)])
            for key in ['烧梅','烧卖','烧買','烧麥','烧麦']:
                self.assertIn('烧麦',v.draft(key+'好吃','好评')[1])
                self.assertIn('烧麦',v.draft('少给了一份'+key,'差评')[1])
    def test_mock_model_has_no_write_or_raw_review(self):
        # 独立装载模块、替换推理入口，禁止本测试访问任何服务或本机配置。
        import importlib.util,os
        from pathlib import Path
        from unittest.mock import patch
        spec=importlib.util.spec_from_file_location('_offline_review_test',Path(v.__file__).with_name('kitchen_ai.py'))
        ai=importlib.util.module_from_spec(spec)
        with patch.dict(os.environ,{'TXJ_LLM_OFFLINE':'1'},clear=True):
            spec.loader.exec_module(ai)
        ai.status=lambda:{'label':'模拟模型'}
        def connect():
            db=sqlite3.connect('file:test-ai-review?mode=memory&cache=shared',uri=True)
            db.row_factory=sqlite3.Row
            return db
        keep=connect()
        self.addCleanup(keep.close)
        v.init(keep,False)
        v.add(keep,'独立标记不能外传，少给了一份财鱼烧麦。','录入')
        keep.commit()
        before=v.handle(keep,'reviews.get',{})['rows']
        def call(admin=True):
            return ai.handle(connect,'ai.review',{'id':1},'test',admin)
        with patch.object(ai,'complete',return_value={'answer':'抱歉漏送烧麦，我们会核对打包清单。'}) as mock:
            with self.assertRaises(PermissionError):call(False)
            mock.assert_not_called()
            self.assertEqual(call()['source'],'model')
            sent=mock.call_args[0][1]
            self.assertNotIn('独立标记不能外传',str(sent))
            self.assertNotIn('少给了一份',str(sent))
            self.assertEqual(v.handle(keep,'reviews.get',{})['rows'],before)
            mock.return_value={'answer':'请加微信，有偿好评。'}
            self.assertEqual(call()['source'],'local')
            self.assertEqual(v.handle(keep,'reviews.get',{})['rows'],before)
            v.handle(keep,'reviews.save',{'id':1,'reply':'抱歉，我们会跟进核对。'})
            keep.commit()
            self.assertEqual(v.handle(keep,'reviews.signal',{})['count'],1)
            v.handle(keep,'reviews.confirm',{'id':1,'reply':'抱歉，我们会跟进核对。','approve':True})
            keep.commit()
            self.assertEqual(v.handle(keep,'reviews.signal',{})['count'],0)
            mock.reset_mock()
            with self.assertRaises(ValueError):call()
            mock.assert_not_called()

def report_batch(name,batch):
    expected={s:label for label,group in batch.items() for s in group}
    with sqlite3.connect(':memory:') as db:
        db.row_factory=sqlite3.Row
        v.init(db,demo=False)
        v.handle(db,'reviews.import',{'text':'\n'.join(expected)})
        results=v.handle(db,'reviews.get',{})['rows']
        mistakes=[(r['id'],expected[r['body']],r['sentiment']) for r in results
                  if expected[r['body']]!=r['sentiment']]
        flagged=sum(r['sentiment']==v.NEG for r in results)
        found=sum(r['sentiment']==expected[r['body']]==v.NEG for r in results)
        correct=len(results)-len(mistakes)
        print(f'{name}  {correct}/{len(expected)}  {correct/len(expected):.0%}  '
              f'差评识别 {found}/{len(batch[v.NEG])}  提醒 {flagged} 条')
        for i,y,t in sorted(mistakes):
            print(f'  第 {i} 条  预标 {y}  预测 {t}')

if __name__=='__main__':
    for label,group in [('原回归',LABELED),('首批回归',AUDIT50),('第二批回归',CHECK50),('冻结后复验',FINAL50)]:
        report_batch(label,group)
