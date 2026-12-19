async function renderReviews(el) {
  const root = document.createElement('section')
  root.className='rv'
  el.replaceChildren(root)
  let rows=[], active=0, scope='待处理', query='', alert='', busy=false, latest=0
  const badges = {好评:'good', 中评:'mid', 差评:'bad'}
  const qs = s=>root.querySelector(s)
  const text = s=>esc(String(s)).replaceAll('"','&quot;')
  const glyph=key=>'<svg class="ico" aria-hidden="true"><use href="./assets/icons.svg#'+key+'"></use></svg>'
  const adoptedSources = new Map()
  const attribution = (draft,value)=>draft ?
    ((draft.value===value&&!draft.edited?'草稿来源 · ':'店主编辑 · 参考 ')+draft.label) : ''
  const canonical = value=>value.replace(/烧[梅卖買賣买麥]/g,'烧麦')
  const selected=()=>rows.find(r=>r.id===active)
  const filtered=(p)=>rows.filter(r=> (p==='已确认' ? r.confirmed : p==='待处理' ? !r.confirmed : !r.confirmed && r.sentiment===p) &&
      (!query || canonical(r.body).includes(canonical(query))||canonical(r.topic).includes(canonical(query))))
  const ellipsis = s=>s.length>42?s.slice(0,42)+'…':s
  const hasChanges = ()=>qs('#rv-reply') && qs('#rv-reply').value!==selected().reply
  function choose(id) {
    if (hasChanges() && !confirm('离开将丢弃未保存的编辑。继续吗？')) return false
    active=id
    return true
  }
  async function update(id=0) {
    const data=await api('reviews.get')
    rows=data.rows
    latest=rows.reduce((m,r)=>!r.confirmed&&r.sentiment==='差评'?Math.max(m,r.id):m,0)
    if (!root.isConnected) return
    active=id
    display()
  }
  // Each editor owns its request. Replacing the editor makes late responses inert.
  function attachAssistant(r,reply) {
    const panel=qs('.rv-ai-output'), ask=qs('[data-rv=ai]'), label=qs('#rv-label')
    const credit=qs('.rv-provenance')
    const saved=adoptedSources.get(r.id)
    let proposal=null, previous=null, turn=0, adopted=saved?.value===r.reply?saved:null
    const current=n=>n===turn && panel.isConnected && qs('#rv-reply')===reply && selected()===r
    function source(){
      credit.textContent=attribution(adopted,reply.value)
    }
    function fill(value){
      reply.value=value
      reply.dispatchEvent(new Event('input',{bubbles:true}))
      reply.focus({preventScroll:true})
    }
    function clear(){
      ++turn
      proposal=null
      previous=null
      panel.removeAttribute('aria-busy')
      panel.removeAttribute('data-state')
      panel.replaceChildren()
      ask.disabled=false
    }
    function notice(message){
      clear()
      panel.dataset.state='local'
      panel.textContent=message
    }
    function use(){
      if(!proposal || label.value!==r.sentiment) return
      if(reply.value!==r.reply && reply.value!==proposal.value &&
        !confirm('采用这条建议会替换当前编辑，保存前可撤销。继续吗？')) return
      const next=proposal
      clear()
      previous={value:reply.value,adopted}
      adopted=next
      fill(next.value)
      panel.dataset.state='used'
      panel.innerHTML='<span>已填入编辑框，尚未保存。</span><button type="button" data-rv="undo">撤销采用</button>'
    }
    function undo(){
      if(!previous)return
      if(reply.value!==adopted.value && !confirm('撤销会恢复采用前的文字，后续编辑将丢失。继续吗？'))return
      const back=previous
      clear()
      adopted=back.adopted
      fill(back.value)
    }
    async function suggest(){
      if(ask.disabled || !Number.isInteger(r.id) || r.confirmed)return
      if(label.value!==r.sentiment){
        notice('分类已改变，请先按分类重拟，或恢复原分类再试。')
        return
      }
      clear()
      const n=turn
      ask.disabled=true
      panel.dataset.state='pending'
      panel.setAttribute('aria-busy','true')
      panel.innerHTML='<span>正在拟回复，可继续编辑原稿。</span><button type="button" data-rv="dismiss">停止等待</button>'
      let timer
      try {
        const wait=new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error('limit')),45000)})
        const result=await Promise.race([api('ai.review',{id:r.id}),wait])
        if(!current(n))return
        if(label.value!==r.sentiment){clear();return}
        const model=result?.source==='model'
        const value=typeof result?.answer==='string'?canonical(result.answer.trim()):''
        if(!value || !['model','local'].includes(result?.source) || value.length>reply.maxLength){
          notice('没有取得可用建议，原草稿已保留。可直接编辑或再试。')
          return
        }
        const id=String(result.model||'').trim().slice(0,110)
        const defaultModel=id==='deepseek-v4.1-flash-1214'
        const name=defaultModel?'DeepSeek V4.1 Flash 1214':(id||'版本未标明')
        const title=model?name+' [9]'+(defaultModel?' [11]':''):'本地规则'
        const elapsed=Number.isFinite(result.elapsed)&&result.elapsed>=0?' · '+(result.elapsed/1000).toFixed(1)+' 秒':''
        const reason=!model?String(result.reason||'未获得模型回复，已改用本地规则。').slice(0,180):''
        proposal={value,label:title}
        panel.dataset.state=model?'model':'local'
        panel.innerHTML='<div class="rv-ai-name"><b>'+(model?'AI 建议':'本地草稿')+'</b><small>'+text(title+elapsed)+'</small></div>'+
          (model && id && id!==name?'<small class="rv-model-id">'+text(id)+'</small>':'')+
          (reason?'<small class="rv-ai-reason">'+text(reason)+'</small>':'')+
          '<p>'+text(value)+'</p><div class="rv-ai-buttons"><button type="button" data-rv="dismiss">保留原稿</button>'+
          '<button type="button" class="btn" data-rv="adopt">采用建议</button></div>'
      }catch(e){
        if(!current(n))return
        if(/已确认|已归档|不存在|已失效/.test(e?.message||'')){
          notice('这条评价可能已变更或归档。原稿已保留，请先复制需要的内容再刷新。')
        }else{
          notice((e?.message==='limit'?'等待超时。':'暂时无法获取建议。')+'原草稿已保留，可继续编辑或按分类重拟。')
        }
      }finally{
        clearTimeout(timer)
        if(current(n)){ask.disabled=false;panel.removeAttribute('aria-busy')}
      }
    }
    label.addEventListener('change',clear)
    reply.addEventListener('input',source)
    source()
    ask.onclick=()=>{if(!busy)suggest()}
    panel.onclick=e=>{
      if(busy)return
      const key=e.target.closest('button')?.dataset.rv
      if(key==='adopt')use()
      if(key==='undo')undo()
      if(key==='dismiss')clear()
    }
    // Preserve attribution after an explicit save, only while this page is open.
    return ()=>{
      if(adopted)adoptedSources.set(r.id,{label:adopted.label,value:reply.value.trim(),
        edited:adopted.edited||adopted.value!==reply.value})
      else adoptedSources.delete(r.id)
    }
  }
  let noteSource=null
  function display() {
    const list=filtered(scope)
    if (!list.some(r=>r.id===active)) active=list[0]?.id||0
    const r=selected()
    const saved=r&&adoptedSources.get(r.id)
    const credit=saved?.value===r?.reply?attribution(saved,r?.reply):''
    const bad=rows.filter(r=>r.sentiment==='差评'&&!r.confirmed).length
    const line=alert || (bad ? '有 '+bad+' 条差评待处理，请优先核对。' : '当前没有待处理的差评。')
    root.innerHTML='<div class="rv-top">'+
      '<div><h2>外卖评价</h2><small>模拟评价 '+rows.filter(r=>r.source==='模拟').length+' 条 · 所有回复只保存在本机</small></div>'+
      '<button class="btn primary" data-rv="import">＋ 导入评价</button></div>'+
      '<div role="alert" class="rv-alert '+(bad?'warn':'')+'"><span>'+glyph(bad?'Info':'BadgeCheck')+text(line)+'</span>'+
      (bad?'<button data-rvf="差评">查看差评 →</button>':'')+'</div>'+
      '<div class="rv-tab">'+['待处理','差评','中评','好评','已确认'].map(t=>
      '<button data-rvf="'+t+'" aria-pressed="'+(t===scope)+'">'+t+' <b>'+filtered(t).length+'</b></button>').join('')+
      '</div><div class="rv-cols"><div class="card rv-list"><form class="rv-search">'+
      '<input id="rv-query" value="'+text(query)+'" aria-label="查找评价" placeholder="搜索内容或问题类型" type="search" maxlength="100"><button>查找</button>'+
      (query?'<button type="button" data-rv="reset">清除</button>':'')+
      '</form><div class="rv-inbox">'+
      (list.map(x=>'<button data-rvid="'+x.id+'" aria-current="'+(active===x.id)+'"><span class="rv-meta"><i class="'+badges[x.sentiment]+'">'+x.sentiment+'</i><strong>'+text(x.topic)+'</strong><small>'+text(x.source)+' · '+String(x.id).padStart(3,'0')+'</small></span><span class="rv-line">'+text(ellipsis(x.body))+'</span></button>').join('')||'<p>这个列表暂时为空。</p>')+
      '</div></div><div class="card rv-detail">'+
      (r ? '<div class="rv-meta"><i class="'+badges[r.sentiment]+'">'+r.sentiment+'</i><strong>'+text(r.topic)+'</strong>'+
      '<small>'+text(r.source)+' · '+String(r.id).padStart(3,'0')+'</small></div>'+
      '<blockquote>'+text(r.body)+'</blockquote>'+
      (r.confirmed ? '<h3>'+glyph('BadgeCheck')+'店主已确认</h3><p>'+text(r.reply)+'</p>'+
      (credit?'<small class="rv-provenance">'+text(credit)+'</small>':'')+
      '<small>'+text(r.confirmed_at.replace('T',' '))+' · 仅在本机归档，未发到外卖平台</small><div class="rv-cta"><button class="btn primary" data-rv="copy">复制回复</button></div>' :
      '<div class="rv-fix"><label for="rv-label">修正分类</label><select id="rv-label">'+['好评','中评','差评'].map(t=>'<option '+(t===r.sentiment?'selected':'')+'>'+t+'</option>').join('')+'</select>'+
      '<button data-rv="correct">按分类重拟</button></div>'+
      '<div class="rv-ai"><div class="rv-ai-tools"><button type="button" class="btn" data-rv="ai" aria-controls="rv-ai-output">'+
      '<svg aria-hidden="true" viewBox="0 0 24 24" class="ico"><path d="M10 4q1 8 8 9-7 1-8 9-1-8-8-9 7-1 8-9ZM19 2v6m-3-3h6"/></svg>AI 拟回复</button>'+
      '<small>仅向模型提供主题、情绪和菜名，不传评价原文。</small></div>'+
      '<div id="rv-ai-output" class="rv-ai-output" role="status" aria-live="polite"></div></div>'+
      '<div class="rv-title"><h3><label for="rv-reply">'+glyph('MessageSquareText')+'回复草稿</label></h3><small class="rv-count"></small></div>'+
      '<textarea id="rv-reply" rows="5" maxlength="300">'+text(r.reply)+'</textarea>'+
      '<small class="rv-provenance"></small><small>请核对事实、称呼与隐私，勿添加联系方式。</small>'+
      '<div class="rv-cta"><button class="btn" data-rv="save">保存草稿</button><button class="btn primary" data-rv="preview">核对回复 →</button></div>') :
      '<div class="rv-empty">'+glyph('MessageSquareText')+'<h3>暂无所选评价</h3><p>试试其他分类，或导入新的评价。</p></div>')+
      '</div></div><dialog aria-labelledby="rv-title"></dialog>'
    const reply=qs('#rv-reply')
    noteSource=null
    if(reply){
      const count=()=>{qs('.rv-count').textContent=reply.value.length+' / '+reply.maxLength}
      reply.addEventListener('input',count)
      count()
      noteSource=attachAssistant(r,reply)
    }
    const picked=qs('[aria-current=true]')
    if (picked) qs('.rv-inbox').scrollTop=picked.offsetTop
  }
  function dialog(kind) {
    const dlg=qs('dialog')
    dlg.innerHTML='<ui-appearance></ui-appearance>'+(kind==='import'?'<h3 id="rv-title">导入本地评价</h3><p>一行一条，最多 100 条，重复内容会跳过。请先移除姓名、地址、电话等个人信息。</p>'+
      '<textarea autofocus id="rv-input" rows="6" maxlength="50100" aria-label="评价内容" placeholder="在此粘贴已脱敏的评价"></textarea>':
      '<h3 id="rv-title">请核对这条回复</h3><blockquote>'+text(selected().body)+'</blockquote><p>'+text(qs('#rv-reply').value)+'</p>'+
      '<small class="rv-provenance">'+text(qs('.rv-provenance').textContent)+'</small><small>确认后回复将锁定，支持手动复制。系统不会自动发送或联系顾客。</small>')+
      '<div class="rv-error" role="alert"></div><div class="rv-cta"><button class="btn" data-rv="cancel">取消</button>'+
      '<button class="btn primary" data-rv="'+(kind==='import'?'read':'approve')+'">'+(kind==='import'?'导入并分类':'店主确认并归档')+'</button></div>'
    dlg.showModal()
  }
  root.onsubmit=e=>{
    e.preventDefault()
    if (busy||!choose(0))return
    query=qs('#rv-query').value.trim()
    display()
  }
  root.onclick=async e=>{
    const b=e.target.closest('button')
    if(!b || busy)return
    const {rv:a,rvf:t,rvid:id}=b.dataset
    if(t && choose(0)){scope=t;query='';alert='';display();return}
    if(id && choose(+id)){
      const offset=qs('.rv-inbox').scrollTop
      display();qs('.rv-inbox').scrollTop=offset
      if(innerWidth<760) qs('.rv-detail').scrollIntoView({block:'nearest'})
      return
    }
    if (!a || ['ai','adopt','undo','dismiss'].includes(a))return
    busy=true
    try{
      if(a==='recent' && choose(0)){query='';scope='差评';alert='';await update()}
      if(a==='reset' && choose(0)){query='';display()}
      if(a==='import' && (!hasChanges()||confirm('导入将丢弃未保存的编辑。继续吗？')))dialog('import')
      if(a==='cancel')qs('dialog').close()
      if(a==='read'){
        const res=await api('reviews.import',{text:qs('#rv-input').value})
        alert='已导入 '+res.added+' 条新评价，新增差评 '+res.bad+' 条。'
        if(!res.added)alert='没有新增评价，重复内容已跳过。'
        toast(alert);qs('dialog').close()
        scope=res.bad?'差评':'待处理';query=''
        await update()
      }
      if(a==='correct'){
        if(!confirm('重新起草会替换已保存或正在编辑的草稿，继续吗？'))return
        await api('reviews.correct',{id:active,sentiment:qs('#rv-label').value})
        adoptedSources.delete(active)
        scope='待处理';alert=''
        await update(active);toast('已按所选分类重拟')
      }
      if(a==='preview'){
        if (!qs('#rv-reply').value.trim()) {toast('请填写回复');return}
        dialog('preview')
      }
      if(a==='save' || a==='approve'){
        const confirmReply=a==='approve'
        const draft=qs('#rv-reply')
        draft.readOnly=true
        try{
          await api(confirmReply?'reviews.confirm':'reviews.save',{id:active,reply:draft.value,approve:confirmReply})
          noteSource?.()
          alert=''
          if(confirmReply){qs('dialog').close();scope='已确认';query=''}
          await update(active)
          toast(confirmReply?'已在本机归档，未对外发送':'已保存草稿')
        }finally{draft.readOnly=false}
      }
      if(a==='copy'){
        try{
          await navigator.clipboard.writeText(selected().reply)
          toast('已复制，请在对应平台核对后使用')
        }catch{
          const range=document.createRange();range.selectNodeContents(qs('.rv-detail p'))
          const sel=window.getSelection();sel.removeAllRanges();sel.addRange(range)
          toast('已选中内容，请手动复制')
        }
      }
    }catch(err){
      if(qs('dialog[open]')) qs('.rv-error').textContent=err.message
      else toast(err.message)
    }finally{busy=false}
  }
  await update()
  // 第二个本机窗口导入差评时，只更新提醒，避免覆盖正在编辑的草稿。
  async function checkNew() {
    if(!root.isConnected)return
    try{
      if(!busy && !document.hidden) {
        const state=await api('reviews.signal')
        if(!busy && root.isConnected && state.latest>latest){
          latest=state.latest
          const box=qs('.rv-alert')
          box.classList.add('warn')
          box.innerHTML='<span>其他窗口有新差评，当前 '+Number(state.count)+' 条待处理。</span><button data-rv="recent">刷新差评 →</button>'
        }
      }
    }catch{ /* 网络恢复后自动重试，保留编辑内容。 */ }
    if(root.isConnected)setTimeout(checkNew,5000)
  }
  setTimeout(checkNew,5000)
}
