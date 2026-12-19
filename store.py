"""陶仙居 · 以分记价，同一事务内核对订单、核销、收款与积分。"""
from datetime import datetime
import json, re, sqlite3
import base64, secrets

MENU = [
 ('鱼籽炸酱面',18,'面食','趁热拌开，鱼籽搭浓酱','招牌 鱼籽 鱼子 经典 浓郁 咸香'),
 ('蟹黄鱼籽炸酱面',26,'面食','蟹黄与鱼籽，咸香浓口','蟹黄 浓郁 咸香'),
 ('热干面',8,'面食','一碗汉口家常的芝麻酱拌面','武汉 经典 芝麻 干拌 实惠'),
 ('香辣鸡肉炸酱面',14,'面食','想吃辣，试试这碗鸡肉酱','香辣 鸡肉 辣'),
 ('财鱼烧麦',12,'烧麦','财鱼配糯米，蒸笼里的另一味鲜','招牌 财鱼 蒸点 糯米'),
 ('香菇烧麦',10,'烧麦','一口香菇，一口糯米','香菇 蒸点 糯米'),
 ('鱼糊粉',10,'粉汤','一碗热乎的武汉过早','汤粉 粉 汤 热乎'),
 ('酸梅汤',6,'饮品','示例搭配，供应待核实','饮品 喝 清爽 酸甜')]
def canonical(text):
    return text.replace('烧梅','烧麦').replace('烧卖','烧麦')
def now():
    return datetime.now().isoformat(timespec='seconds')
def init(db, demo=True):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
    CREATE TABLE IF NOT EXISTS dish_photos(dish INTEGER PRIMARY KEY, token TEXT NOT NULL UNIQUE, ai INTEGER NOT NULL, jpeg BLOB NOT NULL);
    CREATE TABLE IF NOT EXISTS menu(id INTEGER PRIMARY KEY,name TEXT UNIQUE,price INTEGER,category TEXT,description TEXT,tags TEXT,available INTEGER);
    CREATE TABLE IF NOT EXISTS members(id TEXT PRIMARY KEY, nickname TEXT, birth INTEGER, consent INTEGER, points INTEGER, used TEXT, visits INTEGER, demo INTEGER, joined TEXT);
    CREATE TABLE IF NOT EXISTS inbox(id INTEGER PRIMARY KEY, member TEXT,body TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, created TEXT,status TEXT,total INTEGER,items TEXT,member TEXT,mode TEXT,note TEXT,seat TEXT,device TEXT, nonce TEXT,discount INTEGER,redeem INTEGER,coupon TEXT,paid TEXT, UNIQUE(device,nonce));
    """)
    if not db.execute("select 1 from settings where k='init'").fetchone():
        db.execute("insert into settings values ('init','1')")
        db.executemany('insert into menu values(?,?,?,?,?,?,1)',[(i,n,p*100,c,d,t) for i,(n,p,c,d,t) in enumerate(MENU,1)])
        if demo:
            for i,v in enumerate((0,1,1,2,3,5),1):
                db.execute('insert into members values (?,?,?,?,?,?,?,?,?)',(f'demo{i}',f'示例街坊 {i}',0,0,10*v,'',v,1,now()))
    # Rename in place. Preserve identifiers, current prices, photos and historical receipts.
    for row in db.execute('SELECT id,name,category,description,tags FROM menu').fetchall():
        key,*fields=row
        corrected=[canonical(x or '') for x in fields]
        if corrected==fields:continue
        if db.execute('SELECT 1 FROM menu WHERE name=? AND id!=?',(corrected[0],key)).fetchone():
            corrected[0]=corrected[0]+'（原款'+str(key)+'）'
        db.execute('UPDATE menu SET name=?,category=?,description=?,tags=? WHERE id=?',(*corrected,key))
def req(ok,msg):
    if not ok: raise ValueError(msg)
def clean(x,n):
    req(isinstance(x,str) and len(x.strip())<=n,'请检查输入长度')
    return x.strip()
def table_number(value,required=False):
    raw=clean(value,8)
    req((not raw and not required) or re.fullmatch('[a-zA-Z0-9]{1,8}',raw),'桌号应为 1 至 8 位英文字母或数字')
    return raw.upper()
def num(x,lo,hi):
    req(type(x) is int and lo<=x<=hi,'请输入范围内的整数')
    return x
def menu(db):
    return [dict(x) for x in db.execute('SELECT m.*,p.token AS photo,p.ai FROM menu m LEFT JOIN dish_photos p ON m.id=p.dish ORDER BY m.id')]
def recommend(db,q):
    rows=menu(db)
    q=canonical(clean(q,120)).replace('鱼子酱拌面','鱼籽炸酱面')
    if any(w in q for w in ('地址','几点','营业时间','在哪','在哪里','搬到')):
        return dict(answer='老报道里有不同门店和迁址信息。这里是店内演示菜单，营业时间和门店位置请以店家当日信息为准。',ids=[])
    if any(w in q for w in ('历史','故事','获奖','得奖','来历')):
        return dict(answer='陶师傅在汉口做面点。2024 年武汉“十大名点”餐厅评选中，鄱阳街店获重油烧麦类创新奖。也可以试试问我“招牌怎么搭”。',ids=[])
    if any(w in q for w in ('过敏','忌口','花生','素食','麸质','有无','能不能吃','孕妇','海鲜','不吃','有肉','放辣')):
        return dict(answer='示例菜单没有完整配料和交叉接触记录。请先向店员核实配料和忌口，再决定是否下单。',ids=[])
    if any(w in q for w in ('清淡','不辣')):
        safe=[i for i in rows if i['name'] in ('财鱼烧麦','热干面') and i['available']]
        return dict(answer=('可以先看看'+safe[-1]['name']+'，辣度和调味请向店员确认。' if safe else '请向店员确认今日清淡口味选择。'),ids=[safe[-1]['id']] if safe else [])
    active=[x for x in rows if x['available']]
    m=re.search(r'([0-9]{1,4})\s*(元|块|以内|以下|左右|预算)',q)
    cap=int(m.group(1))*100 if m else 100000
    hits=[x for x in rows if x['name'] in q]
    if hits:
        p=max(hits,key=lambda x:len(x['name']))
        return dict(answer=f"{p['name']}，{p['description']}。"+(f"每份 ¥{p['price']/100:g}。" if p['available'] else '今天已售罄。'),ids=[p['id']] if p['available'] else [])
    def score(x):
        return sum(len(t) for t in x['tags'].split() if t in q)+sum(2 for t in ['面食','烧麦','粉汤','饮品'] if t in q and t==x['category'])
    active=sorted([x for x in active if x['price']<=cap],key=lambda x:-score(x))
    if not active:return dict(answer='暂时没有符合条件的在售菜品，可以换个预算看看。',ids=[])
    pick=active[0]
    if any(w in q for w in ('便宜','实惠','省钱','经济')):
        pick=min([x for x in active if x['category']=='面食'] or active,key=lambda x:x['price'])
    picks=[pick]
    if '招牌' in q and any(x['name']=='鱼籽炸酱面' for x in active):pick=next(x for x in active if x['name']=='鱼籽炸酱面');picks=[pick]
    if pick['category']=='面食' and not any(w in q for w in ('不要','只要','单点')):
        add=next((x for x in active if x['category']==('饮品' if '喝' in q or '饮' in q else '烧麦') and x['price']+pick['price']<=cap),None)
        if add:picks.append(add)
    return dict(answer='可以试试'+'搭配'.join(x['name'] for x in picks)+f"，合计 ¥{sum(x['price'] for x in picks)/100:g}。"+pick['description']+'。',ids=[x['id'] for x in picks])
def update_menu(db,d):
    name=canonical(clean(d.get('name'),32))
    desc=canonical(clean(d.get('description',''),65))
    cat=canonical(clean(d.get('category'),10))
    req(cat in ('面食','烧麦','粉汤','饮品') and name,'请填菜名和分类')
    req(not re.search('最正宗|第一|治愈|疗效|降血|抗癌|功效|全网最',name+desc),'请使用客观的菜品描述')
    price=num(d.get('price'),1,999900)
    req(type(d.get('available')) is bool,'请选择供应状态')
    image=d.get('image')
    key=d.get('id')
    old=None
    if key:
        num(key,1,100000)
        old=db.execute('SELECT m.name,p.token FROM menu m LEFT JOIN dish_photos p ON m.id=p.dish WHERE m.id=?',(key,)).fetchone()
        req(old,'菜品不存在')
    keep=old and old['name']==name and image is None
    raw=None
    if image is not None and image!='preset':
        req(isinstance(image,str) and image.startswith('data:image/jpeg;base64,') and len(image)<=880000,'请检查图片格式及大小')
        req(type(d.get('ai')) is bool,'请标明图片来源')
        try:raw=base64.b64decode(image.split(',',1)[1],validate=True)
        except ValueError:raise ValueError('无法读取图片')
        req(raw.startswith(b'\xff\xd8\xff') and raw.endswith(b'\xff\xd9') and len(raw)>100,'请上传有效 JPEG')
    else:
        req(keep or name in {x[0] for x in MENU},'新菜品请先配图再保存')
    args=(name,price,cat,desc,int(d['available']))
    try:
        if d.get('id'):
            req(db.execute('UPDATE menu SET name=?,price=?,category=?,description=?,available=? WHERE id=?',args+(d['id'],)).rowcount,'菜品不存在')
        else:key=db.execute("INSERT INTO menu(name,price,category,description,available,tags) VALUES (?,?,?,?,?,'')",args).lastrowid
    except sqlite3.IntegrityError:raise ValueError('已有同名菜品')
    if raw:
        db.execute('INSERT OR REPLACE INTO dish_photos VALUES(?,?,?,?)',(key,secrets.token_hex(12),int(d['ai']),raw))
    elif not keep:
        db.execute('DELETE FROM dish_photos WHERE dish=?',(key,))
    if not old or name!=old['name']:
        db.execute('UPDATE menu SET tags=? WHERE id=?',(next((r[4] for r in MENU if name==r[0]),''),key))
    return {'items':menu(db)}
def get_member(db,dev):
    r=db.execute('SELECT * FROM members WHERE id=?',(dev,)).fetchone()
    if not r:return None
    obj=dict(r)
    obj.pop('id')
    obj['voucher']=r['birth']==datetime.now().month and r['used']!=now()[:4]
    obj['messages']=[dict(i) for i in db.execute('SELECT body,created FROM inbox WHERE member=? ORDER BY id DESC LIMIT 20',(dev,))]
    return obj
def order_view(row):
    o=dict(row)
    o['items']=json.loads(o['items'])
    for item in o['items']:item['name']=canonical(item['name'])
    for k in ['device','nonce','member']:o.pop(k,None)
    return o
def customer(db,dev):
    return {'member':get_member(db,dev),'orders':[order_view(x) for x in db.execute('SELECT * FROM orders WHERE device=? ORDER BY id DESC LIMIT 15',(dev,))]}
def place(db,dev,d):
    nonce=clean(d.get('nonce'),70)
    req(len(nonce)>=10,'下单标识无效')
    exists=db.execute('SELECT * FROM orders WHERE device=? AND nonce=?',(dev,nonce)).fetchone()
    if exists:return order_view(exists)
    cart=d.get('items')
    req(isinstance(cart,list) and 1<=len(cart)<=40,'请先选餐')
    items=[]; seen=set(); amount=0
    for i in cart:
        req(isinstance(i,dict),'菜品格式有误')
        key=num(i.get('id'),1,100000)
        req(key not in seen,'菜品重复')
        seen.add(key)
        x=db.execute('SELECT * FROM menu WHERE id=?',(key,)).fetchone()
        req(x and x['available'],'有菜品已售罄，请重新选餐')
        req(i.get('price')==x['price'] and i.get('name')==x['name'],'菜单已变更，请重新核对菜名和价格')
        qty=num(i.get('qty'),1,25)
        amount+=qty*x['price']
        items.append(dict(id=key,name=x['name'],price=x['price'],qty=qty))
    mode=d.get('mode')
    req(mode in ('堂食','打包'),'请选择堂食或打包')
    seat=table_number(d.get('seat','')) if mode=='堂食' else ''
    if mode=='堂食' and d.get('scanSeat'):
        req(table_number(d['scanSeat'],True)==seat,'扫码桌号与订单不一致，请重新扫码。')
    note=clean(d.get('note',''),80)
    m=get_member(db,dev)
    discount=points=0; coupon=''
    use=d.get('use','')
    req(use in ('','birthday','points'),'请选择可用优惠')
    if use:
        req(m and amount>=500,'使用优惠需入会且满 5 元')
        if use=='birthday':
            req(m['voucher'],'生日券不可用')
            discount=500; coupon=now()[:4]
        if use=='points':
            req(m['points']>=10,'积分不足')
            points=10;discount=100
        db.execute("UPDATE members SET points=points-?, used=CASE WHEN ?!='' THEN ? ELSE used END WHERE id=?",(points,coupon,coupon,dev))
    req(d.get('total')==amount-discount,'合计已变化，请重新核对')
    i=db.execute("INSERT INTO orders(created,status,total,items,member,mode,note,seat,device,nonce,discount,redeem,coupon) VALUES (?,'new',?,?,?,?,?,?,?,?,?,?,?)",
       (now(),amount-discount,json.dumps(items,ensure_ascii=False),dev if m else None,mode,note,seat,dev,nonce,discount,points,coupon)).lastrowid
    return order_view(db.execute('SELECT * FROM orders WHERE id=?',(i,)).fetchone())
def advance(db,d):
    key=num(d.get('id'),1,99999999)
    o=db.execute('SELECT * FROM orders WHERE id=?',(key,)).fetchone()
    target=d.get('status')
    req(o and target in {'new':['cooking','cancel'],'cooking':['ready','cancel'],'ready':['done','cancel']}.get(o['status'],[]),'订单状态已变，请刷新核对')
    db.execute('UPDATE orders SET status=?, paid=? WHERE id=?',(target,now() if target=='done' else None,key))
    if target=='done' and o['member']:
        db.execute('UPDATE members SET points=points+?,visits=visits+1 WHERE id=?',(o['total']//100,o['member']))
    if target=='cancel' and o['member']:
        db.execute("UPDATE members SET points=points+?,used=CASE WHEN used=? THEN '' ELSE used END WHERE id=?",(o['redeem'],o['coupon'],o['member']))
    return {'id':key,'status':target}
def summary(db):
    ms=[dict(x) for x in db.execute("SELECT nickname,consent,points,visits,demo,substr(joined,1,10) AS joined FROM members ORDER BY rowid DESC")]
    orders=[order_view(x) for x in db.execute("SELECT * FROM orders WHERE status NOT IN ('done','cancel') OR substr(created,1,10)=? OR substr(paid,1,10)=? ORDER BY id DESC",(now()[:10],now()[:10]))]
    return dict(members=ms,orders=orders,items=menu(db),today=now()[:10],bad=db.execute("SELECT count(*) FROM reviews WHERE sentiment='差评' AND confirmed=0").fetchone()[0])
def handle(db,a,d,dev,admin):
    if a=='menu':return {'items':menu(db)}
    if a=='suggest':return recommend(db,d.get('q'))
    if a=='mine':return customer(db,dev)
    if a=='order':return place(db,dev,d)
    if a=='join':
        if not get_member(db,dev):
            birth=num(d.get('birth',0),0,12)
            n=db.execute('SELECT count(*) FROM members WHERE demo=0').fetchone()[0]+1
            db.execute('INSERT INTO members VALUES(?,?,?,0,0,?,0,0,?)',(dev,'街坊 %03d'%n,birth,'',now()))
        return get_member(db,dev)
    if a=='consent':
        req(type(d.get('allow')) is bool,'请选择是否订阅')
        req(db.execute('UPDATE members SET consent=? WHERE id=?',(int(d['allow']),dev)).rowcount,'请先入会')
        return get_member(db,dev)
    if not admin:raise PermissionError
    if a=='summary':return summary(db)
    if a=='menu.save':return update_menu(db,d)
    if a=='advance':return advance(db,d)
    if a=='notify':
        req(d.get('approve') is True,'请确认发送范围')
        body=clean(d.get('body'),90)
        req(len(body)>1 and not re.search(r'第一|最正宗|功效|疗效|https?://|\d{7,}',body),'请检查提醒文案')
        req(not db.execute("SELECT 1 FROM inbox WHERE body=? AND substr(created,1,10)=?",(body,now()[:10])).fetchone(),'今天已发过相同提醒')
        count=db.execute('INSERT INTO inbox(member,body,created) SELECT id,?,? FROM members WHERE consent=1 AND demo=0',(body,now())).rowcount
        return {'count':count}
    raise ValueError('找不到此操作')
