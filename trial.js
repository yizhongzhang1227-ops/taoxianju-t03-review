'use strict';
// The server clock is authoritative. The running clock interpolates only between polls.
async function renderTrial(el){
 if(!document.querySelector('link[href^="./assets/trial.css"]')){
  const css=document.createElement('link');css.rel='stylesheet';css.href='./assets/trial.css';document.head.append(css)
 }
 const root=document.createElement('section');root.className='seatTrial';el.replaceChildren(root);
 const get=q=>root.querySelector(q);
 const secs=ms=>ms==null?'—':(ms/1000).toFixed(2)+' 秒';
 const preset=['A01','A02','A03','A04','A05','A06'];
 let state={},signature='',busy=false,polling=false,stamp=performance.now(),flashed='',lastSeat='A06';
 const drawCode=url=>{const qr=qrcode(0,'M');qr.addData(url);qr.make();return qr.createSvgTag(6,26)};
 const action=(id,s,cls='')=>`<button type="button" id="${id}" class="btn ${cls}">${s}</button>`;
 function history(d){
  if(!d.history?.length)return '';
  return `<section class="card test-history"><div class="between"><h3>本次运行的接单记录</h3>${action('trialExport','下载记录')}</div>
   ${d.history.map(h=>`<div class="historyLine"><span>${esc(h.seat)} 桌 · ${esc(h.created.slice(11))}</span><span>${h.lan?esc(h.client)+'（浏览器标识）':'本机演练'}</span><b>出码至接单 ${secs(h.accepted)}</b><span>打开至接单 ${secs(h.accepted-h.landed)}</span></div>`).join('')}</section>`
 }
 function frame(d){
   const live=d.active&&d.accepted==null,receipt=d.ticket,done=d.accepted!=null;
   return `<div class="between trhead"><div><h2>扫码到后厨 · 计时验收</h2><p>堂食演练，验收单不计入营业额、积分或备料。</p></div><a class="btn" href="#tables">返回堂食桌码</a></div>
   <div class="trgrid">
     <section class="card trcode">
      ${live?`<div class="between"><h2>${esc(d.seat)} 桌</h2><span class="pill">${d.lan?'微信扫一扫':'仅限本机模拟'}</span></div>
      <div class="trqr" id="trialQRCode" aria-label="${esc(d.seat)} 桌验收二维码">${drawCode(d.url)}</div>
      ${d.lan?`<p>iPhone 与电脑连接同一网络，用微信扫一扫打开，再选餐并确认下单。</p>`:`<a class="btn primary wide" id="trialOpen" href="${esc(d.url)}" target="_blank" rel="noopener">模拟扫码进入 ${esc(d.seat)} 桌 ↗</a>`}
      <div class="tr-actions">${action('trialStop',receipt?'取消验收单':'结束本轮')}${!receipt?action('trialReset','重新出码计时'):''}</div>`:`
        <div class="trsection"><b>选一张测试桌</b><span class="pill">1 分钟挑战</span></div>
        <div class="tseats">${preset.map(seat=>`<button type="button" data-tr-seat="${seat}" aria-pressed="${seat===lastSeat}">${seat}</button>`).join('')}</div>
        <label>桌号<input id="trialSeat" value="${esc(lastSeat)}" maxlength="8" autocapitalize="characters" autocomplete="off"></label>
        <p>请先打开手机微信的「扫一扫」，准备就绪再出码。出码时开始计时。</p>
        ${action('trialStart','出示微信桌码并计时','primary wide')}
        ${action('trialLocal','仅在本机演练','wide')}
        <small>微信验收将开启局域网点单。仅在可信网络使用。临时开启的服务约 10 分钟后关闭。</small>`}
     </section>
     <section class="card trkitchen" id="trialKitchen">
      <div class="between"><h3>后厨验收台</h3>${action('trialNetworkOff','关闭局域网','trclose')}</div>
      <div class="trtime"><div><span class="trcaption">${done?'出码至接单':live?'出码后已用时':'等待开始'}</span><div class="trnum" id="trialTimer">${secs(done?d.accepted:live?d.elapsed:0)}</div></div>
        <b class="trstate" id="trialState"></b></div>
      <div class="trsteps">${[['landed','手机打开链接'],['opened','菜单识别桌号'],['ordered','提交并写入验收单'],['seen','后厨显示餐票'],['accepted','后厨确认接单']].map(([k,v])=>`<div class="trstep ${d[k]!=null?'met':''}"><i></i><span>${k==='landed'&&!d.lan&&d.trial?'打开演练链接':v}</span><b>${secs(d[k])}</b></div>`).join('')}</div>
      ${d.client?`<div class="trsource">${d.lan?'浏览器标识 · '+esc(d.client):'本机演练 · 不作手机成绩'}${done?'　打开至接单 '+secs(d.accepted-d.landed):''}</div>`:''}
      <div id="trialCard">${receipt&&!d.stopped?`<div class="trreceipt"><div class="between"><h2>堂食 · ${esc(receipt.seat)} 桌</h2><b>${done?'已接单':'等待接单'}</b></div>
       ${lines(receipt)}${receipt.note?'备注　'+esc(receipt.note):''}
       <div class="between"><b>试算 ${money(receipt.total)}</b><small>验收单 · 不收款</small></div>
       ${live?action('trialAccept','后厨接单制作','accent wide'):''}</div>`:`<p class="trblank">${d.expired?'本轮已到期，请重新出码。':d.stopped?'本轮已结束。':live?'等待顾客提交，出单后请点击「后厨接单制作」。':'出码后，验收餐票会显示在这里。'}</p>`}</div>
     </section></div>
     <div class="trhelp"><b>计时口径</b>　以服务器生成本轮桌码为起点，比相机对准二维码更早。终点是后厨实际点按接单，非自动收单。另列打开链接到接单的时间。微信和设备类型由浏览器标识判断，不能据此证明扫码方式。每轮仅限一个浏览器、一单。结果保留在本机服务内存，重启前可下载。</div>
     ${history(d)}`
 }
 function tick(){
  const d=state;if(!get('#trialTimer'))return;
  const active=d.active&&d.accepted==null;
  const ms=d.accepted??(active?d.elapsed+performance.now()-stamp:0);
  get('#trialTimer').textContent=secs(ms);
  get('#trialState').textContent=d.accepted!=null?(d.lan?(d.wechat&&d.iphone?'iPhone 微信':'其他浏览器'):'本机演练')+' · '+(d.within?'60 秒内':'超过 60 秒'):active?(ms>60000?'已超时，仍可接单':d.ticket?'请接单':'计时中'):'未计时';
  get('#trialState').classList.toggle('over',ms>60000)
 }
 function paint(d,force=false){
  state=d;stamp=performance.now();
  if(!root.isConnected)return;
  const sig=[d.trial,d.active,d.opened,d.ordered,d.seen,d.accepted,d.expired,d.stopped].join('|');
  if(!force&&signature===sig){tick();return}
  signature=sig;
  if(d.seat)lastSeat=d.seat;
  root.innerHTML=frame(d);tick();
  const inp=get('#trialSeat');
  if(inp)inp.oninput=()=>{lastSeat=inp.value.trim().toUpperCase();for(const b of root.querySelectorAll('[data-tr-seat]'))b.setAttribute('aria-pressed',String(b.dataset.trSeat===lastSeat))};
  if(d.ticket&&d.active&&d.accepted==null&&!d.seen)requestAnimationFrame(()=>seen(d));
 }
 async function seen(d){
  if(document.hidden||!root.isConnected||state.trial!==d.trial||!get('#trialAccept')||flashed===d.trial)return;
  flashed=d.trial;
  try{await api('trial.seen',{trial:d.trial,id:d.ticket.id})}catch{flashed=''}
 }
 async function check(){
  if(!root.isConnected||section!=='trial'){clearInterval(poller);clearInterval(timer);return}
  if(polling||busy)return;
  polling=true;
  try{
   const d=await api('trial.state');
   if(busy||!root.isConnected)return;
   paint(d);if(d.ticket&&d.active&&d.accepted==null&&!d.seen)await seen(d)
  }catch{if(get('#trialState'))get('#trialState').textContent='等待服务重连'}finally{polling=false}
 }
 root.addEventListener('click',async e=>{
  const b=e.target.closest('button');if(!b||busy)return;
  if(b.dataset.trSeat){get('#trialSeat').value=b.dataset.trSeat;get('#trialSeat').oninput();return}
  if(b.id==='trialExport'){
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(state.history,null,2)],{type:'application/json'}));
    a.download='陶仙居-验收时间记录.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),500);return
  }
  busy=true;b.disabled=true;
  try{
    const t=state.trial;
    if(['trialStart','trialLocal','trialReset'].includes(b.id)){
      const seat=b.id==='trialReset'?state.seat:get('#trialSeat').value.trim().toUpperCase();
      const lan=b.id==='trialReset'?state.lan:b.id==='trialStart';
      if(!/^[A-Z0-9]{1,8}$/.test(seat))throw Error('桌号应为 1 至 8 位字母或数字');
      paint(await api('trial.start',{seat,lan}),true);
    }else if(b.id==='trialStop')paint(await api('trial.stop',{trial:t}),true);
    else if(b.id==='trialNetworkOff'){
      if(t&&state.active&&!state.accepted)paint(await api('trial.stop',{trial:t}),true);
      await api('network',{enable:false});toast('局域网点单已关闭');
    }else if(b.id==='trialAccept'){
      paint(await api('trial.accept',{trial:t,id:state.ticket.id}),true);
    }
  }catch(e){toast(e.message)}finally{busy=false;b.disabled=false}
 });
 const timer=setInterval(()=>{if(!root.isConnected)clearInterval(timer);else tick()},100);
 const poller=setInterval(check,500);
 await check()
}
