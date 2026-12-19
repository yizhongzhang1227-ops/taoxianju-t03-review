"""店主只读核算。原始流水、会员和餐票一直留在本机。"""
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import json, re, unicodedata

import ledger, store, reviews

def money(cents):
    value=(Decimal(cents)/100).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
    return f'{value:.2f}'.rstrip('0').rstrip('.')+' 元'

def plan(view,facts,basis,advice='',local=False,focus=''):
    return dict(view=view,facts=facts,basis=basis,advice=advice,localOnly=local,focus=focus)

def sales(db,q):
    day=date.today()
    if '昨天' in q:day-=timedelta(days=1)
    start=day
    if re.search('本周|这周',q):start=day-timedelta(days=day.weekday())
    elif re.search('最近七天|近7天|近七天|过去一周',q):start=day-timedelta(days=6)
    elif '本月' in q:start=day.replace(day=1)
    elif '上月' in q or '上个月' in q:
        day=day.replace(day=1)-timedelta(days=1)
        start=day.replace(day=1)
    elif re.search('去年|上周|上星期|前年|前天|上季|上半年|往年|明天|下个月',q):
        return plan('ledger',['当前只提供今日、昨天、本周、近七天、本月和上月的核算。'],'不替缺失时段估值。','请指定可核对的时间段。',True)
    lo,hi=str(start),str(day+timedelta(days=1))
    period=lo if start==day else lo+' 至 '+str(day)
    orders=db.execute("SELECT total,items FROM orders WHERE status='done' AND paid>=? AND paid<?",(lo,hi)).fetchall()
    receipts=sum(r['total'] for r in orders)
    qty=Counter()
    for r in orders:
        for i in json.loads(r['items']):qty[store.canonical(i['name'])]+=i['qty']
    manual=db.execute('SELECT kind,name,qty,amount FROM txj_ledger WHERE voided=0 AND day>=? AND day<?',(lo,hi)).fetchall()
    off=sum(r['amount'] for r in manual if r['kind']=='sell')
    purchases=sum(r['amount'] for r in manual if r['kind']=='buy')
    for r in manual:
        if r['kind']=='sell':qty[store.canonical(r['name'])]+=r['qty']
    facts=[]
    if not orders and not manual:
        facts.append(period+' 没有已收款订单或有效手记，不能推断实际营业额、客单价或利润。')
    else:
        facts.append(f'{period} 账本实收 {money(receipts+off)}，其中扫码收款 {money(receipts)}、手记销售 {money(off)}。')
        if orders:
            avg=Decimal(receipts)/len(orders)
            facts.append(f'扫码客单价 {money(avg)}（{money(receipts)} ÷ {len(orders)} 单）。')
        else:facts.append('没有已收款扫码订单，不能从手记推算客单价。')
        if qty:
            top=max(qty.values())
            best='、'.join(sorted(k for k,v in qty.items() if v==top))
            facts.append(('并列畅销' if sum(1 for v in qty.values() if v==top)>1 else '销量最高')+f'：{best}，每款 {top:g} 份。')
        if purchases or re.search('成本|进货|支出|利润|赚|净收',q):
            facts.append(f'已记录进货 {money(purchases)}，收支差额 {money(receipts+off-purchases)}。未计房租、人工和存货损耗，不能当作利润。')
    return plan('ledger',facts,'以收款日和手记日期为准，扣除优惠，排除取消、未收款、已作废和模拟流水。','可在「记账备料」按日复核。',True)

def members(db):
    m=db.execute('SELECT count(*),coalesce(sum(visits>0),0),coalesce(sum(visits>1),0),coalesce(sum(consent=1),0) FROM members WHERE demo=0').fetchone()
    rate=(f'{m[2]/m[1]*100:.1f}%' if m[1] else '暂无可计算的复购率')
    return plan('members',[f'非模拟会员 {m[0]} 人，有消费 {m[1]} 人，复购 {m[2]} 人。',f'复购率 {rate}。' if m[1] else '消费会员为 0 人，复购率暂无样本，不能报为 0%。',f'同意站内提醒 {m[3]} 人。'],'累计收款至少两次的会员 ÷ 有过消费的会员。排除模拟会员与未完成订单。','只给主动订阅的顾客发送站内提醒；退订立即生效。',True)

def weather(db,q):
    condition=next((w for w in ledger.WEATHER if w in q),None)
    if not condition:
        if '下雨' in q or '雨天' in q:condition='小雨'
        elif '放晴' in q or '晴' in q:condition='晴天'
        else:condition='多云'
    r=ledger.report(db,dict(weather=condition,demo=False))
    n=r['observed']; rate=r['rate']
    facts=[f'按{condition}情景试算，天气系数 {rate}%。近 7 天有销量的营业日共 {n} 天。']
    if not n:facts.append('没有真实销售样本，暂不报备料克数。先记录销量或完成收款。')
    else:
        facts.append(f"明日估算：面条 {r['noodles']} 克，鱼籽 {r['roe']} 克，烧麦 {r['dumplings']} 份，糯米 {r['rice']} 克。")
        detail='、'.join(f"{a['name']} {a['want']} 份" for a in r['advice'] if any(k in a['name'] for k in ['面','烧麦']))
        if detail:facts.append('按菜品向上取整：'+detail+'。')
        if n<3:facts.append('样本少于 3 个销售日，建议先小批量备料，再按实际来客补做。')
    if condition not in q:facts.append('未指定具体天气，以上为假设场景，没有读取实时预报。')
    return plan('ledger',facts,'各菜销量 ÷ 有销量天数 × 天气系数，逐款向上取整。面条每碗 180 克，鱼籽每份 20 克，糯米每份 60 克。用量为演示参数，售罄品次日供应需再核实。','先盘点余料和到货情况，估算用量扣除可用余量后再决定采购。',focus='只讲早高峰分批备料和打包核对动作。克数由本机给出，禁止另算、改写或建议忽略当日售罄菜的次日需求。')

def number(q):
    try:return int(ledger.number(q))
    except Exception:return None

def combo(items,q):
    num=r'[一二两三四五六七八九十百零0-9]+'
    b=re.search('('+num+r'(?:\.\d{1,2})?)\s*(?:元|块钱|块|以内|以下|预算)',q) or re.search(r'(?:预算|最多|不超过|共)\s*('+num+r'(?:\.\d{1,2})?)',q)
    count=re.search('('+num+r')\s*(?:个)?(?:客人|顾客|食客|大人|人|位|份主食)',q)
    if not b and not count:return
    n=number(count[1]) if count else 1
    if not n or n>8:return plan('menu',['请按 1 至 8 人分组核算，避免把大单拆错。'],'不自动下单。',local=True)
    try:cap=int(ledger.number(b[1])*100) if b else None
    except Exception:return plan('menu',['预算未能识别，请输入数字和元。'],'按当前菜单价格计算。',local=True)
    if cap is not None and re.search(r'每人|人均|一人限',q):cap*=n
    selling=[x for x in items if x['available']]
    spicy=bool(re.search('不辣|不要辣|不吃辣|怕辣|免辣|清淡',q))
    mains=[x for x in selling if x['category'] in ('面食','粉汤') and not(spicy and '辣' in x['name'])]
    if '只吃面' in q:mains=[x for x in mains if x['category']=='面食']
    mains=sorted(mains,key=lambda x:x['price'])
    if not mains:return plan('menu',['当前在售菜单没有符合要求的主食。'],'按实时在售情况核对。',local=True)
    drinks=[x for x in selling if x['category']=='饮品']
    requireDrink=any(k in q for k in ('配饮品','每人一杯','要饮料','加一杯','带饮料')) and not ('不要饮' in q)
    drinkN=(n if '每人' in q else 1) if requireDrink else 0
    if drinkN and not drinks:return plan('menu',['当前没有可配的在售饮品。'],'未加入售罄品。',local=True)
    extras=[min(drinks,key=lambda x:x['price'])]*drinkN
    money_left=None if cap is None else cap-sum(x['price'] for x in extras)
    cheapest=mains[0]['price']*n+sum(x['price'] for x in extras)
    if cap is not None and cheapest>cap:
        return plan('menu',[f'预算不够。{n} 人各一份主食'+('并配饮料' if extras else '')+f'至少 {money(cheapest)}，还差 {money(cheapest-cap)}。'],'按本店当前最低在售价计算。','请先和顾客核实能否调整预算。',True)
    picked=[mains[0]]*n
    for pos in range(n):
        space=money_left-sum(x['price'] for j,x in enumerate(picked) if j!=pos) if cap is not None else 10**8
        valid=[i for i in mains if i['price']<=space]
        picked[pos]=max(valid,key=lambda i:(int(i['name'] in q),int(not spicy and '辣' in q and '辣' in i['name']),int(i['name']=='鱼籽炸酱面'),int(i['name'] not in [t['name'] for t in picked[:pos]]),-i['price']))
    picked+=extras
    total=sum(x['price'] for x in picked)
    counts=Counter((x['name'],x['price']) for x in picked)
    parts=' ＋ '.join(f'{name} {money(price)} × {qty}' for (name,price),qty in counts.items())
    facts=[f'{n} 人各一份主食：{parts}，合计 {money(total)}。']
    if cap is not None:facts.append('总预算 '+money(cap)+'，余 '+money(cap-total)+'。')
    sold=[x['name'] for x in items if not x['available'] and x['name'] in q]
    if sold:facts.append('已排除售罄项：'+'、'.join(sold)+'。')
    return plan('menu',facts,'仅按当前在售菜单单价，未计未核销优惠，未下单。','如有忌口请先和店员核实。',True)

def ticket(db):
    rows=db.execute("SELECT id,status FROM orders WHERE status IN ('new','ready','cooking') ORDER BY id").fetchall()
    by={k:[r['id'] for r in rows if r['status']==k] for k in ('new','ready','cooking')}
    facts=[f"待接单 {len(by['new'])} 单，制作中 {len(by['cooking'])} 单，可取餐 {len(by['ready'])} 单。"]
    if not rows:facts.append('当前无待处理订单，可以先核实库存和打包耗材。')
    for k,t in [('ready','前台先叫号并核对取餐'),('cooking','后厨先完成在制餐品'),('new','再按先后接单')]:
        if by[k]:facts.append(t+'：'+'、'.join(f'#{v:03d}' for v in by[k][:5])+(' 等' if len(by[k])>5 else '')+'。')
    return plan('kitchen',facts,'按当前状态、下单顺序排序。取餐号只在店主本机展示。','前台核对桌号与打包备注，后厨按单出餐，交付前再复核一次。',focus='只回答出餐分工与避免漏送。数量、单号、状态已由店主设备显示，不要编造单号。')
def complaints(db):
    stats=[]
    for origin,part in [('录入',"source!='模拟'"),('模拟',"source='模拟'")]:
        c=Counter(reviews.canonical(x[0]) for x in db.execute("SELECT topic FROM reviews WHERE sentiment='差评' AND confirmed=0 AND "+part))
        if not c:continue
        high=max(c.values())
        best='、'.join(sorted(k for k,v in c.items() if v==high))
        stats.append(f'{origin}评价中有 {sum(c.values())} 条待处理差评，最多的主题为{best}（每类 {high} 条）。')
    return plan('reviews',stats or ['当前没有待处理的差评。'],'按未确认的差评统计，录入评价和模拟案例分别计算。','每天记录漏送投诉数和已完成订单数，用每百单投诉率比较前后变化。',focus='只谈一项改进、责任人和复核指标。模拟内容只用于演练，不能当真实口碑。')
def build(db,q,items):
    q=unicodedata.normalize('NFKC',q)
    if re.search(r'改成|调成|改为|标成|更改价格|改价|删除|取消订单|自动发|帮我发|批量发|全部收款|代收款|扣积分|帮我上架|设为|帮我退|导出.{0,5}(名单|手机号)',q):
        return plan('menu',['没有执行任何操作。AI 店长只有查询和建议权限。'],'改价、收款、取消、发消息均需店主手动核对。','请从菜单管理或后厨接单进入对应功能。',True)
    if re.search(r'收款|实收|营收|客单|营业额|利润|赚|毛利|净利|收入|卖得|畅销|进货花|支出',q):return sales(db,q)
    if re.search('会员|复购|订阅|回头客',q):return members(db)
    if re.search('备料|糯米|明天.{0,6}备|大雨|下雨|备多少|准备多少|要备',q):return weather(db,q)
    if re.search('预算|搭配|推荐|怎么搭|怎么点|多少钱|[元块]|套餐|主食',q):
        result=combo(items,q)
        if result:return result
    if re.search('差评|投诉|评价|反馈',q):return complaints(db)
    if re.search('出餐|前台|后厨|订单|取餐|排队|接单|高峰|哪一单|等候|排班',q):return ticket(db)
    return plan('menu',[],'','',focus='围绕店主提问直接给建议。')

