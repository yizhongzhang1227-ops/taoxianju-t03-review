"""陶仙居 • 本地流水和次日备料。所有接口限店主。"""
import base64
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import threading
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

REV = 'a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb'
MODEL = Path.home()/'.cache/huggingface/hub/models--mlx-community--whisper-large-v3-turbo/snapshots'/REV
PYTHON = Path.home()/'Library/Application Support/SAIG-JieYao/voice/bin/python'
if os.getenv('TXJ_VOICE_PYTHON'):
    PYTHON = Path(os.environ['TXJ_VOICE_PYTHON'])
elif importlib.util.find_spec('mlx_whisper'):
    PYTHON = Path(sys.executable)
VOICE = PYTHON.is_file() and all((MODEL/name).is_file() for name in ('weights.safetensors','config.json'))
LOCK = threading.Lock()
PROMPT = ('简体中文，武汉面馆。卖了、收入、进货、采购、买了、花了、总共、元。'
          '鱼籽炸酱面、蟹黄鱼籽炸酱面、热干面、香辣鸡肉炸酱面、财鱼烧麦、香菇烧麦、鱼糊粉、酸梅汤、面条、糯米。')


def _decode():
    import mlx_whisper
    import numpy as np
    samples = np.frombuffer(sys.stdin.buffer.read(), dtype='<i2').astype('float32') / 32768
    if np.max(np.abs(samples)) < 0.008:
        raise ValueError('silent')
    text = mlx_whisper.transcribe(samples, path_or_hf_repo=str(MODEL), language='zh',
                                  condition_on_previous_text=False, initial_prompt=PROMPT,
                                  temperature=0.0, verbose=None)['text'].strip()
    if not text or text in PROMPT or len(text) > 180:
        raise ValueError('empty')
    sys.stdout.buffer.write(text.encode('utf-8'))


def voice(data):
    if not VOICE:
        raise ValueError('本机未装离线语音包，请改用文字。')
    pcm = data.get('pcm')
    if not isinstance(pcm, str) or len(pcm) > 790000:
        raise ValueError('每次请说一笔，控制在 18 秒内。')
    try:
        raw = base64.b64decode(pcm, validate=True)
        if len(raw) % 2 or not 12800 <= len(raw) <= 576000:
            raise ValueError()
    except ValueError:
        raise ValueError('录音需为 0.4–18 秒单声道 PCM16。') from None
    if not LOCK.acquire(False):
        raise ValueError('上一段录音还在识别中。')
    try:
        result = subprocess.run([str(PYTHON), '-B', str(Path(__file__).resolve())],
                                input=raw, capture_output=True, timeout=60, check=True,
                                env={**os.environ, 'HF_HUB_OFFLINE': '1'})
        return {'text': result.stdout.decode('utf-8').strip()}
    except (OSError, subprocess.SubprocessError, UnicodeError):
        raise ValueError('语音识别失败，检查音量与模型环境，或输入文字。') from None
    finally:
        LOCK.release()


if __name__ == '__main__':
    _decode()
    sys.exit()

MENU = {'鱼籽炸酱面':1800, '蟹黄鱼籽炸酱面':2600, '热干面':800, '香辣鸡肉炸酱面':1400,
        '财鱼烧麦':1200, '香菇烧麦':1000, '鱼糊粉':1000, '酸梅汤':600}


def canonical(name):
    # 面馆语音里“烧卖”常被听成“烧买”。仅将已知菜名归并到本店菜单。
    original = re.sub('烧(?:梅|卖)$','烧麦',name)
    for a,b in [('烧梅','烧麦'), ('烧卖','烧麦'), ('烧买','烧麦'),
                ('鱼子','鱼籽'), ('鱼籽酱拌面','鱼籽炸酱面'), ('鱼籽拌面','鱼籽炸酱面'),
                ('鱼籽杂酱面','鱼籽炸酱面'), ('鱼籽炸浆面','鱼籽炸酱面'),
                ('鸡肉杂酱面','鸡肉炸酱面'), ('柴鱼烧麦','财鱼烧麦'),
                ('才鱼烧麦','财鱼烧麦'), ('鱼湖粉','鱼糊粉')]:
        name = name.replace(a,b)
    return name if name in MENU else original


WEATHER = {'多云': 100, '晴天':105, '小雨':90, '大雨':75, '高温':92}
NUM = '[零〇一二两三四五六七八九十百千万点0-9.]+'
UNIT = '公斤|千克|箱|袋|包|碗|份|杯|个|瓶|斤|克|盒|盘|件|根|颗|条|桶|打|把'
DIG = str.maketrans('零〇一二两三四五六七八九点','001223456789.')


def number(s):
    s = s.translate(DIG)
    if not s or s.count('.') > 1:
        raise ValueError('请核对数字')
    if not re.search('[十百千万]',s):
        return Decimal(s)
    total = 0
    for part in s.split('万'):
        sub, tmp = 0, ''
        for ch in part:
            if ch in '十百千':
                sub += int(tmp or 1) * {'十':10,'百':100,'千':1000}[ch]
                tmp = ''
            elif ch.isdigit():
                tmp += ch
            else:
                raise ValueError('请核对数字')
        total = total*10000 + sub + int(tmp or 0)
    return Decimal(total)


def parse(text, prices=None):
    """一次一笔。金额优先用明确口述总额，缺省时才使用菜单。"""
    if not isinstance(text,str) or len(text)>180:
        raise ValueError('请一次只说一笔。')
    s = re.sub(r'[，,。！、\s！!?？]', '', text)
    s = re.sub(r'^(今天|今日|刚刚|刚才|我|我们店|店里)+','',s)
    if s.startswith(('昨日','昨天','前天','明天','上周','上月')):
        raise ValueError('仅支持补录今天的交易。')
    if not re.match(r'(进了|进货|进购|购入|采购|买|支出|购进|进|卖|售出|销售|收入|收了|卖出)',s):
        raise ValueError('请以「卖了」或「进了」开头，一次记一笔。')
    kind = 'buy' if s.startswith(('进','购','买','采购','支出')) else 'sell'
    s = re.sub(r'^(?:进货|进购|购入|采购|买入|买|支出|购进|进|卖出|卖|售出|销售|收入|收)了?', '', s)
    amount = re.search(f'(?:总共|一共|共计|共|合计|收入|卖了|卖出|收到|收|花费|花|支出|付|成本|总价|单价|每(?:{UNIT}))?了?({NUM})(?:元整|元钱|块钱|元|块)$',s)
    cents = None
    try:
        if amount:
            cents = number(amount[1])*100
            if cents != int(cents):
                raise ValueError('金额最多两位小数。')
            s = s[:amount.start()]
        # A homophone is only a suggestion if a unique current price and the
        # explicitly spoken receipt total independently confirm the count.
        catalog = MENU if prices is None else prices
        inferred = False
        if kind=='sell' and '酒碗' in s:
            item = canonical(s.replace('酒碗',''))
            rates = {p for product,p in catalog.items() if canonical(product)==item}
            if (not amount or amount.group().startswith(('每','单价')) or len(rates)!=1
                    or item not in ('鱼籽炸酱面','蟹黄鱼籽炸酱面','热干面','香辣鸡肉炸酱面','鱼糊粉')
                    or cents!=9*next(iter(rates))):
                raise ValueError('碗数没听清，请明确数量后再核对。')
            s=s.replace('酒碗','九碗')
            inferred=True
        matches = list(re.finditer(f'({NUM})({UNIT})',s))
        if len(matches)!=1:
            raise ValueError('请说出数量和单位，例如「进了十斤面条，花了三十元」。')
        m = matches[0]
        qty = number(m[1])
        name = (s[:m.start()]+s[m.end():]).strip('的')
        name = canonical(name)
        if kind == 'sell' and name in ('烧麦','烧梅','烧卖','烧买'):
            raise ValueError('请说明财鱼烧麦或香菇烧麦，按份记账。')
        if kind == 'sell' and name in ('财鱼烧麦','香菇烧麦') and m[2] != '份':
            raise ValueError('烧麦按份计价，请先确认份数，再说“卖了三份财鱼烧麦”。')
        if not name or len(name)>24 or re.search(r'卖|进货|采购|花了|收入|一共|[0-9]',name):
            raise ValueError('请核对品名，一次只记一笔。')
        if amount and amount.group().startswith(('每','单价')):
            cents *= qty
        source = '疑似九碗，已按单价核算，请核对' if inferred else '口述金额'
        if cents is None and kind == 'sell':
            candidates = {p for product,p in catalog.items() if canonical(product)==name}
            if len(candidates)>1:
                raise ValueError('同一品名对应多个菜单价，请核对并直接说出成交总额。')
            if candidates:
                cents = candidates.pop()*qty
                source = '按菜单单价计算'
        if cents is None or not 0<cents<=100000000 or cents!=int(cents) or not 0<qty<=99999 or qty*100!=int(qty*100):
            raise ValueError('请说清数量和总金额，最多保留两位小数。')
    except (InvalidOperation, OverflowError):
        raise ValueError('数字不清楚，请检查数量和金额。') from None
    return dict(kind=kind, name=name, qty=float(qty), unit=m[2], amount=int(cents), source=source)


def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS txj_ledger(
        id INTEGER PRIMARY KEY, day TEXT NOT NULL, kind TEXT NOT NULL, name TEXT NOT NULL,
        qty REAL NOT NULL, unit TEXT NOT NULL, amount INTEGER NOT NULL, token TEXT UNIQUE,
        voided INTEGER NOT NULL DEFAULT 0)""")


def samples(day):
    # 由自然日确定固定样例，切换报表不改库、不污染营业数据。
    for offset in range(1,31):
        d = day-timedelta(days=offset)
        for i,(name,price) in enumerate(MENU.items()):
            n = [41,13,24,8,31,12,19,17][i]+(d.toordinal()*13+i*7)%11+(5 if d.weekday()>=5 else 0)
            yield dict(day=str(d),kind='sell',name=name,qty=n,unit=['碗','碗','碗','碗','份','份','碗','杯'][i],amount=price*n,origin='模拟')
        for i,(name,q,price) in enumerate([('面条',42,320),('鱼籽',7,4600),('糯米',16,430)]):
            n=q+(d.toordinal()+i)%5
            yield dict(day=str(d),kind='buy',name=name,qty=n,unit='斤',amount=n*price,origin='模拟')


def report(db,data):
    today = date.today()
    try:
        day = date.fromisoformat(data.get('day') or str(today))
        if not today-timedelta(days=3650) <= day <= today:
            raise ValueError()
    except (TypeError,ValueError):
        raise ValueError('请选近十年内的营业日。') from None
    weather = data.get('weather','多云')
    if not isinstance(weather,str) or weather not in WEATHER:
        raise ValueError('请选择天气。')
    demo = data.get('demo') is True
    days = {str(day-timedelta(days=i)):dict(sell=0,buy=0) for i in range(6,-1,-1)}
    start,end = min(days),str(day)
    rows = [dict(r,origin='手记') for r in db.execute(
        """SELECT id,day,kind,name,qty,unit,amount FROM txj_ledger
        WHERE voided=0 AND day BETWEEN ? AND ? ORDER BY id DESC""",(start,end))]
    # 历史收据保留名称快照与实收金额，仅归并报表字样和销量。
    for row in rows:
        row['name'] = canonical(row['name'])
    qty = Counter()
    booked = "coalesce(nullif(paid,''),created)" if 'paid' in {x[1] for x in db.execute('PRAGMA table_info(orders)')} else 'created'
    for r in db.execute(f"""SELECT id,{booked} AS created,items,total FROM orders
            WHERE status='done' AND {booked}>=? AND {booked}<? ORDER BY id DESC""",
            (start,str(day+timedelta(days=1)))):
        items = json.loads(r['items'])
        for item in items:
            qty[canonical(item['name'])] += item['qty']
        rows.append(dict(day=r['created'][:10],kind='sell',name='、'.join(f"{canonical(x['name'])} × {x['qty']}" for x in items),
                        qty=1,unit='单',amount=r['total'],origin=f"点单 #{r['id']}"))
    if demo:
        rows.extend(r for r in samples(today) if r['day'] in days)
    observed = set()
    for row in rows:
        days[row['day']][row['kind']] += row['amount']
        if row['kind']=='sell':
            observed.add(row['day'])
            if row['unit']!='单':
                qty[row['name']] += row['qty']
    # 按有交易的营业日均值备料，不将没有历史的天数强行当成零。
    advice = []
    for name,units in qty.most_common():
        want = math.ceil(units*WEATHER[weather]/(100*len(observed)))
        advice.append(dict(name=name,qty=units,want=want))
    noodles = sum(a['want'] for a in advice if '面' in a['name'])
    roe = sum(a['want']*(2 if '双份' in a['name'] else 1) for a in advice if '鱼籽' in a['name'])
    dumplings = sum(a['want'] for a in advice if '烧麦' in a['name'])
    return dict(today=str(today), day=end, demo=demo, weather=weather, rate=WEATHER[weather],
                daily=days[end], week={k:sum(d[k] for d in days.values()) for k in ('sell','buy')},
                days=days, rows=[r for r in rows if r['day']==end], observed=len(observed),
                voice=VOICE, rev=REV, advice=advice, noodles=noodles*180, roe=roe*20, dumplings=dumplings, rice=dumplings*60)


def handle(db,action,data):
    if action=='ledger.voice':
        return voice(data)
    if action=='ledger.get':
        return report(db,data)
    if action=='ledger.parse':
        cols = {x[1] for x in db.execute('PRAGMA table_info(menu)')}
        prices = dict(db.execute('SELECT name,price FROM menu')) if {'name','price'} <= cols else None
        return parse(data.get('text',''),prices)
    if action=='ledger.add':
        name,unit = data.get('name'),data.get('unit')
        token,kind = data.get('token'),data.get('kind')
        qty,amount = data.get('qty'),data.get('amount')
        if (not isinstance(token,str) or not re.fullmatch('[a-zA-Z0-9_-]{8,80}',token)
                or not isinstance(name,str) or not 1<=len(name.strip())<=24
                or kind not in ('sell','buy') or unit not in UNIT.split('|')
                or type(amount)!=int or not 0<amount<=100000000
                or type(qty) not in (int,float) or not 0<qty<=99999
                or round(qty,2)!=qty):
            raise ValueError('请检查品名、单位、数量和总金额。')
        name = canonical(name.strip())
        if kind == 'sell' and name in ('财鱼烧麦','香菇烧麦') and unit!='份':
            raise ValueError('烧麦请按份记账。')
        fields = (str(date.today()),kind,name,qty,unit,amount)
        existing = db.execute('SELECT id FROM txj_ledger WHERE token=?',(token,)).fetchone()
        if existing:
            return {'id':existing['id'],'replayed':True}
        same_amount = db.execute('''SELECT name FROM txj_ledger WHERE day=? AND kind=?
                               AND qty=? AND unit=? AND amount=? AND voided=0''',fields[:2]+fields[3:])
        repeat = any(canonical(r['name'])==name for r in same_amount)
        if repeat and data.get('repeat') is not True:
            return {'duplicate':True}
        entry = db.execute('INSERT INTO txj_ledger(day,kind,name,qty,unit,amount,token) VALUES(?,?,?,?,?,?,?)',fields+(token,))
        return {'id':entry.lastrowid}
    if action=='ledger.void':
        if type(data.get('id'))!=int or not db.execute(
                'UPDATE txj_ledger SET voided=1 WHERE id=? AND voided=0',(data['id'],)).rowcount:
            raise ValueError('找不到待撤销的手记。')
        return {'voided':True}
    raise ValueError('未知记账请求。')
