"""陶仙居外卖评价。只处理店主录入的信息，绝不联机。"""
from datetime import datetime
import re

# 仅供本地演示，逐行虚构，不上架外卖平台。
SAMPLES = """面条筋道，鱼籽有嚼劲，下次还来。
好吃，炸酱特别香，吃完很满足。
送到还是热乎乎的，面和酱分开装很贴心。
鱼糊粉份量足，汤还热乎着。
店家认真看了备注，没放葱，谢谢！
财鱼烧麦皮薄馅香，包装也很结实。
第一次尝鱼籽炸酱面，惊喜。
分量刚好，不油腻，满意。
配送很快，袋子里一点汤都没有漏。
香辣鸡肉炸酱面酱香浓郁，辣度合适。
鱼籽炸酱面好吃，下回试试蟹黄鱼籽炸酱面。
打包干净，封口很严实。
面没坨，酱够多，真不错。
性价比高，准备再点一碗。
热干面很香，推荐配一份财鱼烧麦。
香菇烧麦里的糯米很香，爱了。
鱼籽很新鲜，喜欢这个口感。
到得准时，筷子和纸巾都齐了。
百吃不厌，老板加油！
酸梅汤酸甜，配炸酱面绝了。
送到面坨了，根本拌不开。
打包盒漏汤，袋子全湿了。
备注不要辣，结果辣得吃不下。
炸酱太咸了，希望改进。
鱼籽有腥味，今天很失望。
少送了一份财鱼烧麦，订单明明有写。
等了一个小时，面都凉了。
送错了，我点的是香菇烧麦。
包装破了，袋子里全是酱。
不好吃，面条煮烂了。
分量太少，没吃饱。
说了不吃葱还是放了，差评。
打开盒子发现有头发。
面条硬得咬不动，不会再点。
味道不错，但是漏了财鱼烧麦。
味道一般，没什么惊喜。
分量中规中矩，口味普通。
还行吧，和上次差不多。
可以考虑多提供一种面条。
今天的酱稍微偏咸。
下次能不能单独装辣油？
份量还可以，价格也就那样。
想知道鱼籽是怎么处理的。
鱼糊粉一般，面还好。
味道正常，不算出彩。
不难吃，也没特别好吃。
价格略贵，别的还行。
面条有点软，其他一般。
希望能有个双人套餐。
酱汁能否多给一点？""".splitlines()

def canonical(text):
    # 仅用于匹配、系统生成的文字和旧演示数据的展示，绝不改写顾客原话。
    return re.sub(r'烧[梅卖買賣买麥]', '烧麦', text)

POS, NEU, NEG = '好评', '中评', '差评'
HAZARD = r'塑料(?:片|碎片|碎屑)|玻璃(?:片|渣|碎片)|钢丝|铁丝|异物|碎石|小石子'
_UNIT_COUNT = re.compile(
    r'(?:下单|点|买|订)(?:的|了)?\s*([一二两三四五六七八九十\d]+)\s*([份碗杯个笼])'
    r'.{0,20}?(?:收到|实收|送来|拿到|只给|只有)\D{0,8}?([一二两三四五六七八九十\d]+)\s*\2')
def missing_serving(body):
    def number(txt):
        if txt.isdecimal():
            return int(txt)
        return dict(zip('一二两三四五六七八九十',(1,2,2,3,4,5,6,7,8,9,10))).get(txt)
    for ordered,_,arrived in _UNIT_COUNT.findall(body):
        a,b=number(ordered),number(arrived)
        if a is not None and b is not None and b<a:
            return True
    return False

BAD = re.compile(HAZARD +
    r'|差评|[吃喝咽吞]不下|咽不动|不太好吃|不怎么好吃|不好吃|难吃|没法吃|不能吃|吃不了|拌不开|吃不动|没人管|不想吃|不想再|没法下咽|馊味|不新鲜|不卫生|生的|变质|馊|发酸|异味|腥味|头发|异物|虫|腹泻|肚子疼|拉肚子|'
    r'忘(?:记)?[放装带发加给送]|少配|漏配|漏掉|漏打包|送(?:成|反)|发错|装错|忘了[给放带]|'
    r'(?:备注|说了|要求).{0,12}(?:还是|依然|照样|却)(?:[辣咸甜油]|加|有|放)|'
    r'(?:小时|分钟|一直).{0,6}(?:没送到|没来|没收到|没到)|'
    r'失望|恶心|糟糕|踩雷|别点|避雷|不推荐|退[款钱]|投诉|再也不|不会再|不满意|太差|'
    r'漏[了发汤送放酱装]|洒[了出]|撒了|全湿|破了|破损|开裂|封口没|没有封|没[放给送带]筷|'
    r'[漏少][发了送给放装]|没有筷子|没给餐具|缺[了少]|送错|拿错|搞错|点错|没[看按]备注|还是放|照样放|'
    r'等了.{0,5}(?:小时|分钟|好久)|[超延]时|迟到|太慢|凉[了透的]|冷[了透的]|'
    r'太[贵少辣咸油甜软硬淡]|特别[咸辣油腻]|齁|吃不下|没吃饱|坨[了成]|结块|粘成|咬不动|煮烂|夹生')
MID = re.compile(r'一般|还[行好]|还可以|凑合|正常|普通|中规中矩|尚可|就那样|马马虎虎|都行|说不上|不算|没什么|没特别|有点|稍|略[偏贵]|偏[辣咸硬软]|[？?]|能否|建议|希望')
GOOD = re.compile(r'可口|满分|诱人|五星|五颗星|飞快|够快|很快|超快|特别快|鲜得很|很鲜|真鲜|美味|好评|好吃|不错|很棒|很[香好快]|真[香好]|超[香赞值]|好评|喜欢|推荐|满意|好喝|香浓|浓郁|酱香|'
                  r'完美|真棒|优秀|给力|赞|绝了|爱了|惊喜|再[点来]|下[次回]|回购|还会[来点]|值得|管饱|'
                  r'贴心|严实|结实|干净|准时|清爽|性价比高|[份分]量[很充]?足|筋道|劲道|新鲜|谢谢|感谢|百吃不厌')
def classify(body):
    text = re.sub(r'(?:没(?:有)?|从未)(?:让|令)?(?:我|人|大家)?失望', '满意', body)
    text = re.sub(r'不算难吃|不难吃|没[有]?异味|没[有]?腥味|没[有]?漏|没有?坨|不[算太]?油腻|没[有]?洒|不算差|不差|不咸|不辣|不要辣|没[有]?超时|并不慢', '', text)
    if BAD.search(text) or missing_serving(text):
        return NEG
    if MID.search(text):
        return NEU
    return POS if GOOD.search(text) else NEU

# 不拼接顾客原文。每个条目含对应的差评处置、改进方向、好评反馈。
TOPICS = (
    ('食安',HAZARD+r'|虫|头发|变质|发酸|馊|拉肚子|肚子疼|腹泻|异味|卫生',
     '请先停止食用并保留餐品与包装，方便时通过订单页联系门店。我们会优先核查对应批次和操作环节。',
     '我们会检查原料验收、餐具和出餐卫生。','每班都得把好食材和卫生关。'),
    ('漏送错送',r'忘(?:记|了)?[放装带发加给送]|少[送了给装发配]|漏[配送装发掉]|漏了|送错|拿错|缺少|筷子|没给|没放筷|搞错',
     '麻烦从原订单联系门店，我们会核对出餐清单，和您商量合适的处理方式。以后封袋前还要逐项复核。',
     '我们会重新核对加购小菜和餐具的装袋步骤。','出餐前逐件核对，能让您收齐这一餐，我们也放心。'),
    ('口味备注',r'备注|放葱|不吃|香菜|不要|忌口',
     '这次没照顾好您的口味要求，很抱歉。我们会核对原单备注，提醒厨房在出餐前再读一次。',
     '我们会和后厨核对口味备注的展示方式。','您写下的口味要求，我们会认真看，出餐再核对。'),
    ('打包',r'漏|包装|洒|袋子|盒|封口|破损|打包',
     '我们会检查盒盖和酱料封口。方便的话请在订单页发张包装照片，便于我们跟进处理。',
     '我们会试试优化酱料分装和封口。','面和酱一路装得妥帖，到手才能好好拌开。'),
    ('配送',r'送到|迟到|等了|太慢|准时|超时|冷|凉|配送|出餐|飞快|送得',
     '我们会核对出餐和取餐时间，查看保温环节。请通过原订单联系门店，方便我们跟进这一单。',
     '我们会复查高峰时段的出餐和保温安排。','能趁热吃上一碗，我们也开心！'),
    ('面条',r'坨|面条|劲道|筋道|咬不动|煮烂|夹生|粘成|结块|偏软',
     '没让您吃到口感合适的面，实在抱歉。我们会检查煮面时间，并调整外卖装盒的节奏。',
     '我们会复核煮面时间和出餐后的软硬变化。','面条口感合您的意，师傅听了一定高兴。'),
    ('份量价格',r'[份分]量|价格|[贵少]|性价比|饱|小份|大份',
     '这碗没达到您的预期，抱歉。我们会复核每份的出品标准和菜单上的规格说明。',
     '我们会对照实际出品检查份量和规格说明。','一份吃得合适又满足，正是我们想做好的事。'),
    ('酱料口味',r'咸|腥|辣|酱|鱼籽|淡|油|甜',
     '这次的味道没调合适。我们会把反馈交给师傅，核对这一批酱料和每碗的用量。',
     '我们会和师傅讨论酱料配比与分装方式。','鱼籽与炸酱拌在一起的风味能让您喜欢，真高兴。'),
    ('菜品建议',r'套餐|能否|希望|能不能|建议|考虑',
     '抱歉菜单没有满足您的需求，我们会把意见带给负责菜品的师傅。',
     '这条建议我们会带到下一次讨论菜单时，看看怎么安排更合适。','您愿意和我们聊菜品，真让人高兴。'),
    ('用餐体验',r'.','我们想把这次的问题弄清楚，方便的话请通过原订单联系门店，我们会核对当天的出品并跟进。',
     '我们会回看当天出品，把味道和出餐细节再做好些。','谢谢您惦记这碗面，下回也欢迎来陶仙居坐坐。')
)
# 具体问题优先，避免“味道不错但漏了小菜”被当成正面评价。
SPECIFIC = [
    (NEG, '漏送错送', r'(漏[发了配送装掉]|少[发送给配装]|忘记[放装]).*烧麦', '抱歉漏了您点的烧麦。请从原订单联系门店，我们会核对蒸笼出品和打包清单，跟进这份漏送的餐品。'),
    (NEG, '漏送错送', r'漏了小菜|少.*蛋|少.*菜', '抱歉少了您点的配菜。烦请在订单页联系门店，我们会核对加购明细并跟进。这也提醒我们，封袋前得再数一遍小件。'),
    (NEG, '漏送错送', r'送错|拿错|发错|装错|送成|送反', '这次餐品没能对上您的订单，实在抱歉。请通过原订单联系门店，我们来核对餐签和交接记录。'),
    (NEG, '口味备注', r'不要辣|备注.*辣|不加辣', '抱歉没照顾好您对辣度的要求。我们会检查口味备注，下次装盒前再核对一次辣料。'),
    (NEG, '面条', r'坨了|结块|粘成|拌不开', '面粘在一起确实影响口感，抱歉。这次我们会回看煮面到取餐之间隔了多久，调整装盒时机。'),
    (NEG, '酱料口味', r'太咸|齁|特别咸', '抱歉这碗面口味偏重。我们会复核这锅酱的咸度和每份拌酱用量，谢谢您提醒。'),
    (NEG, '份量价格', r'没吃饱|分量太少|份量太少', '没让您吃饱，实在抱歉。我们会检查装碗时的份量，也会把大小份的差别在菜单上写清。'),
    (NEU, '菜品建议', r'处理的|怎么做', '感谢您对这碗面的好奇！具体做法得和后厨核对，欢迎通过门店咨询想了解的步骤。'),
    (NEU, '菜品建议', r'能否|能不能|希望|建议|可以考虑','谢谢您的点子，我们会和后厨讨论怎么安排，先看看高峰时段是否也能做到。'),
    (POS, '烧麦', r'烧麦', '谢谢您喜欢这笼烧麦，能把这口糯米香送到您手里，我们也高兴！'),
    (POS, '粉汤', r'鱼糊粉', '鱼糊粉趁热喝着舒服，谢谢您喜欢！'),
    (POS, '饮品', r'酸梅汤','谢谢您的推荐，来一碗面再配杯饮料，吃得舒心就好！'),
    (POS, '面条', r'热干面','谢谢您来尝热干面！您喜欢这口芝麻酱香，我们也很高兴。'),
    (POS, '打包', r'封口|包装|打包|没漏','谢谢您的反馈。封盒、装袋都得仔细，方便您打开就能吃。'),
    (POS, '酱料口味', r'香辣鸡肉', '谢谢您喜欢鸡肉炸酱的辣度，师傅听到会很开心！'),
    (POS, '酱料口味', r'鱼籽','谢谢您喜欢鱼籽的口感。下回路过，欢迎再来拌一碗！'),
]
def draft(body, sentiment):
    body = canonical(body)
    if not re.search(TOPICS[0][1],body):
        if sentiment == NEG and missing_serving(body):
            return '漏送错送','很抱歉您收到的份数不对。我们会对照订单，逐项核对出餐数量和打包记录，跟进缺少的餐品。'
        for label, topic, pat, reply in SPECIFIC:
            if label==sentiment and re.search(pat,body):
                return topic,reply
    for topic, pat, bad, mid, good in TOPICS:
        if re.search(pat, body):
            if sentiment == NEG:
                return topic, ('很抱歉让您有了这次不愉快的体验。' if '抱歉' not in bad else '') + bad
            if sentiment == POS:
                return topic, ('谢谢您的肯定！' if '谢谢' not in good else '') + good
            return topic, '谢谢您告诉我们。' + mid
    raise ValueError('评价内容不能为空')

# 只在店主本地处理。命中身份/地址的整段舍弃，避免在 SQLite 里留下原文。
PRIVATE = re.compile(
    r'[\w.+-]+@[\w.-]+|(?:\d[\s\-()（）]*){5,}|[一二三四五六七八九幺零〇]{5,}|'
    r'微信|电话|手机|联系方式|地址|房号|住在|收件|收货|订单号|身份证|姓名|叫我|我叫|网名|'
    r'[一-龥]{1,3}(?:先生|小姐|女士|同学)|[一-鿿]{1,8}(?:小区|公寓|街道|路\d|栋|单元)|'
    r'(?:https?://|www\.|@|QQ|wxid|vx)[^\s，。！]*', re.I)

def redact(body):
    body = re.sub(r'[\u0000-\u001f\u200b-\u200f\ufeff]', '', body).strip()
    return ''.join('【隐私已隐藏】' if PRIVATE.search(p) else p
                   for p in re.split(r'([，,。！!？?；;])', body))

def add(db, body, source):
    text = redact(body)
    if not text or len(body)>500:
        raise ValueError('每条评价请控制在 1 到 500 字')
    sentiment = classify(text)
    topic, reply = draft(text, sentiment)
    cur = db.execute('INSERT OR IGNORE INTO reviews (body,sentiment,topic,reply,created,source) VALUES(?,?,?,?,?,?)',
                     (text, sentiment, topic, reply, datetime.now().isoformat(timespec='seconds'), source))
    return cur.rowcount, int(cur.rowcount and sentiment==NEG)

def init(db, demo=True):
    db.execute("""CREATE TABLE IF NOT EXISTS reviews(
                id INTEGER PRIMARY KEY, body TEXT NOT NULL UNIQUE, sentiment TEXT NOT NULL, topic TEXT,
                reply TEXT, confirmed INTEGER DEFAULT 0, created TEXT, confirmed_at TEXT, source TEXT)""")
    if demo and not db.execute('SELECT 1 FROM reviews LIMIT 1').fetchone():
        for line in SAMPLES:
            add(db, line, '模拟')

def display_row(row):
    item = dict(row)
    if item['source'] == '模拟' and not item['confirmed']:
        item['body'] = canonical(item['body'])
        item['topic'] = canonical(item['topic'])
        # 店主可能在模拟单中手写了草稿。只有精确匹配系统模板时更新展示。
        if canonical(item['reply']) != item['reply']:
            _, standard = draft(item['body'], item['sentiment'])
            if canonical(item['reply']) == standard:
                item['reply'] = standard
    return item

def handle(db, action, data):
    if action=='reviews.signal':
        row=db.execute("SELECT count(*),coalesce(max(id),0) FROM reviews WHERE sentiment='差评' AND confirmed=0").fetchone()
        return {'count':row[0],'latest':row[1]}
    if action=='reviews.get':
        return {'rows':[display_row(row) for row in db.execute(
            """SELECT * FROM reviews ORDER BY confirmed ASC,source='录入' DESC,
               sentiment='差评' DESC, sentiment='中评' DESC, id DESC""")]}
    if action=='reviews.import':
        text = data.get('text')
        if not isinstance(text,str):
            raise ValueError('请粘贴文字评价')
        lines = [x.strip() for x in text.splitlines() if x.strip()]
        if not 1<=len(lines)<=100 or any(len(x)>500 for x in lines):
            raise ValueError('每次导入 1 到 100 条，每条最多 500 字')
        results = [add(db, line, '录入') for line in lines]
        return {'added':sum(i for i,b in results),'bad':sum(b for i,b in results)}
    if action not in ('reviews.confirm','reviews.correct','reviews.save'):
        raise ValueError('评价操作无效')
    rid = data.get('id')
    if type(rid) is not int:
        raise ValueError('请选择评价')
    row = db.execute('SELECT * FROM reviews WHERE id=? AND confirmed=0',(rid,)).fetchone()
    if not row:
        raise ValueError('评价不存在或已确认，请刷新页面')
    if action=='reviews.correct':
        label = data.get('sentiment')
        if label not in (POS, NEU, NEG):
            raise ValueError('请选择分类')
        topic, reply = draft(row['body'], label)
        db.execute('UPDATE reviews SET sentiment=?,topic=?,reply=? WHERE id=? AND confirmed=0',
                   (label,topic,reply,rid))
    else:
        reply = data.get('reply')
        if not isinstance(reply,str) or not 1<=len(reply.strip())<=300:
            raise ValueError('请填写 1 到 300 字的回复')
        reply = reply.strip()
        check = re.sub(r'[\s\u0000-\u001f\u200b-\u200f\ufeff\u2060]', '', reply)
        if not check or PRIVATE.search(check) or re.search(r'刷好评|返现|有偿好评|五星好评|改好评|删差评|最正宗|好评有礼|好评送|差评就', check):
            raise ValueError('请移除个人信息、联系方式或诱导评价的内容')
        if action=='reviews.confirm':
            if data.get('approve') is not True:
                raise ValueError('必须由店主确认')
            if db.execute('UPDATE reviews SET reply=?,confirmed=1,confirmed_at=? WHERE id=? AND confirmed=0',
                          (reply,datetime.now().isoformat(timespec='seconds'),rid)).rowcount!=1:
                raise ValueError('请勿重复确认')
        else:
            db.execute('UPDATE reviews SET reply=? WHERE id=? AND confirmed=0',(reply,rid))
    return {'id':rid}
