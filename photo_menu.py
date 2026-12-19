"""A3 photo menu. The live version edits this SVG locally in the browser."""
from base64 import b64encode
from pathlib import Path
import subprocess
import sys
from studio import (WEB, OUT, MENU, CATEGORIES, GREEN, RED, CREAM, DARK, SANS,
                    SERIF, ROMAN, box, txt, head, foot, line, title, sign, wrap, badge)

ASSETS = ('detail','crab','regan','spicy','shaomei','mushroom','fishsoup','plum')
PHOTO_DIR = WEB / 'assets' / 'menu'
STEM = 'menu-photo'


def card(index, data):
    name, price = MENU[index]
    category = CATEGORIES[index]
    match = ASSETS[index]
    x, y = 64 + 490 * (index % 2), 380 + 266 * (index//2)
    content = [
        f'<g data-menu-slot="{index}" transform="translate({x} {y})">',
        '<g data-empty="" display="none">', box(0,0,204,204,'#f0ead8'),
        badge(64,40,GREEN), txt(102,161,'暂无配图',23,GREEN,SANS,500,'middle'), '</g>',
        f'<g data-picture="{match}">',
        f'<image width="204" height="204" preserveAspectRatio="xMidYMid slice" xlink:href="data:image/jpeg;base64,{data}"/>',
        box(0,170,91,34,DARK,0,'opacity=".92"'),
        txt(45,194,'AI 生成',19,CREAM,SANS,600,'middle'), '</g>',
        txt(223,33,f'{index+1:02d}',25,RED,ROMAN,600,extra='data-number=""'),
        txt(275,32,category,21,GREEN,SANS,600,spacing=2,extra='data-category=""'),
        txt(457,32,'示例搭配' if name=='酸梅汤' else '',21,RED,SANS,600,'end',extra='data-hint=""'),
        txt(223,105,name,32 if len(name)>=7 else 37,DARK,SERIF,900,extra='data-dish=""'),
        txt(223,185,'¥ '+str(price),42,GREEN,SANS,600,extra=f'data-price="{name}"'),
        txt(457,182,'',24,RED,SANS,700,'end',extra=f'data-sold="{name}"'),
        '</g>'
    ]
    return ''.join(content)


def source(folder=PHOTO_DIR):
    body=(head(GREEN,'全 图 菜 单') + title(60,309,'武汉过早',109,GREEN,spacing=2)
          + sign(556,213,'汉味',CREAM,RED)
          + txt(1016,263,'堂食   /   打包',33,GREEN,SANS,600,'end')
          + txt(1016,310,'参考价   /   人民币元',25,GREEN,SANS,500,'end')
          + line(64,350,1016,350,GREEN,2)
          + line(540,378,540,1382,'#cbc7ad',1)
          + ''.join(line(64,y,1016,y,'#b6b59c',1.5) for y in (615,881,1147)))
    for i, asset in enumerate(ASSETS):
        content=(folder / (asset+'.jpg')).read_bytes()
        body += card(i,b64encode(content).decode('ascii'))
    body+=foot(GREEN,'价格与供应以门店当天为准',1415)
    return wrap('武汉过早 · 全图菜单 · 参考价',CREAM,body,'A3')


# Build-time only. The live menu and PDF downloads need no third-party services.
RENDER = r"""
const fs=require('node:fs'), {chromium}=require('playwright');
(async()=>{
  const file=process.argv[1], browser=await chromium.launch({headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1080,height:1528}});
    await page.setContent('<!doctype html><meta charset="utf-8"><style>html,body{margin:0;padding:0}svg{display:block;width:100%;height:auto}@page{size:297mm 420mm;margin:0}@media print{svg{height:100%}html,body{height:100%;print-color-adjust:exact;-webkit-print-color-adjust:exact}}</style>'+fs.readFileSync(file+'.svg','utf8'));
    await page.evaluate(()=>document.fonts.ready);
    await page.evaluate(()=>Promise.all(Array.from(document.querySelectorAll('image'),e=>{
      const img=new Image();img.src=e.href.baseVal;return img.decode()})));
    const bad=await page.evaluate(()=>Array.from(document.querySelectorAll('[data-dish]')).filter(t=>{
      const b=t.getBBox();return b.x+b.width>465}).map(t=>t.textContent));
    if (bad.length) throw new Error('Check label widths: '+bad.join(', '));
    await page.screenshot({path:file+'.png'});
    await page.pdf({path:file+'.pdf',printBackground:true,preferCSSPageSize:true});
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
"""

if __name__=='__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/(STEM+'.svg')).write_text(source(),encoding='utf8')
    if '--render' in sys.argv:
        subprocess.run(['node','-e',RENDER,str(OUT/STEM)],check=True)
