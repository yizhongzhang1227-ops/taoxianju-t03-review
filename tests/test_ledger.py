"""Offline fixtures. Audio recognition is measured separately in docs/18.md."""
import json
import sqlite3
import unittest
from datetime import date,timedelta

import ledger
import store


class LedgerCase(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.row_factory=sqlite3.Row
        self.addCleanup(self.db.close)
        store.init(self.db,False)
        ledger.init(self.db)
        self.today = date.today()
        self.yday = str(self.today-timedelta(days=1))
        self.entry=dict(kind='sell',name='热干面',qty=3,unit='碗',amount=2400,token='invoice-001')

    def call(self,action='get',**args):
        return ledger.handle(self.db,'ledger.'+action,args)

    def test_number_spoken(self):
        for text,qty in [('两百零四',204),('十二',12),('四百二十',420),('10.5',10.5),('三点五',3.5),('二万三千',23000)]:
            with self.subTest(text=text):
                self.assertEqual(ledger.number(text),qty)

    def test_sales(self):
        self.assertEqual(self.call('parse',text='今天卖了十二碗鱼籽炸酱面，一共二百一十六元')['amount'],21600)
        self.assertEqual(self.call('parse',text='卖出热干面三碗，每碗九元')['amount'],2700)
        self.assertEqual(self.call('parse',text='卖了两份财鱼烧麦')['amount'],2400)
        self.assertEqual(self.call('parse',text='卖了两碗蟹黄鱼籽炸酱面')['amount'],5200)

    def test_aliases(self):
        for phrase,product in [('柴鱼烧买','财鱼烧麦'),('财鱼烧梅','财鱼烧麦'),('财鱼烧卖','财鱼烧麦'),('香菇烧梅','香菇烧麦'),('香菇烧卖','香菇烧麦'),('鱼子酱拌面','鱼籽炸酱面'),('蟹黄鱼子酱拌面','蟹黄鱼籽炸酱面')]:
            with self.subTest(phrase=phrase):
                entry=self.call('parse',text='卖了三份'+phrase)
                self.assertEqual(entry['amount'],3*ledger.MENU[product])
                self.assertEqual(entry['name'],product)

    def test_dumpling_supplies(self):
        for i,name in enumerate(('香菇烧麦','财鱼烧梅','财鱼烧卖')):
            self.call('add',repeat=True,**{**self.entry, 'name':name, 'qty':2, 'unit':'份', 'token':'dumpling-%d'%i})
        r=self.call()
        self.assertEqual((r['dumplings'],r['rice']),(6,360))
        self.assertEqual({a['name']:a['want'] for a in r['advice']},{'香菇烧麦':2,'财鱼烧麦':4})

    def test_demo_catalog(self):
        self.assertEqual(dict(self.db.execute('SELECT name,price FROM menu')),ledger.MENU)
        sample_prices={r['name']:r['amount']//r['qty'] for r in ledger.samples(self.today) if r['kind']=='sell'}
        self.assertEqual(sample_prices,ledger.MENU)

    def test_purchases(self):
        row=self.call('parse',text='进了三点五斤黄瓜，花了十四元')
        self.assertEqual((row['name'], row['kind'], row['qty'], row['unit'], row['amount']),('黄瓜','buy',3.5,'斤',1400))

    def test_changed_price(self):
        self.db.execute("update menu set price=1350 where name='热干面'")
        self.assertEqual(self.call('parse',text='卖了三碗热干面')['amount'],4050)

    def test_reject(self):
        for text in ['卖了两份烧麦','卖了两个财鱼烧麦','进了三斤黄瓜','卖了五碗面','采购了食合鸡蛋，一共120元','卖了十碗热干面，卖了两份财鱼烧麦','昨天卖了八碗热干面']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.call('parse',text=text)

    def test_no_write_when_parsing(self):
        self.call('parse',text='卖了三碗热干面')
        self.assertEqual(self.call()['rows'],[])

    def test_duplicate_and_void(self):
        result=self.call('add',**self.entry)
        self.assertTrue(self.call('add',**self.entry)['replayed'])
        self.entry['token']='invoice-002'
        self.assertTrue(self.call('add',**self.entry)['duplicate'])
        self.assertEqual(self.call()['daily']['sell'],2400)
        self.call('add',repeat=True,**self.entry)
        self.assertEqual(self.call()['daily']['sell'],4800)
        self.call('void',id=result['id'])
        self.assertEqual(self.call()['daily']['sell'],2400)
        with self.assertRaises(ValueError):self.call('void',id=result['id'])

    def test_invalid_manual(self):
        for patch in [dict(qty=True),dict(amount=0),dict(amount=-1),dict(qty=0),dict(unit=''),dict(token=''),dict(name=' ')]:
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                self.call('add',**{**self.entry,**patch})

    def test_report_and_order_settlement(self):
        self.call('add',**self.entry)
        self.call('add',**{**self.entry,'name':'黄瓜','kind':'buy','amount':1630,'token':'invoice-002'})
        sale=json.dumps([dict(name='蟹黄鱼籽炸酱面',qty=2,price=2600)])
        for status in ('new','cooking','ready','cancel','done'):
            self.db.execute("INSERT INTO orders(created,paid,status,total,items) VALUES(?,?,?,?,?)",(self.yday,str(self.today),status,4700,sale))
        r=self.call()
        self.assertEqual(r['daily'],dict(sell=7100,buy=1630))
        self.assertEqual(r['daily'],r['week'])
        self.assertEqual(self.call(day=self.yday)['daily']['sell'],0)
        self.assertEqual(r['roe'],40)
        self.assertEqual(r['noodles'],900)
        self.assertEqual(len(r['rows']),3)

    def test_samples(self):
        self.assertEqual(len({r['day'] for r in ledger.samples(self.today)}),30)
        r=self.call(day=self.yday,demo=True)
        self.assertEqual(len(r['days']),7)
        self.assertEqual(len(r['rows']),11)
        self.assertEqual(self.call(day=self.yday)['rows'],[])
        for key in ('sell','buy'):
            self.assertEqual(r['week'][key],sum(x['amount'] for x in ledger.samples(self.today) if x['day'] in r['days'] and x['kind']==key))

    def test_weather(self):
        sun=self.call(weather='晴天',demo=True)
        rain=self.call(weather='大雨',demo=True)
        self.assertGreater(sun['noodles'],rain['noodles'])
        self.assertEqual(sun['week'],rain['week'])
        self.assertEqual(self.call()['advice'],[])
        with self.assertRaises(ValueError):self.call(weather='未知')

    def test_invalid_recording(self):
        with self.assertRaises(ValueError):self.call('voice',pcm='not a wav')
        with self.assertRaises(ValueError):self.call('voice',pcm='a'*810000)

    def test_alias_conflicting_menu_prices(self):
        self.db.execute("UPDATE menu SET name='财鱼烧梅',price=1350 WHERE id=5")
        self.assertEqual(self.call('parse',text='卖了两份财鱼烧麦')['amount'],2700)
        self.db.execute("INSERT INTO menu(name,price) VALUES ('财鱼烧麦',1200)")
        for word in ('财鱼烧卖','财鱼烧梅','财鱼烧麦'):
            with self.subTest(word=word):
                with self.assertRaisesRegex(ValueError,'多个菜单价'):
                    self.call('parse',text='卖了两份'+word)
                self.assertEqual(self.call('parse',text='卖了两份'+word+'，收入二十五元')['amount'],2500)

    def test_history_display_no_repricing(self):
        day=str(self.today)
        old=json.dumps([dict(name='财鱼烧梅',qty=1,price=1150)],ensure_ascii=False)
        self.db.execute("INSERT INTO orders(created,paid,status,total,items) VALUES(?,?,'done',1150,?)",(day,day,old))
        self.db.execute("""INSERT INTO txj_ledger(day,kind,name,qty,unit,amount,token)
            VALUES (?,'sell','香菇烧梅',2,'份',1800,'old-0001')""",(day,))
        self.db.execute("UPDATE menu SET price=1900 WHERE id IN (5,6)")
        row=self.call()
        self.assertEqual(row['daily']['sell'],2950)
        self.assertEqual([item['name'] for item in row['rows']],['香菇烧麦','财鱼烧麦 × 1'])
        self.assertEqual(row['rice'],180)
        self.assertEqual(self.db.execute('SELECT items FROM orders').fetchone()[0],old)
        self.assertEqual(self.db.execute('SELECT name FROM txj_ledger').fetchone()[0],'香菇烧梅')
        repeat=self.call('add',name='香菇烧麦',kind='sell',qty=2,unit='份',amount=1800,token='new-0010')
        self.assertTrue(repeat['duplicate'])

    def test_payment_to_weekly_supply(self):
        # Kitchen → discount-adjusted payment → ledger. The expected totals below
        # are fixed independent of report(), including the seven-day boundary.
        member='ledger-test'
        store.handle(self.db,'join',dict(birth=self.today.month),member,False)
        sale=dict(nonce='ledger-0010',mode='打包',use='birthday',total=4300,items=[
            dict(id=1,name='鱼籽炸酱面',price=1800,qty=2),
            dict(id=5,name='财鱼烧麦',price=1200,qty=1)])
        order=store.place(self.db,member,sale)
        self.assertEqual((order['total'],order['discount']),(4300,500))
        for status in ('cooking','ready','done'):
            self.assertEqual(self.call()['daily']['sell'],0)
            store.advance(self.db,dict(id=order['id'],status=status))
        self.call('add',**self.entry)
        self.call('add',kind='buy',name='糯米',qty=2,unit='斤',amount=900,token='ledger-supplies')
        for ago,kind,name,qty,unit,cents in [
            (1,'sell','财鱼烧梅',7,'份',7700),
            (1,'buy','面条',8,'斤',2400),
            (6,'sell','鱼籽炸酱面',4,'碗',6800),
            (7,'sell','鱼籽炸酱面',99,'碗',178200)]:
            self.db.execute('INSERT INTO txj_ledger(day,kind,name,qty,unit,amount) VALUES(?,?,?,?,?,?)',
                (str(self.today-timedelta(days=ago)),kind,name,qty,unit,cents))
        # Daily: 43 + 24 - 9. Week adds 77 - 24 + 68. The last 99 bowls are excluded.
        for weather,wants,grams in [('晴天',(3,3,2),(900,60,180)),('大雨',(2,2,1),(540,40,120))]:
            with self.subTest(weather=weather):
                r=self.call(weather=weather)
                self.assertEqual(r['daily'],{'sell':6700,'buy':900})
                self.assertEqual(r['week'],{'sell':21200,'buy':3300})
                self.assertEqual(r['observed'],3)
                self.assertEqual({x['name']:x['want'] for x in r['advice']},
                                 dict(zip(('鱼籽炸酱面','财鱼烧麦','热干面'),wants)))
                self.assertEqual((r['noodles'],r['roe'],r['rice']),grams)

    def test_homophone_requires_matching_spoken_total(self):
        draft=self.call('parse',text='卖了鱼糊粉酒碗，收入九十元')
        self.assertEqual((draft['name'],draft['qty'],draft['amount']),('鱼糊粉',9,9000))
        self.assertIn('请核对',draft['source'])
        for line in ('卖了鱼糊粉酒碗','卖了鱼糊粉酒碗，每碗九十元','卖了鱼糊粉酒碗，收入八十元',
                     '卖了酒碗酸梅汤，一共五十四元','进了鱼糊粉酒碗，花了九十元'):
            with self.subTest(line=line),self.assertRaises(ValueError):
                self.call('parse',text=line)
        self.db.execute("UPDATE menu SET price=1100 WHERE name='鱼糊粉'")
        with self.assertRaises(ValueError):
            self.call('parse',text='卖了鱼糊粉酒碗，收入九十元')
        self.assertEqual(self.call()['rows'],[])
