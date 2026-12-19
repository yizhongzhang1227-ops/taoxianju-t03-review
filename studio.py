"""Build T03 #20.  python3 studio.py [--render]  (see docs/20.md).
The web service never executes this script. Source SVGs keep live text.
"""
import base64
import json
import subprocess
import sys
from html import escape
from pathlib import Path

WEB = Path(__file__).resolve().parent / 'web'
OUT = WEB / 'print'
GREEN, CREAM, RED = '#134c3d', '#fff7e7', '#c94929'
GOLD, MINT, DARK = '#eac777', '#c3dcbd', '#09332a'
SERIF = "Songti SC,STSong,SimSun,Noto Serif CJK SC,serif"
SANS = "PingFang SC,Microsoft YaHei,Noto Sans CJK SC,sans-serif"
ROMAN = "Georgia,Times New Roman,serif"
MENU = [('鱼籽炸酱面',18),('蟹黄鱼籽炸酱面',26),('热干面',8),('香辣鸡肉炸酱面',14),
        ('财鱼烧麦',12),('香菇烧麦',10),('鱼糊粉',10),('酸梅汤',6)]
CATEGORIES = ['面食']*4+['烧麦']*2+['粉汤','饮品']
STAMP = 'AI 生成 · 画面仅作示意'
SOURCES = [
    ['HANS 汉声 ·《兰陵路，你往哪儿搬》','https://www.thepaper.cn/newsDetail_forward_18296690'],
    ['武汉市文化和旅游局出品 · 武汉过早专题（搜狐转载）','https://www.sohu.com/a/760392148_121106908'],
    ['武汉市商务局 · 2024 年武汉“十大名点”餐厅评选结果','https://sw.wuhan.gov.cn/xwdt/gzdt/202411/t20241115_2484896.shtml']
]
DISHES = [
    ('武汉过早，一拌一蒸', '带朋友来陶仙居过早，点一碗鱼籽炸酱面，再来一份财鱼烧麦。等面拌好，烧麦也稍稍放凉了。两样招牌，都跟鱼有关。', '#武汉过早 #鱼籽炸酱面 #财鱼烧麦'),
    ('面里为什么有鱼籽？', '武汉人熟悉热干面，也熟悉江里的鱼。陶宏润师傅把两样凑到了一起，用鲤鱼籽做酱，拌面的手法借了热干面的巧。面上桌，先从碗底挑一筷子。', '#鱼籽炸酱面 #武汉早餐'),
    ('烧麦里的鱼鲜藏在哪儿？', '一处在馅里，一处在米里。财鱼肉包进烧麦，糯米还要先浸过财鱼汤，再上笼蒸。下次吃的时候，可以先尝一口糯米。', '#财鱼烧麦 #武汉过早'),
    ('一根擀面杖里的讲究', '2022 年，HANS 汉声去采访陶宏润师傅。说到为什么要自己动手，他拿出擀面杖，讲起擀面时怎么使劲。早年在老会宾楼做白案练出的手艺，就藏在这一推一收里。', '#老汉口 #面点手艺'),
    ('从花楼街说起', '1992 年，陶师傅在花楼街开店，后来搬到了鄱阳街。翻开武汉市商务局公布的 2024 年武汉“十大名点”餐厅评选名单，在重油烧麦一栏，拿到创新奖的是陶仙居（鄱阳街店）。', '#武汉小吃 #汉口往事'),
    ('两个人过早，怎么点？', '想尝两样招牌，一碗鱼籽炸酱面配一份财鱼烧麦，两个人分着吃。爱吃菇香，也可以试试香菇烧麦。你平时会配一碗鱼糊粉，还是一碗热干面？', '#武汉过早 #早餐搭配'),
]
POST = ('武汉过早，一拌一蒸\n\n'
        '陶仙居的两样招牌里都藏着鱼。鱼籽炸酱面里的鲤鱼籽，拌开就能看见。财鱼烧麦里的鱼鲜，除了馅儿，还得从糯米里找。陶师傅让糯米先浸过财鱼汤，再上笼蒸。\n\n'
        '从花楼街到鄱阳街，店搬过，手艺也跟着走。翻到第 4 张，看看一根擀面杖里的讲究。要是两个人来过早，你会先拌面，还是先夹个烧麦？\n\n'
        '#陶仙居 #武汉过早 #鱼籽炸酱面 #财鱼烧麦\n图片由 AI 生成，菜品以门店实际供应为准。')

def box(x,y,w,h,fill,r=0,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" rx="{r}" {extra}/>'

def dot(x,y,r,fill,extra=''):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {extra}/>'

def line(x,y,X,Y,col,width=2,extra=''):
    return f'<path d="M{x} {y} L{X} {Y}" stroke="{col}" stroke-width="{width}" {extra}/>'

def txt(x,y,s,size,c=GREEN,face=SANS,w=500,anchor='start',spacing=0,extra=''):
    return (f'<text x="{x}" y="{y}" fill="{c}" font-family="{face}" font-size="{size}" '
            f'font-weight="{w}" text-anchor="{anchor}" letter-spacing="{spacing}" {extra}>{escape(str(s))}</text>')

def title(x,y,s,size,c=GREEN,anchor='start',spacing=0):
    return txt(x,y,s,size,c,SERIF,900,anchor,spacing)

def sign(x,y,s,fg,bg):
    return (box(x,y,57,108,bg,5) + box(x+4,y+4,49,100,'none',3,f'stroke="{fg}" stroke-width="1.5"')
            + ''.join(title(x+28.5,y+43+45*i,v,38,fg,'middle') for i,v in enumerate(s)))

def badge(x,y,col):
    bowl = ('<g fill="none" stroke-linecap="round" stroke-linejoin="round" '
            f'stroke="{col}" stroke-width="6"><path d="M1 40 H77 C70 81 9 81 1 40Z M25 77 H53 '
            'M19 28 C9 17 28 14 21 4 M32 28 C22 17 41 14 34 4 M45 28 L79 4 M52 33 L84 14"/></g>')
    return f'<g transform="translate({x} {y})">{bowl}</g>'

def head(c,cat):
    return (badge(62,58,c) + title(167,110,'陶仙居',54,c,spacing=7)
            + txt(170,139,'TAO  XIAN  JU',19,c,ROMAN,600,spacing=4.2)
            + txt(1016,102,cat,27,c,SANS,600,'end',3)
            + txt(1016,139,'W U H A N   /   B R E A K F A S T',17,c,ROMAN,500,'end',1.1)
            + line(63,174,1017,174,c,2))

def foot(c,mark,y=1431):
    return (line(64,y,1016,y,c,2)+txt(64,y+53,mark,25,c,SANS,600,spacing=2)
            + txt(1016,y+53,STAMP,24,c,SANS,500,'end'))

def wave(x,y,scale,col):
    return (f'<g transform="translate({x} {y}) scale({scale})" fill="none" stroke="{col}" stroke-width="3">'
            + ''.join(f'<path d="M0 {10*i} C130 {10*i} 115 {150+10*i} 260 {150+10*i} H410 C560 {150+10*i} 535 {10*i} 680 {10*i} H1340"/>' for i in range(10)) + '</g>')

def photo(asset,x,y,w,h,r=0,shape=None,clip='frame'):
    raw = (WEB / 'assets' / (asset+'.jpg')).read_bytes()
    data = base64.b64encode(raw).decode('ascii')
    shape=shape or box(x,y,w,h,'white',r)
    return (f'<defs><clipPath id="{clip}">{shape}</clipPath></defs>'
            f'<image clip-path="url(#{clip})" x="{x}" y="{y}" width="{w}" height="{h}" '
            f'preserveAspectRatio="xMidYMid slice" xlink:href="data:image/jpeg;base64,{data}"/>')

def wrap(name,bg,body,fmt):
    width,height={'A2':('420mm','594mm'),'A3':('297mm','420mm'),'PNG':('1080','1440')}[fmt]
    hh={'A2':1527.428571,'A3':1527.272727,'PNG':1440}[fmt]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{width}" height="{height}" viewBox="0 0 1080 {hh}" role="img">'
            f'<title>陶仙居 · {escape(name)}</title>\n{box(0,0,1080,hh,bg)}\n{body}\n</svg>')

def rings(x,y,r,c,count=3,gap=9):
    return ''.join(dot(x,y,r+i*gap,'none',f'stroke="{c}" stroke-width="2"') for i in range(count))

def first():
    return (head(GREEN,'武汉过早   /   拌') + title(540,392,'鱼籽炸酱面',185,GREEN,'middle',3)
        + wave(-20,785,1.1,'#dfb776') + rings(540,888,431,RED,3,9)
        + photo('noodles',116,464,848,848,424)
        + sign(899,488,'食面',CREAM,RED)
        + title(540,1395,'趁热，拌一碗。',52,GREEN,'middle',7)
        + foot(GREEN,'陶仙居   /   鱼籽炸酱面'))

def second():
    mask='<path d="M366 1190 V561 A357 357 0 0 1 1080 561 V1190Z" />'
    return (head(CREAM,'武汉过早   /   蒸') + wave(-130,916,1.3,'#36705b')
        + photo('shaomei',366,204,714,986,shape=mask)
        + '<path d="M351 1190 V561 A372 372 0 0 1 1095 561" stroke="#eac777" fill="none" stroke-width="2"/>'
        + ''.join(title(194,356+i*182,c,160,CREAM if i<3 else GOLD,'middle') for i,c in enumerate('糯米藏鱼鲜'))
        + sign(267,1081,'过早',CREAM,RED)
        + title(64,1327,'财鱼烧麦',102,CREAM,spacing=4)
        + txt(68,1395,'先用财鱼汤浸米，再上笼蒸。',34,GOLD,spacing=2)
        + foot(CREAM,'陶仙居   /   财鱼烧麦'))

def menu():
    rows = ''
    for i,(name,price) in enumerate(MENU):
        y = 517 + i*84 + 84 * sum(i>=k for k in (4,6,7))
        if i in [0,4,6,7]:
            group,eng={0:('面食','NOODLES'),4:('烧麦','SHAOMAI'),6:('粉汤','RICE NOODLES'),7:('饮品','DRINKS')}[i]
            rows+=box(64,y-139,952,60,GREEN,3)+txt(93,y-97,group,33,CREAM,SANS,600,spacing=5)+txt(986,y-99,eng,24,CREAM,ROMAN,600,'end',4)
        rows+=(txt(77,y-7,f'{i+1:02d}',29,RED,ROMAN,500)
            + title(152,y,name,48,DARK)
            + (txt(323,y-6,'示例搭配',27,RED,SANS,600) if name=='酸梅汤' else '')
            + line(461 if name=='酸梅汤' else 170+48*len(name),y-13,720,y-13,'#b3b4a1',2,'stroke-dasharray="3 7"')
            + txt(761,y-6,'',26,RED,SANS,600,'middle',0,f'data-sold="{name}"')
            + txt(1000,y,f'¥ {price}',50,GREEN,SANS,600,'end',0,f'data-price="{name}"'))
    return (head(GREEN,'店 内 菜 单') + title(60,327,'武汉过早',115,GREEN,spacing=2)
        + sign(573,230,'汉味',CREAM,RED) + txt(1010,286,'堂食   /   打包',32,GREEN,SANS,600,'end')
        + txt(1010,333,'参考价   /   人民币元',25,GREEN,SANS,500,'end') + '<g id="items">'+rows+'</g>'
        + foot(GREEN,'价格与供应以门店当天为准'))

def dough():
    # A rolling pin and two flour rounds, drawn as vector shapes.
    return (dot(536,798,239,CREAM)+rings(536,798,252,GOLD,2,12)
        + '<g transform="rotate(-18 540 785)">'
        + box(104,760,872,48,GREEN,24)+box(221,706,640,155,GOLD,71)
        + box(282,706,14,155,GREEN,4)+box(788,706,14,155,GREEN,4)
        + line(318,754,766,754,CREAM,6)+line(318,780,604,780,CREAM,6)+'</g>'
        + ''.join(dot(x,y,r,CREAM) for x,y,r in [(188,644,7),(225,624,13),(194,598,4),(824,942,12),(867,954,7),(831,989,6)]))

def social(n):
    bg,c,a=[(CREAM,GREEN,RED),(GREEN,CREAM,GOLD),(CREAM,GREEN,RED),(RED,CREAM,GOLD),(CREAM,GREEN,RED),(GREEN,CREAM,GOLD)][n-1]
    base=head(c,f'过早手记   {n:02d} / 06')+foot(c,'陶仙居   /   武汉过早',1349)
    if n==1:
        s=(title(59,319,'武汉过早',114,c)+sign(571,226,'汉味',CREAM,RED)
            +title(55,540,'一拌一蒸',213,c,spacing=15)
            +photo('noodles',64,639,463,523,20,clip='bowl')
            +photo('shaomei',553,639,463,523,20,clip='basket')
            +title(295,1260,'鱼籽炸酱面',55,c,'middle',3)
            +title(784,1260,'财鱼烧麦',55,c,'middle',3))
    elif n==2:
        s=(title(60,341,'面里为什么',134,c)+title(60,499,'有鱼籽？',144,a)
           + photo('detail',64,558,952,550,20)
           + txt(65,1211,'借了热干面的拌法，',46,c,SANS,600)
           + txt(65,1291,'酱里有一粒粒鲤鱼籽。',46,c,SANS,600))
    elif n==3:
        s=(title(58,336,'烧麦里的鱼鲜',124,c)
           +title(58,499,'藏在哪儿？',134,a)
           +photo('shaomei',64,558,952,550,20)
           +txt(65,1211,'财鱼肉包进馅，财鱼汤用来浸米。',46,c,SANS,600)
           +txt(65,1291,'尝尝糯米，也能吃到鲜味。',46,c,SANS,600))
    elif n==4:
        s=(title(58,335,'一根擀面杖',130,c)
           +title(58,466,'里的讲究',109,a)+dough()
           +txt(65,1181,'陶宏润师傅做过老会宾楼的白案。',46,c,SANS,600)
           +txt(65,1256,'他说，擀面不能一味使劲往前推。',46,c,SANS,600)
           +txt(66,1320,'据 HANS 汉声 2022 年采访整理',29,c))
    elif n==5:
        s=(title(58,348,'从花楼街说起',132,c)+sign(942,240,'汉口',CREAM,RED))
        for j,(year,event,detail) in enumerate([
            ('1992','花楼街','陶师傅开店。'),
            ('2002','鄱阳街','店搬到鄱阳街，卖面，也卖烧麦。'),
            ('2024','重油烧麦类创新奖','陶仙居（鄱阳街店）')]):
            y=449+265*j
            s+=line(64,y,1016,y,c)+txt(65,y+112,year,76,a,ROMAN,500)+title(311,y+112,event,68,c)+txt(317,y+193,detail,38,c)
        s+=txt(65,1301,'奖项来源   /   武汉市商务局 · 武汉“十大名点”餐厅评选',30,c)
    else:
        s=title(58,341,'两个人过早',137,c)+txt(65,437,'一人挑一样，分着吃。',46,a)
        for j,(dish,side) in enumerate([('鱼籽炸酱面','财鱼烧麦'),('热干面','香菇烧麦'),('鱼糊粉','财鱼烧麦')]):
            y=525+268*j
            s+=line(64,y,1016,y,c)+txt(65,y+116,f'0{j+1}',81,a,ROMAN)+title(236,y+116,dish,76,c)+txt(242,y+201,'配   '+side,40,c)
    return bg,base+s


def build(out=OUT):
    out.mkdir(exist_ok=True,parents=True)
    items=[]
    for key,name,fmt,bg,body in [
            ('poster-1','鱼籽炸酱面','A2',CREAM,first()),
            ('poster-2','财鱼烧麦','A2',GREEN,second()),
            ('menu','武汉过早 · 参考价','A3',CREAM,menu())]:
        (out/(key+'.svg')).write_text(wrap(name,bg,body,fmt),encoding='utf-8')
        items.append(dict(key=key,title=name,format=fmt,copy=''))
    lines=[POST]
    for i,(name,desc,tags) in enumerate(DISHES,1):
        bg,body=social(i)
        key=f'note-{i}'
        copy=f'{name}\n\n{desc}\n\n#陶仙居 {tags}\n图片由 AI 生成，菜品以门店实际供应为准。'
        (out/(key+'.svg')).write_text(wrap(name,bg,body,'PNG'),encoding='utf-8')
        items.append(dict(key=key,title=name,format='PNG',copy=copy))
        lines.append(copy)
    (out/'catalog.json').write_text(json.dumps({'items':items,'post':POST,'menu':MENU,'categories':CATEGORIES,'sources':SOURCES},ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'copy.txt').write_text(('整组文案（第 1 张为封面，第 2–6 张为正文）\n\n'+lines[0]
        +'\n\n\n六条分图文案\n\n'+'\n\n——\n\n'.join(lines[1:])+'\n\n\n店家留档 · 历史事实核对（无需随文发布）\n'
        +'\n'.join(f'{title}  {link}' for title,link in SOURCES)+'\n'),encoding='utf-8')
    return items

# Chromium prints inline SVGs as text and vectors. No user data is sent anywhere.
PRINT = r"""
const fs=require('fs'), path=require('path'), {chromium}=require('playwright');
(async () => {
  const dir=process.argv[1], browser=await chromium.launch({headless:true});
  try {
    for (let item of JSON.parse(fs.readFileSync(path.join(dir,'catalog.json'))).items) {
      const key=item.key, fmt=item.format, file=path.join(dir,key);
      const page=await browser.newPage({viewport:{width:1080,height:fmt==='PNG'?1440:1528}});
      const svg=fs.readFileSync(file+'.svg','utf8');
      const paper=fmt==='A2'?'420mm 594mm':'297mm 420mm';
      await page.setContent('<!doctype html><meta charset="utf-8"><style>html,body{margin:0;padding:0}svg{display:block;width:100%;height:auto}@page{size:'+paper+';margin:0}@media print{svg{width:100%;height:100%}body,html{height:100%}body{print-color-adjust:exact;-webkit-print-color-adjust:exact}}</style>'+svg);
      await page.evaluate(()=>document.fonts.ready);
      await page.evaluate(()=>Promise.all(Array.from(document.querySelectorAll('image'),e=>{let img=new Image;img.src=e.href.baseVal;return img.decode()})));
      const outside=await page.evaluate(()=>Array.from(document.querySelectorAll('text')).filter(t=>{let b=t.getBBox();return b.x<0||b.x+b.width>1080||b.y<0||b.y+b.height>document.querySelector('svg').viewBox.baseVal.height}).map(t=>t.textContent));
      if (outside.length) throw Error('Text outside '+key+' '+outside.join(' '));
      await page.screenshot({path:file+'.png',animations:'disabled'});
      if(fmt!=='PNG') await page.pdf({path:file+'.pdf',printBackground:true,preferCSSPageSize:true});
      console.log('rendered',key); await page.close();
    }
  } finally { await browser.close() }
})().catch(e=>{console.error(e);process.exitCode=1});
"""

if __name__=='__main__':
    build()
    if '--render' in sys.argv:
        subprocess.run(['node','-e',PRINT,str(OUT)],check=True)
