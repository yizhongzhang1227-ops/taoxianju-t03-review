/* 店主私有的记账工作台。音频仅提交给当前店主服务上的本地识别器。 */
async function renderLedger(el) {
  const query = {weather: '多云', demo: false}
  const host = document.createElement('div')
  host.className = 'lg-page'
  el.replaceChildren(host)
  const $ = id => host.querySelector('#lg-' + id)
  const warn = e => toast(e.message || String(e))
  const option = (value, text=value) => '<option value="'+esc(value)+'">'+esc(text)+'</option>'
  const tag = text => '<span class="lg-badge">'+esc(text)+'</span>'
  const amt = c => money(c)
  const glyph = key => '<svg class="ico" aria-hidden="true"><use href="./assets/icons.svg#'+key+'"></use></svg>'
  const empty = (key,title,hint) => '<div class="lg-zero">'+glyph(key)+'<div><strong>'+title+'</strong><small>'+hint+'</small></div></div>'
  const units = '公斤 千克 箱 袋 包 碗 份 杯 个 瓶 斤 克 盒 盘 件 根 颗 条 桶 打 把'.split(' ')
  const samples = ['卖了十二碗鱼籽炸酱面，一共二百一十六元','进了二十斤面条，花了六十元','卖了五份财鱼烧麦']
  let state = await api('ledger.get', query)
  let request = 0, stopRecording, saving=false, token=''
  const mic = !!navigator.mediaDevices?.getUserMedia && isSecureContext && window.AudioContext
  host.innerHTML = `
    <div class="lg-head">
      <div><h2>经营账本</h2><small>已收款订单自动入账，手动补记线下交易。</small></div>
      <div class="lg-top">
        <label class="lg-sample"><input id="lg-demo" type="checkbox">叠加 30 天模拟流水</label>
        <input id="lg-date" type="date" aria-label="报表截止日" max="${state.today}" value="${state.today}">
        <button id="lg-refresh" class="btn">${glyph('RefreshCw')}刷新</button>
      </div>
    </div>
    <div id="lg-note"></div>
    <div class="lg-split">
      <section class="card lg-capture">
        <div class="lg-flex"><h3>${glyph('ReceiptText')}今天记一笔</h3>${tag('仅店主可见')}</div>
        <div class="lg-voice">
          <button id="lg-talk" class="btn primary" ${mic&&state.voice?'':'disabled'}>
            <svg width="18" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
               <rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10a7 7 0 0 0 14 0m-7 7v5M8 22h8"/>
            </svg><span>开始说话</span></button>
          <button id="lg-file-btn" class="btn" ${state.voice?'':'disabled'}>导入录音</button>
          <input type="file" id="lg-file" accept="audio/*" hidden>
        </div>
        <small id="lg-vstate" aria-live="polite"></small>
        <textarea id="lg-text" aria-label="记账原话" rows="2" maxlength="180" placeholder="例如：卖了五份财鱼烧麦，收入六十元"></textarea>
        <div class="lg-flex lg-actions">
          <div>${['销售示例','进货示例','烧麦试算'].map((x,i)=>'<button data-example="'+i+'">'+x+'</button>').join('')}</div>
          <button id="lg-parse" class="btn primary">识别账目 ${glyph('ArrowRight')}</button>
        </div>
        <div id="lg-error" role="status"></div>
        <form id="lg-edit" hidden>
          <div class="lg-flex"><b>核对后再入账</b><small id="lg-source"></small></div>
          <div class="lg-form">
            <label>收支<select id="lg-kind"><option value="sell">销售</option><option value="buy">进货</option></select></label>
            <label>品名<input id="lg-name" maxlength="24" required></label>
            <label>数量<input id="lg-qty" type="number" step=".01" min=".01" max="99999" required></label>
            <label>单位<select id="lg-unit">${units.map(x=>option(x)).join('')}</select></label>
            <label>总金额（元）<input id="lg-amount" type="number" step=".01" min=".01" max="1000000" required></label>
          </div>
          <button id="lg-save" class="btn primary" type="submit">确认入账</button>
        </form>
        <details class="lg-info">
          <summary>离线语音与隐私 · 模型 [18.1]</summary>
          <p>OpenAI Whisper Large v3 Turbo（MLX Community，权重 ${esc(state.rev.slice(0,8))}）只转写语音，中文数量和金额由本地规则解析。音频在店主服务内存中处理，不保存录音和原话。</p>
          <a href="https://huggingface.co/mlx-community/whisper-large-v3-turbo" target="_blank" rel="noopener noreferrer">[18.1] 模型卡</a> ·
          <a href="https://huggingface.co/openai/whisper-large-v3-turbo" target="_blank" rel="noopener noreferrer">[18.2] 原模型</a>
        </details>
      </section>
      <section class="card lg-summary">
        <div class="lg-flex"><h3>${glyph('ChartNoAxesCombined')}收支报表</h3><div class="lg-tabs"><button id="lg-day" aria-pressed="true">日报</button><button id="lg-week" aria-pressed="false">周报</button></div></div>
        <div id="lg-range"></div><div id="lg-stats"></div>
        <div id="lg-chart"></div>
        <details id="lg-breakdown" class="lg-info">
          <summary>查看七天收支明细</summary>
          <table><thead><tr><th>日期</th><th>实收</th><th>进货</th><th>收支差额</th></tr></thead><tbody id="lg-days"></tbody></table>
        </details>
      </section>
    </div>
    <section class="card lg-stock">
      <div class="lg-flex"><h3>${glyph('CookingPot')}次日备料建议</h3><label>预计天气 <select id="lg-weather">${['多云','晴天','小雨','大雨','高温'].map(x=>option(x)).join('')}</select></label></div>
      <div id="lg-tips"></div>
    </section>
    <section class="card lg-lines">
      <div class="lg-flex"><h3>${glyph('ClipboardList')}当日流水</h3><small id="lg-count"></small></div>
      <div id="lg-entries"></div>
    </section>`
  const idle = !state.voice?'本机未配置语音包，可以手动输入。':mic?'离线转写 · 菜名自动归并，每次一笔，最长 18 秒。':'当前环境无麦克风权限，可导入录音或打字。'
  $('vstate').textContent=idle
  let weekly=false
  function summary(){
    const days=Object.keys(state.days)
    const {sell,buy}=weekly?state.week:state.daily
    $('day').setAttribute('aria-pressed',String(!weekly))
    $('week').setAttribute('aria-pressed',String(weekly))
    $('stats').innerHTML=`<div class="lg-total"><small>收支差额</small>
      <strong class="${sell<buy?'lg-negative':''}">${amt(sell-buy)}</strong></div>
      <div class="lg-pair"><span>实收 <b>${amt(sell)}</b></span><span>进货 <b>${amt(buy)}</b></span></div>`
    $('range').textContent=weekly?days[0]+' 至 '+state.day:state.day
    $('days').innerHTML=days.map(day=>{
      const d=state.days[day]
      return '<tr><td>'+day.slice(5)+'</td><td>'+amt(d.sell)+'</td><td>'+amt(d.buy)+'</td><td>'+amt(d.sell-d.buy)+'</td></tr>'
    }).join('')
    const peak=Math.max(1,...Object.values(state.days).flatMap(d=>[d.sell,d.buy]))
    $('chart').innerHTML='<div class="lg-legend"><small>近 7 天收支</small><small>'+(state.week.buy||state.week.sell?'点日期查明细':'暂无流水')+'</small></div><div class="lg-bars">'+days.map(day=>{
      const d=state.days[day]
      const title=day+' 实收 '+amt(d.sell)+'，进货 '+amt(d.buy)
      return `<button data-day="${day}" aria-pressed="${day===state.day}" title="${title}" aria-label="${title}"><span><i style="height:${100*d.sell/peak}%"></i><i style="height:${100*d.buy/peak}%"></i></span>${day.slice(5)}</button>`
    }).join('')+'</div>'
  }
  function draw(){
    const s=state
    $('date').value=s.day
    $('demo').checked=s.demo
    $('weather').value=s.weather
    $('note').innerHTML=s.demo?'<div>前 30 天已叠加模拟记录，选择昨天可看样例日报。手动记账仍会保存到今天。</div>':''
    summary()
    $('tips').innerHTML=s.observed?`
      <div class="lg-forecast">
        <div><small>面条参考</small><strong>${(s.noodles/1000).toFixed(2)} kg</strong></div>
        <div><small>鱼籽参考</small><strong>${s.roe} g</strong></div>
        <div><small>烧麦 · 两种馅</small><strong>${s.dumplings} 份</strong></div>
        <div><small>烧麦用糯米</small><strong>${s.rice} g</strong></div>
      </div>
      <div class="lg-dishes">
        ${s.advice.map(a=>'<div><small>'+esc(a.name)+'</small><strong>'+a.want+' 份</strong></div>').join('')}
      </div>
      <p>近 7 天中有 ${s.observed} 天有销售。以${esc(s.advice[0].name)}为例，${s.advice[0].qty} 份 ÷ ${s.observed} 天 × ${s.rate}%（${s.weather}）向上取整，建议备 ${s.advice[0].want} 份。</p>
      <small>天气由店主选择，系数为演示假设。按每碗面条 180 g、每碗含鱼籽的面用鱼籽 20 g、每份烧麦糯米 60 g 粗估，需结合库存调整。</small>`:
      empty('Soup','近 7 天还没有销售记录','完成一笔收款，或勾选模拟流水，查看备料估算。')
    $('count').textContent=s.day+' · '+s.rows.length+' 笔'
    $('entries').innerHTML=s.rows.length?s.rows.map(r=>`<div class="lg-entry">
      <div>${tag(r.origin)} <b>${esc(r.name)}</b> <small>${r.qty}${esc(r.unit)}</small></div>
      <div><b class="${r.kind==='buy'?'lg-out':''}">${r.kind==='buy'?'−':'+'}${amt(r.amount)}</b>
      ${r.id?'<button data-void="'+r.id+'">撤销</button>':''}</div></div>`).join(''):empty('Wallet','本日还没有流水。','已收款订单和店主确认的手记会显示在这里。')
  }
  async function reload(patch={}){
    const id=++request
    Object.assign(query,patch)
    try {
      const next=await api('ledger.get',query)
      if(id===request){state=next;draw()}
    } catch(e){
      if(id===request){Object.assign(query,{weather:state.weather,day:state.day,demo:state.demo});draw();warn(e)}
    }
  }
  draw()
  $('day').onclick=()=>{weekly=false;summary()}
  $('week').onclick=()=>{weekly=true;summary()}
  $('date').onchange=e=>reload({day:e.target.value})
  $('refresh').onclick=()=>reload()
  $('demo').onchange=e=>{weekly=e.target.checked;reload({demo:e.target.checked})}
  $('weather').onchange=e=>reload({weather:e.target.value})
  $('chart').onclick=e=>{
    const item=e.target.closest('[data-day]')
    if(item){weekly=false;reload({day:item.dataset.day})}
  }
  $('entries').onclick=async e=>{
    const id=Number(e.target.dataset.void)
    if(!id||!confirm('撤销这笔手记？报表和备料将同步更新。'))return
    try{await api('ledger.void',{id});await reload();toast('已撤销这笔手记')}catch(err){warn(err)}
  }
  function invalidate(){
    $('edit').hidden=true
    $('breakdown').open=false
    $('error').textContent=''
    token=''
  }
  $('text').oninput=invalidate
  async function parse(){
    invalidate()
    const text=$('text').value.trim()
    if(!text){$('error').textContent='请输入或说出一笔交易。';return}
    try{
      const r=await api('ledger.parse',{text})
      if(text!==$('text').value.trim())return
      for(const key of ['kind','name','qty','unit'])$(key).value=r[key]
      $('amount').value=(r.amount/100).toFixed(2)
      $('source').textContent=r.source
      $('source').classList.toggle('lg-verify',r.source.includes('请核对'))
      token=Date.now()+'-'+Math.random().toString(36).slice(2)
      $('edit').hidden=false
      $('breakdown').open=window.innerWidth>900
    } catch(e){$('error').textContent=e.message}
  }
  $('parse').onclick=parse
  host.querySelectorAll('[data-example]').forEach(b=>b.onclick=()=>{$('text').value=samples[b.dataset.example];parse()})
  $('edit').onsubmit=async e=>{
    e.preventDefault()
    if(saving||!token)return
    const data={token,kind:$('kind').value,name:$('name').value,qty:+$('qty').value,unit:$('unit').value,amount:Math.round(100*$('amount').value)}
    saving=true;$('save').disabled=true
    try{
      const res=await api('ledger.add',data)
      if(res.duplicate){
        if(!confirm('今天已有相同的手记。确认这是另一笔交易吗？'))return
        await api('ledger.add',{...data,repeat:true})
      }
      invalidate();$('text').value=''
      weekly=false;await reload({day:''});toast('已计入今天的流水')
    } catch(err){warn(err)}finally{saving=false;$('save').disabled=false}
  }
  async function transcribe(buffer){
    if(buffer.duration<.4||buffer.duration>18.1)throw Error('请选择 0.4 至 18 秒的录音。')
    const off=new OfflineAudioContext(1,Math.min(288000,Math.floor(buffer.duration*16000)),16000)
    const source=off.createBufferSource()
    source.buffer=buffer;source.connect(off.destination);source.start()
    const floats=(await off.startRendering()).getChannelData(0)
    const raw=new DataView(new ArrayBuffer(floats.length*2))
    floats.forEach((v,i)=>raw.setInt16(i*2,Math.max(-32768,Math.min(32767,v*32768)),true))
    const bytes=new Uint8Array(raw.buffer)
    let binary=''
    for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192))
    $('vstate').textContent='正在本机转写…'
    const result=await api('ledger.voice',{pcm:btoa(binary)})
    // 统一两款菜品的展示名称，文字核对后才入账。
    $('text').value=result.text.replace(/(?:财鱼|柴鱼|才鱼)烧[麦梅卖买]/g,'财鱼烧麦').replace(/香菇烧[麦梅卖买]/g,'香菇烧麦')
    await parse()
  }
  function busy(v){
    $('talk').disabled=v||!mic||!state.voice
    $('file-btn').disabled=v||!state.voice
    $('text').disabled=v
    $('parse').disabled=v
    host.querySelectorAll('[data-example]').forEach(b=>b.disabled=v)
    if(!v)$('vstate').textContent=idle
  }
  $('file-btn').onclick=()=>$('file').click()
  $('file').onchange=async e=>{
    const file=e.target.files[0];e.target.value=''
    if(!file)return
    let ctx
    try{
      if(file.size>6000000)throw Error('请选不超过 6 MB 的短录音。')
      busy(true);invalidate()
      ctx=new AudioContext()
      await transcribe(await ctx.decodeAudioData(await file.arrayBuffer()))
    }catch(e){$('error').textContent='录音读取失败。'+e.message}finally{if(ctx)ctx.close();busy(false)}
  }
  $('talk').onclick=async()=>{
    if(stopRecording){stopRecording();return}
    let stream,rec,ctx,timer
    try{
      busy(true);invalidate()
      ctx=new AudioContext()
      stream=await navigator.mediaDevices.getUserMedia({audio:true})
      if(!host.isConnected)throw Error('已取消')
      rec=new MediaRecorder(stream)
      const chunks=[]
      rec.ondataavailable=e=>chunks.push(e.data)
      rec.onstop=async()=>{
        clearInterval(timer);stopRecording=null
        stream.getTracks().forEach(t=>t.stop())
        $('talk').querySelector('span').textContent='开始说话'
        busy(true)
        try{
          if(host.isConnected)await transcribe(await ctx.decodeAudioData(await new Blob(chunks).arrayBuffer()))
        }catch(e){$('error').textContent=e.message}
        finally{ctx.close();busy(false)}
      }
      rec.start()
      stopRecording=()=>{if(rec.state==='recording')rec.stop()}
      $('talk').disabled=false
      $('talk').querySelector('span').textContent='结束录音'
      const start=Date.now()
      $('vstate').textContent='正在录音…'
      timer=setInterval(()=>{
        const elapsed=Date.now()-start
        if(!host.isConnected||elapsed>=17500)stopRecording?.()
        $('vstate').textContent='正在录音 · '+Math.ceil(elapsed/1000)+' 秒'
      },250)
    }catch(e){
      stream?.getTracks().forEach(t=>t.stop());if(ctx)ctx.close()
      busy(false);$('error').textContent='录音不可用。可导入短录音，或直接输入文字。'
    }
  }
}
