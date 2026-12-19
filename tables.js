'use strict';

async function renderTables(el){
  if(!document.querySelector('link[href^="./assets/tables.css"]')){
    const css=document.createElement('link');
    css.rel='stylesheet';
    css.href='./assets/tables.css';
    document.head.append(css);
  }
  const root=document.createElement('section');
  root.className='tx-tables';
  el.replaceChildren(root);
  const get=sel=>root.querySelector(sel);
  const glyph=id=>`<svg class="ico" aria-hidden="true"><use href="./assets/icons.svg#${id}"></use></svg>`;
  const preset=['A01','A02','A03','A04','A05','A06'];
  const customKey='txj.owner.customTables.1';
  const valid=seat=>typeof seat==='string'&&/^[A-Z0-9]{1,8}$/.test(seat);
  let seats=preset.slice(), net=null, busy=false;
  try{
    const saved=JSON.parse(localStorage.getItem(customKey)||'[]');
    if(Array.isArray(saved))seats=[...new Set([...preset,...saved.filter(valid)])];
  }catch{ /* 受限的存储环境仍可显示默认桌码。 */ }
  function persist(){
    try{localStorage.setItem(customKey,JSON.stringify(seats.filter(s=>!preset.includes(s))))}
    catch{toast('浏览器没有允许保存，自定义桌号仅本次可用')}
  }
  root.innerHTML=`
  <div class="between tx-table-heading">
    <div><h2>堂食桌码</h2><p>每桌一个固定入口，扫码自动带入桌号。</p></div>
    <div class="row"><a id="tableTrial" class="btn" href="./owner.html#trial">微信计时验收 ${glyph('ArrowRight')}</a>
    <button class="btn primary" id="tablePrint" type="button" disabled>${glyph('FileText')}整版打印</button></div>
  </div>
  <div class="card tx-table-network">
    <div role="status" aria-live="polite" id="tableNetStatus">正在检查点单地址…</div>
    <div class="row"><button type="button" class="btn" id="tableRefresh">${glyph('RefreshCw')}刷新</button>
    <button class="btn primary" type="button" id="tableNetwork" disabled>局域网点单</button></div>
  </div>
  <div class="between tx-table-controls">
    <h3>桌号列表 <small id="tableCount"></small></h3>
    <form id="tableForm" novalidate><label for="tableSeat">自定义桌号</label>
    <input id="tableSeat" placeholder="例如 B07" autocomplete="off" autocapitalize="characters" spellcheck="false"
     pattern="[A-Za-z0-9]{1,8}" aria-describedby="tableHelp" required>
    <button id="tableAdd" class="btn" type="submit">＋ 添加桌码</button></form>
  </div>
  <div id="tableHelp" role="status">桌号限 1–8 位英文字母或数字，字母自动转大写。</div>
  <div id="tableGrid" class="tx-table-grid" aria-label="桌码列表"></div>`;

  const addr=seat=>(net.url||net.local)+'?seat='+encodeURIComponent(seat);
  function code(seat){
    const qr=qrcode(0,'M');
    qr.addData(addr(seat));
    qr.make();
    return qr.createSvgTag(6,24).replace('<svg ','<svg shape-rendering="crispEdges" role="img" aria-label="'+seat+' 桌点单二维码" ');
  }
  // 单独下载的矢量桌牌也带有桌号与网络范围，避免打印后混淆。
  function download(seat,svg){
    const caption=net.url?'请连接门店同一 Wi-Fi 后扫码':'仅供本机演示 · 不可跨设备扫码';
    const card=`<svg xmlns="http://www.w3.org/2000/svg" width="400" height="494" viewBox="0 0 400 494">
    <rect width="400" height="494" fill="white"/>
    <g text-anchor="middle" fill="#134c3d" font-family="PingFang SC,Microsoft YaHei,sans-serif">
    <text x="200" y="43" font-size="20">陶仙居 · 鱼籽炸酱面</text>
    <text x="200" y="99" font-size="42" font-weight="700">${seat} 桌</text>
    <text x="200" y="470" font-size="16">${caption}</text>
    </g>${svg.replace(/width="\d+px" height="\d+px"/,'x="34" y="108" width="332" height="332"')}</svg>`;
    return 'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(card);
  }
  function links(seat,svg,expanded=false){
    const attr=` data-seat="${seat}"`;
    return `<div class="tx-table-actions">
      ${expanded?'':`<button class="btn" type="button" data-table-action="zoom"${attr} aria-label="放大 ${seat} 桌二维码">放大</button>`}
      <a class="btn" data-table-action="save"${attr} href="${download(seat,svg)}" download="陶仙居-${seat}-${net.url?'堂食桌码':'仅本机'}.svg" aria-label="保存 ${seat} 桌码为 SVG">保存</a>
      <a class="btn primary" data-table-action="open"${attr} href="${esc(addr(seat))}" target="_blank" rel="noopener noreferrer" aria-label="模拟扫码打开 ${seat} 桌">模拟扫码 ${glyph('ArrowUpRight')}</a>
    </div>`;
  }
  function card(seat){
    const svg=code(seat);
    const custom=!preset.includes(seat);
    return `<article tabindex="-1" class="card tx-table-card" data-table-seat="${seat}">
    <div class="tx-table-label"><span>陶仙居 · 堂食</span><strong>${seat} 桌</strong>
    ${custom?`<button data-table-action="remove" data-seat="${seat}" type="button" aria-label="移除自定义桌号 ${seat}">移除</button>`:''}</div>
    <div class="tx-table-code">${svg}</div>
    <div class="tx-table-caption">${net.url?'同一 Wi-Fi · 微信扫码点单':'仅本机演示 · 可模拟扫码'}</div>
    ${links(seat,svg)}</article>`;
  }
  function draw(){
    get('#tableCount').textContent=seats.length+' 桌';
    get('#tableGrid').innerHTML=net?seats.map(card).join(''):'';
  }
  function enlarge(seat){
    const svg=code(seat);
    modal(seat+' 桌',`<div class="tx-table-large"><div class="tx-table-code">${svg}</div>
      <strong>${net.url?'请连接门店同一 Wi-Fi 后扫码':'仅本机演示，请点「模拟扫码」'}</strong>
      <p>${esc(addr(seat))}</p>${links(seat,svg,true)}</div>`);
  }
  async function refresh(enable){
    if(busy||!root.isConnected)return;
    busy=true;
    const status=get('#tableNetStatus'),toggle=get('#tableNetwork');
    for(const e of root.querySelectorAll('#tableNetwork,#tableRefresh,#tablePrint,#tableAdd'))e.disabled=true;
    root.setAttribute('aria-busy','true');
    get('#tableGrid').inert=true;
    try{
      const data=await api('network',typeof enable==='boolean'?{enable}:{});
      if(!root.isConnected)return;
      const base=new URL(data.url||data.local);
      if(!['http:','https:'].includes(base.protocol)||base.search||base.hash||base.username||base.password)throw Error('点单地址无效');
      const next={url:data.url?base.href:'',local:data.local};
      const changed=!net||net.url!==next.url||net.local!==next.local;
      net=next;
      root.dataset.mode=net.url?'lan':'local';
      status.innerHTML=`<div><b>${net.url?'局域网点单已开启':'仅本机演示'}</b><code>${esc(base.host)}</code></div>
        <p>${net.url?'手机和电脑需连接同一 Wi-Fi。保持服务运行，网络地址变更后请重印桌码。':'当前桌码仅本机可用。手机扫码需连接同一可信 Wi-Fi，并开启局域网点单。'}</p>`;
      toggle.textContent=net.url?'关闭局域网':'开启局域网点单';
      toggle.setAttribute('aria-pressed',String(Boolean(net.url)));
      toggle.classList.toggle('primary',!net.url);
      if(changed){
        if(document.querySelector('#modal[open] .tx-table-large'))document.querySelector('#modal').close();
        draw();
        if(typeof enable==='boolean')toast('已按当前点单地址更新全部桌码');
      }else if(typeof enable==='boolean')toast('网络状态未改变');
    }catch(e){
      if(!root.isConnected)return;
      net=null;draw();
      root.dataset.mode='error';
      status.textContent=(e.message||'无法获取点单地址')+'。请刷新后重试。';
      toggle.textContent='局域网点单';
      if(document.querySelector('#modal[open] .tx-table-large'))document.querySelector('#modal').close();
    }finally{
      get('#tableGrid').inert=false;
      root.removeAttribute('aria-busy');
      busy=false;
      get('#tableRefresh').disabled=false;
      toggle.disabled=get('#tablePrint').disabled=get('#tableAdd').disabled=!net;
    }
  }
  get('#tableNetwork').onclick=()=>{if(net)refresh(!net.url)};
  get('#tableRefresh').onclick=()=>refresh();
  get('#tablePrint').onclick=()=>{if(net&&!busy)window.print()};
  const input=get('#tableSeat'),help=get('#tableHelp');
  input.oninput=()=>{
    input.value=input.value.replace(/[a-z]/g,c=>c.toUpperCase());
    input.removeAttribute('aria-invalid');
    help.textContent='桌号限 1–8 位英文字母或数字，字母自动转大写。';
  };
  get('#tableForm').onsubmit=e=>{
    e.preventDefault();
    if(!net||busy)return;
    const id=input.value.trim();
    if(!valid(id)){
      help.textContent='请使用 1–8 位英文字母或数字，例如 B07。';
      input.setAttribute('aria-invalid','true');input.focus();return;
    }
    if(seats.includes(id)){
      help.textContent=id+' 桌已存在，可在下方直接使用。';
    }else{
      seats.push(id);persist();draw();input.value='';
      help.textContent='已添加 '+id+' 桌。自定义桌号保存在此浏览器。';
    }
    const target=get('[data-table-seat="'+id+'"]');
    target.focus({preventScroll:true});
    target.scrollIntoView({block:'nearest'});
  };
  get('#tableGrid').onclick=e=>{
    const target=e.target.closest('[data-table-action]');
    if(!target||busy||!net)return;
    const {seat,tableAction}=target.dataset;
    if(!seats.includes(seat))return;
    if(tableAction==='zoom')enlarge(seat);
    if(tableAction==='remove'&&!preset.includes(seat)){
      seats=seats.filter(t=>t!==seat);persist();draw();
      help.textContent=seat+' 桌已从列表移除，原桌码仍可用，重新添加即可恢复。';
    }
  };
  // 导航离开时停止监听。仅在窗口重新激活或网络设置弹窗关闭时重新检查，不轮换二维码。
  const events=new AbortController();
  const observer=new MutationObserver(()=>{
    if(!root.isConnected){events.abort();observer.disconnect()}
  });
  observer.observe(document.body,{childList:true,subtree:true});
  window.addEventListener('focus',()=>refresh(),{signal:events.signal});
  document.querySelector('#modal')?.addEventListener('close',e=>{
    if(e.target.querySelector('#qrseat'))refresh();
  },{signal:events.signal});
  await refresh();
}

