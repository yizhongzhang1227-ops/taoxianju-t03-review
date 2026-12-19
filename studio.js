// #20 · Static, reproducible art files plus an optional live A3 menu.
// Only the local template is parsed as SVG. Menu values are text nodes.
async function renderStudio(el) {
  const root=document.createElement('section')
  root.className='tx-studio'
  root.setAttribute('aria-label','门店物料')
  root.innerHTML='<p>正在整理印刷文件和图文…</p>'
  el.replaceChildren(root)
  const find=q=>root.querySelector(q)
  const asset=async file=>{
    const r=await fetch('./print/'+file,{cache:'no-store'})
    if (!r.ok) throw Error('物料文件未加载，请刷新重试。')
    return r
  }
  const [catalog,template]=await Promise.all([
    asset('catalog.json').then(t=>t.json()),asset('menu.svg').then(t=>t.text())])
  if (!root.isConnected) return
  let lastFocus=null,slide=0,mode='boards',pages=[],changed=false,photoMode=false
  const slug={boards:'海报与菜单',posts:'小红书图文'}
  // The original nine IDs stay stable for existing links, shortcuts and checks.
  const items=[...catalog.items,{key:'menu-photo',title:'武汉过早 · 全图',format:'A3'}]
  const boards=[0,1,2,9],posts=[3,4,5,6,7,8]
  function draw() {
    const set=(mode==='boards'?boards:posts).map(i=>items[i])
    root.innerHTML='<div class="ts-title"><div><h2>武汉过早，一拌一蒸</h2>'+
      '<p>陶仙居双招牌 · 菜品均为 AI 生成示意图</p></div>'+
      '<div class="ts-tabs">'+Object.keys(slug).map(key=>'<button data-ts-tab="'+key+'" aria-pressed="'+(mode===key)+'">'+slug[key]+'</button>').join('')+'</div></div>'+
      '<div class="ts-shelf '+mode+'">'+set.map((item,i)=>{
        const idx=items.indexOf(item),id=item.key,label=item.format==='PNG'? (i?'正文 0'+(i+1):'封面 01'):item.format==='A2'?'A2 海报 0'+(i+1):idx===9?'A3 全图菜单':'A3 文字菜单'
        return '<article class="ts-unit"><button class="ts-pic" data-ts-i="'+idx+'" aria-label="放大预览'+item.title+'">'+
          '<img src="./print/'+id+'.png" alt="'+item.title+'" decoding="async"><span>放大预览</span></button>'+
          '<div class="ts-caption"><span>'+label+'</span><strong>'+item.title+'</strong></div>'+
          '<div class="ts-links">'+links(idx,false)+'</div></article>'
      }).join('')+'</div>'+
      (mode==='boards'?
        '<div class="ts-bar"><div><strong>用当前菜单重新排版</strong><p>菜单为参考价，酸梅汤是示例搭配。重新排版读取店主设置的菜名、价格与售罄状态，每页最多 8 款。</p></div>'+
        '<div class="ts-actions"><button class="btn" data-ts-live>生成当日菜单</button>'+
        '<button class="btn primary" data-ts-photo-live>生成当日全图菜单</button></div></div>'+
        '<p class="ts-fine">A2 竖版 420 × 594 mm · A3 竖版 297 × 420 mm。印刷请选择 PDF 并按实际尺寸输出。预览图仅供选版，印前请核对门店信息和样张。</p>':
        '<div class="ts-bar"><div><strong>整组文案</strong><p>1 张封面、5 张正文，按编号上传。点击图片可查看单张文案。</p></div>'+
        '<div class="ts-actions"><a class="btn" href="./print/copy.txt" download="陶仙居-发布文案.txt">下载全部文案</a><button class="btn primary" data-ts-copy>复制整组文案</button></div></div>'+
        '<p class="ts-body"></p>')+
      '<p class="ts-fine">菜品由 OpenAI ImageGen [1] 生成，仅作示意。工具未提供具体模型版本和权重，无需联网生成。</p>'+
      '<details class="ts-sources"><summary>店家故事与图像出处</summary>'+
      '<p>2022 年的采访记录了陶宏润师傅的擀面手艺 [2]。武汉过早专题介绍了鱼籽炸酱面和财鱼烧麦两样招牌 [3]。2024 年，陶仙居（鄱阳街店）在武汉“十大名点”餐厅评选中获得重油烧麦类创新奖 [4]。</p>'+
      '<p>历史资料不代表现售菜品。文中未采用媒体照片，价格为演示参考价。</p><p>[1] OpenAI ImageGen，制作记录见随包 docs/AI-images.md。</p>'+
      catalog.sources.map(([title,url],i)=>'<p>['+(i+2)+'] <a target="_blank" rel="noopener noreferrer" href="'+url+'">'+title+' ↗</a></p>').join('')+'</details>'+
      '<p class="ts-info" role="status"></p><dialog class="ts-dialog" aria-label="物料预览"></dialog>'
    if (mode==='posts') find('.ts-body').textContent=catalog.post
    find('dialog').addEventListener('close',()=>{lastFocus?.focus({preventScroll:true})})
  }
  function links(idx,detail) {
    const item=items[idx]
    const link=(ext,label)=>'<a href="./print/'+item.key+'.'+ext+'" download="陶仙居-'+item.key+'.'+ext+'">'+label+'</a>'
    return (item.format==='PNG'?link('png','下载 PNG'):link('pdf','印刷 PDF'))+link('svg','可编辑 SVG')+
      (detail&&item.format!=='PNG'?link('png','预览 PNG'):'')
  }
  function frame(html) {
    const d=find('dialog')
    d.innerHTML='<ui-appearance></ui-appearance><button type="button" data-ts-close aria-label="关闭预览">×</button>'+html
    if (!d.open) {lastFocus=document.activeElement;d.showModal()}
    d.scrollTop=0
    d.querySelector('[data-ts-close]').focus({preventScroll:true})
    d.onkeydown=e=>{
      if (['ArrowRight','ArrowLeft'].includes(e.key)) {
        e.preventDefault()
        d.querySelector(e.key==='ArrowRight'?'[data-ts-next]':'[data-ts-prev]')?.click()
      }
    }
  }
  function nav(pos,count){
    return '<div class="ts-step"><button class="btn" data-ts-prev aria-label="上一张">←</button><span>'+(pos+1)+' / '+count+'</span><button class="btn" data-ts-next aria-label="下一张">→</button></div>'
  }
  function preview(idx){
    const item=items[idx], isPrint=boards.includes(idx),ids=isPrint?boards:posts,pos=ids.indexOf(idx),n=ids.length
    slide=idx
    frame('<div class="ts-art"><img src="./print/'+item.key+'.png" alt="'+item.title+'"></div>'+
      '<div class="ts-meta"><small>'+(isPrint?item.format+' 竖版印刷':'小红书图文 · 1080 × 1440')+'</small>'+
      '<h3>'+item.title+'</h3><div class="ts-links">'+links(idx,true)+'</div>'+
      (isPrint?'<p>图片由 AI 生成，仅供示意。价格为参考价，印刷前请与店主核对。</p>':
      '<p class="ts-body"></p><button class="btn primary" data-ts-copy>复制这张的文案</button>')+
      '<p class="ts-info" role="status"></p>'+nav(pos,n)+'</div>')
    if (!isPrint) find('dialog .ts-body').textContent=item.copy
    find('[data-ts-prev]').onclick=()=>preview(ids[(pos+n-1)%n])
    find('[data-ts-next]').onclick=()=>preview(ids[(pos+1)%n])
  }
  function compilePage(batch,num,total) {
    const svg=new DOMParser().parseFromString(template,'image/svg+xml').documentElement
    const rows=svg.querySelector('#items')
    if (!rows) throw Error('菜单模板读取失败。')
    const defs=Array.from(rows.querySelectorAll('[data-price]'))
    const same=batch.length===defs.length && batch.every((r,i)=>r.name===defs[i].dataset.price && r.category===catalog.categories[i])
    const amount=r=>'¥ '+(r.price%100?(r.price/100).toFixed(2):r.price/100)
    if(same) {
      batch.forEach((r,i)=>{
        defs[i].textContent=amount(r)
        if (amount(r).length>6) defs[i].setAttribute('font-size','38')
        rows.querySelectorAll('[data-sold]')[i].textContent=r.available?'':'售罄'
      })
      if(total===1) return svg
    } else {
      rows.replaceChildren()
      const text=(x,y,content,size,color,anchor='start',weight=600)=>{
        const node=svg.ownerDocument.createElementNS('http://www.w3.org/2000/svg','text')
        for (let [k,v] of Object.entries({x,y,fill:color,'font-size':size,'font-weight':weight,
            'text-anchor':anchor,'font-family':'PingFang SC, Microsoft YaHei, sans-serif'})) node.setAttribute(k,v)
        node.textContent=content
        rows.appendChild(node)
      }
      batch.forEach((r,i)=>{
        const by=464+i*122,red='#c94929',green='#134c3d'
        const name=Array.from(r.name)
        text(72,by,r.category,29,red)
        if(name.length<=10) text(184,by,r.name,43,green)
        else {
          text(184,by-18,name.slice(0,16).join(''),29,green)
          text(184,by+21,name.slice(16).join(''),29,green)
        }
        if(r.name==='酸梅汤') text(344,by-5,'示例搭配',27,red)
        if(!r.available) text(706,by,'售罄',26,red)
        text(1001,by,amount(r),38,green,'end')
      })
    }
    if (total>1) {
      const t=Array.from(svg.querySelectorAll('text')).find(t=>t.textContent==='店 内 菜 单')
      if (t) t.textContent='店 内 菜 单    '+num+' / '+total
    }
    return svg
  }
  async function localPhotos(dishes) {
    const custom=new Map()
    if (!window.TXJPhotos) return custom
    for (const row of dishes) {
      const url=window.TXJPhotos.resolve(row)
      if(!/^\/dish-photo\/[a-f0-9]{24}\.jpg$/.test(url)||custom.has(url)) continue
      const res=await fetch(url,{cache:'no-store',redirect:'error'})
      if(!res.ok) throw Error('门店配图未找到，请核对菜品后重试。')
      const blob=await res.blob()
      if (blob.type!=='image/jpeg'||blob.size>1500000) throw Error('请核对门店配图的格式与大小。')
      const src=await new Promise((resolve,reject)=>{
        const reader=new FileReader()
        reader.onload=()=>resolve(reader.result)
        reader.onerror=()=>reject(Error('门店配图读取失败。'))
        reader.readAsDataURL(blob)
      })
      const img=new Image()
      img.src=src
      try{await img.decode()}catch{throw Error('门店配图无法打开，请重新上传。')}
      custom.set(url,src)
    }
    return custom
  }
  function photoPage(base, batch, num, total, custom) {
    const svg=base.cloneNode(true)
    // Re-use the eight embedded JPEGs. Never load an external or user-supplied URL.
    const slots=Array.from(svg.querySelectorAll('[data-menu-slot]'))
    const pictures=new Map(slots.map(group=>{
      const image=group.querySelector('[data-picture]')
      return ['./assets/menu/'+image.dataset.picture+'.jpg',image.cloneNode(true)]
    }))
    for(let i=0;i<slots.length;i++) {
      const group=slots[i],row=batch[i]
      if(!row) {group.remove();continue}
      // Only a matching dish name may fall back to the embedded print template.
      const local=window.TXJPhotos?.resolve?.(row)
      const fallback=catalog.menu.findIndex(item=>item[0]===row.name)
      const picture=pictures.get(local)||(!row.photo&&fallback>=0?Array.from(pictures.values())[fallback]:null)
      const node=attr=>group.querySelector('[data-'+attr+']')
      if(custom.has(local)) {
        const group=node('picture')
        group.dataset.picture='custom'
        group.querySelector('image').setAttributeNS('http://www.w3.org/1999/xlink','xlink:href',custom.get(local))
        group.querySelector('text').textContent=window.TXJPhotos.label(row)
      }
      else if(picture) node('picture').replaceWith(picture.cloneNode(true))
      else {node('picture').remove();node('empty').removeAttribute('display')}
      node('number').textContent=String((num-1)*8+i+1).padStart(2,'0')
      node('category').textContent=row.category
      node('hint').textContent=row.name==='酸梅汤'?'示例搭配':''
      const label=node('dish'), chars=Array.from(row.name)
      const size=chars.length<=6?37:chars.length<=7?32:chars.length<=16?27:21
      label.setAttribute('font-size',size)
      label.replaceChildren()
      const step=chars.length<=7?7:chars.length<=16?8:11,lines=Math.ceil(chars.length/step)
      for(let r=0;r<lines;r++){
        const part=document.createElementNS('http://www.w3.org/2000/svg','tspan')
        part.setAttribute('x','223')
        part.setAttribute('y',String(105+(r-(lines-1)/2)*(size+5)))
        part.textContent=chars.slice(step*r,step*(r+1)).join('')
        label.appendChild(part)
      }
      const price=node('price'),sold=node('sold')
      price.dataset.price=row.name;sold.dataset.sold=row.name
      const amount='¥ '+(row.price%100?(row.price/100).toFixed(2):row.price/100)
      price.textContent=amount;price.setAttribute('font-size',amount.length>6?'30':'40')
      sold.textContent=row.available?'':'售罄'
    }
    if(svg.querySelector('[data-picture="custom"]')||svg.querySelector('[data-empty]:not([display])')) {
      const note=Array.from(svg.querySelectorAll('text')).find(t=>t.textContent.includes('画面仅作示意'))
      if(note)note.textContent='配图仅供参考 · 来源见各图标识'
    }
    if(total>1) {
      const heading=Array.from(svg.querySelectorAll('text')).find(t=>t.textContent==='全 图 菜 单')
      if(heading)heading.textContent='全 图 菜 单    '+num+' / '+total
    }
    return svg
  }
  async function live(withPhotos=false){
    let photo=null
    if(withPhotos) {
      const source=await asset('menu-photo.svg').then(r=>r.text())
      photo=new DOMParser().parseFromString(source,'image/svg+xml').documentElement
      if(photo.querySelectorAll('[data-menu-slot]').length!==8)throw Error('全图菜单模板加载失败。')
    }
    const data=await api('menu')
    if (!root.isConnected) return
    if (!Array.isArray(data.items) || !data.items.length) throw Error('请先在店主后台添加菜品。')
    const custom=withPhotos?await localPhotos(data.items):null
    if(!root.isConnected || mode!=='boards')return
    photoMode=withPhotos
    pages=[]
    const total=Math.ceil(data.items.length/8)
    for(let i=0;i<data.items.length;i+=8) {
      const batch=data.items.slice(i,i+8)
      pages.push(photo?photoPage(photo,batch,i/8+1,total,custom):compilePage(batch,i/8+1,total))
    }
    changed=data.items.length!==catalog.menu.length||data.items.some((r,i)=>!r.available||r.category!==catalog.categories[i]||r.name!==catalog.menu[i][0]||r.price!==catalog.menu[i][1]*100)
    livePage(0,data.items.length)
  }
  function livePage(pos,count) {
    const name=photoMode?'当日全图菜单':'当日菜单'
    const unavailable=photoMode&&pages.some(p=>p.querySelector('[data-empty]:not([display])'))
    frame('<div class="ts-art"></div><div class="ts-meta"><small>A3 · 店主菜单 · 参考价</small>'+
      '<h3>'+name+'</h3><p>'+count+' 款菜品，已读取本次打开时的价格与售罄状态。'+
      (changed?'内容与示例版不同。':'')+'如有更新，请重新生成。</p>'+
      (unavailable?'<p>有菜品未匹配到专属图片，已注明“暂无配图”。</p>':'')+
      '<div class="ts-actions"><button class="btn primary" data-ts-print>打印或存为 PDF</button>'+
      '<button class="btn" data-ts-save>下载本页 SVG</button></div>'+
      '<p>建议使用电脑浏览器，选择 A3、纵向、无边距、缩放 100%，关闭页眉和页脚。</p>'+
      (pages.length>1?nav(pos,pages.length):'')+'</div>')
    find('.ts-art').appendChild(pages[pos].cloneNode(true))
    if (pages.length>1) {
      find('[data-ts-prev]').onclick=()=>livePage((pos+pages.length-1)%pages.length,count)
      find('[data-ts-next]').onclick=()=>livePage((pos+1)%pages.length,count)
    }
    find('[data-ts-save]').onclick=()=>{
      const blob=new Blob([new XMLSerializer().serializeToString(pages[pos])],{type:'image/svg+xml;charset=utf-8'})
      const a=document.createElement('a')
      a.href=URL.createObjectURL(blob);a.download='陶仙居-'+name+'-'+(pos+1)+'.svg'
      root.appendChild(a);a.click();a.remove()
      setTimeout(()=>URL.revokeObjectURL(a.href),30000)
    }
    find('[data-ts-print]').onclick=async e=>{
      // Keep the app and its existing print styles out of the menu print job.
      const frame=document.createElement('iframe')
      frame.className='ts-printer'
      frame.title='A3 菜单打印'
      root.querySelector('.ts-printer')?.remove()
      root.appendChild(frame)
      const doc=frame.contentDocument
      const style=doc.createElement('style')
      style.textContent='@page{size:297mm 420mm;margin:0}body,html{margin:0;padding:0}svg{width:297mm;height:419.9mm;display:block;break-after:page;-webkit-print-color-adjust:exact;print-color-adjust:exact}svg:last-child{break-after:auto}'
      doc.head.appendChild(style)
      doc.title='陶仙居-'+name
      pages.forEach(p=>doc.body.appendChild(doc.importNode(p,true)))
      if(photoMode) {
        const button=e.currentTarget
        button.disabled=true
        try{
          await Promise.all(Array.from(doc.querySelectorAll('image'),el=>{
            const img=new Image();img.src=el.href.baseVal;return img.decode()
          }))
          await doc.fonts.ready
        } catch {
          button.textContent='图片加载失败，请重试'
          return
        } finally {button.disabled=false}
        if(!button.isConnected||!find('dialog').open)return
      }
      frame.contentWindow.focus()
      frame.contentWindow.print()
      find('[data-ts-print]')?.focus({preventScroll:true})
    }
  }
  async function copy(btn){
    const scope=btn.closest('dialog')||root
    const data=scope===root?catalog.post:items[slide].copy
    const status=scope.querySelector('.ts-info')
    try { await navigator.clipboard.writeText(data);status.textContent='文案已复制。' }
    catch {
      const range=document.createRange()
      range.selectNodeContents(scope.querySelector('.ts-body'))
      const sel=window.getSelection()
      sel.removeAllRanges();sel.addRange(range)
      status.textContent='已选中文案，请使用系统复制。'
    }
  }
  root.addEventListener('click',async e=>{
    const btn=e.target.closest('button')
    if (!btn) return
    const info=find('.ts-info')
    info.textContent=''
    try {
      if(btn.hasAttribute('data-ts-tab')) {mode=btn.dataset.tsTab;draw()}
      else if(btn.hasAttribute('data-ts-i')) preview(+btn.dataset.tsI)
      else if(btn.hasAttribute('data-ts-close')) find('dialog').close()
      else if(btn.matches('[data-ts-live],[data-ts-photo-live]')) {
        const buttons=root.querySelectorAll('[data-ts-live],[data-ts-photo-live]')
        buttons.forEach(b=>{b.disabled=true})
        try {await live(btn.hasAttribute('data-ts-photo-live'))}
        finally {buttons.forEach(b=>{b.disabled=false})}
      }
      else if(btn.hasAttribute('data-ts-copy')) await copy(btn)
    } catch(err) { info.textContent=err.message }
    finally {btn.disabled=false}
  })
  draw()
}
