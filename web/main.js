'use strict';
const $=s=>document.querySelector(s), app=$('#app'), popup=$('#modal'), owner=location.pathname.startsWith('/owner');
const esc=x=>String(x??'').replace(/[&<>"']/g,y=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[y]));
const money=c=>'¥'+(c/100).toFixed(2).replace(/\.00$/,'');
const rid=()=>Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-');
const badge=`<div class="mark"><img src="/icon.svg" alt=""><div><b>陶仙居</b><small>鱼籽炸酱面</small></div></div>`;
const labels={new:'待接单',cooking:'制作中',ready:'可取餐',done:'已收款',cancel:'已取消'};
const local=['127.0.0.1','localhost'].includes(location.hostname);
let timer,lock=false,lastOrderView='';
let askVersion=0,pendingAsk=false,guestModel=null;
const UI_RELEASE='1.5.0';
if(!owner){
 const style=document.createElement('link');
 style.rel='stylesheet';style.href='/assets/seats.css?v='+UI_RELEASE;
 document.head.append(style)
}
function checkVersion(stamp){
 if(!stamp||stamp===UI_RELEASE||document.querySelector('#clientUpdate'))return;
 const box=document.createElement('div');box.id='clientUpdate';
 box.innerHTML='<span>门店已更新。购物袋会保留，请先保存编辑中的内容。</span><button type="button">刷新到新版</button>';
 box.querySelector('button').onclick=()=>location.reload();
 document.body.append(box)
}
window.addEventListener('error',e=>{
 const img=e.target;
 if(img instanceof HTMLImageElement && img.src.includes('/assets/thumbs/') && !img.dataset.retried){
  img.dataset.retried='true';
  img.src=img.src.includes('/thumbs/hero.jpg')?'/assets/noodles.jpg':img.src.replace('/assets/thumbs/','/assets/menu/');
 }
},true);
function toast(s){const t=$('#toast');t.textContent=s;t.className='on';clearTimeout(timer);timer=setTimeout(()=>t.className='',3500)}
async function api(action,data={}){
 let response;
 try{response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-TXJ':'1','X-Owner':owner?'1':'0'},body:JSON.stringify({action,data})})}
 catch(_){throw Error('门店暂时离线，请检查连接后重试')}
 let result=await response.json();
 if(!response.ok)throw Error(result.error||'操作未完成');if(result?.release)checkVersion(result.release);return result
}
function modal(title,body){popup.innerHTML=`<div class="between"><h2>`+title+`</h2><ui-appearance></ui-appearance><button class="circle" aria-label="关闭" data-x="close">×</button></div>`+body;if(!popup.open)popup.showModal();popup.scrollTop=0}
function error(e){toast(e.message);if(popup.open){let t=popup.querySelector('.error')||document.createElement('div');t.className='error';t.textContent=e.message;popup.append(t)}}
window.addEventListener('unhandledrejection',e=>error(e.reason));
function btn(label,act,id='',cls=''){return `<button type="button" class="btn ${cls}" data-x="${act}" data-id="${esc(id)}">${label}</button>`}
function chip(s,c=''){return `<span class="pill ${c}">${esc(s)}</span>`}
function sub(s){return `<p class="muted">${s}</p>`}
function orderState(o){return chip(labels[o.status],o.status==='new'?'hot':'')}
function lines(o){return o.items.map(i=>`<div class="between orderline"><span>${esc(i.name)} × ${i.qty}</span><b>${money(i.price*i.qty)}</b></div>`).join('')+(o.discount?`<div class="between green"><span>${o.coupon?'生日券':'积分'}抵扣</span><b>−${money(o.discount)}</b></div>`:'')}
let menuList=[],customer={member:null,orders:[]},cat='全部',ans=null,lastQuestion='',gallery=localStorage.getItem('txj_picture_mode')!=='no';
const linkParams=new URLSearchParams(owner?'':location.search);
const rawSeat=(linkParams.get('seat')||'').trim();
const validSeat=s=>/^[a-zA-Z0-9]{1,8}$/.test(s);
const scanSeat=validSeat(rawSeat)?rawSeat.toUpperCase():'';
const trialMode=linkParams.has('trial'),trial=linkParams.get('trial')||'';
const badTable=(linkParams.has('seat')&&!scanSeat)||linkParams.getAll('seat').length>1;
const badTrial=trialMode&&(!scanSeat||linkParams.getAll('trial').length!==1||!/^[0-9a-f]{20,32}$/i.test(trial));
let trialReady=false,openingTrial=null;
const trialNotice='本次为验收，订单不收款';
// Separate each table's basket. Keep temporary acceptance links out of regular local storage.
const basketStore=trialMode?sessionStorage:localStorage;
const basketSuffix=trialMode?':trial:'+scanSeat+':'+trial:scanSeat?':seat:'+scanSeat:'';
const basketKey='txj_cart'+basketSuffix, pendingKey='txj_pending'+basketSuffix;
function loadBag(){
 try{
   const data=JSON.parse(basketStore.getItem(basketKey)||'{}');
   return data && typeof data==='object' && !Array.isArray(data)?data:{}
 }catch{return {}}
}
let cart=loadBag(),mode='堂食',use='',nonce=basketStore.getItem(pendingKey)||rid();
let seat=scanSeat,note='';
const orderSeat=()=> mode==='堂食'?(scanSeat||seat.trim().toUpperCase()):'';
const tableLine=(delivery,table,placed=false)=>delivery==='打包'?'打包 · 不带桌号':table?'堂食 · '+table+' 桌':placed?'堂食 · 未填桌号':'堂食 · 可手填桌号';
async function mineForPage(){
 if(!trialMode)return api('mine');
 if(!trialReady)throw Error('验收链接未通过验证，请重新打开。');
 const data=await api('mine',{trial});
 return {member:null,orders:data.orders.filter(o=>o.trial&&o.seat===scanSeat)}
}
let large=localStorage.getItem('txj_large')==='true';
const cartRows=()=>Object.values(cart),sum=()=>cartRows().reduce((n,i)=>n+i.price*i.qty,0);
function save(){basketStore.setItem(basketKey,JSON.stringify(cart));basketStore.removeItem(pendingKey)}
function adjust(id,d){
 let x=menuList.find(t=>t.id===id);if(!x)return;
 let qty=(cart[id]?.qty||0)+d;if(qty>25)return toast('单个菜品最多 25 份');
 if(qty>0&&x.available)cart[id]={id,name:x.name,price:x.price,qty};else delete cart[id];
 save();nonce=rid();use='';renderMenu()
}
function changeMenu(items){
 let changed=false;
 for(let i of cartRows()){
   let n=items.find(k=>k.id===i.id);
   if(!n||!n.available){delete cart[i.id];changed=true}
   else if(i.name!==n.name||i.price!==n.price){i.name=n.name;i.price=n.price;changed=true}
 }
 if(changed){save();use='';nonce=rid();if(popup.open)popup.close();toast('价格或供应有变化，请重新核对已选菜品')}
 if(JSON.stringify(menuList)!==JSON.stringify(items)){
   if(popup.open&&popup.querySelector('.photoBig')){popup.close();toast('菜单已更新，请重新选餐')}
   ans=null;menuList=items;return true}
 return changed
}
const art=k=>`<svg class="ico" aria-hidden="true"><use href="/assets/order-icons.svg#${k}"></use></svg>`;
const categoryNames=['全部','面食','烧麦','粉汤','饮品'];
const countItems=()=>cartRows().reduce((n,i)=>n+i.qty,0);
const availablePair=()=>['鱼籽炸酱面','财鱼烧麦'].every(name=>menuList.some(i=>i.available&&i.name===name));
const isSpecial=i=>['鱼籽炸酱面','财鱼烧麦'].includes(i.name);
const tiny=i=>TXJPhotos.resolve(i).replace('/assets/menu/','/assets/thumbs/');
const actions=(i,where='')=>{
 const q=cart[i.id]?.qty||0;
 function amount(positive){
 const act=where+(positive?'plus':'minus');
 return `<button type="button" class="step ${positive?'up':'down'}" aria-label="${positive?'加一份':'减一份'}${esc(i.name)}" data-x="${act}" data-id="${i.id}" ${positive&&q>=25?'disabled':''}><span>${art(positive?'Plus':'Minus')}</span></button>`
 }
 return `<div class="stepper">${q?amount(false)+`<strong>${q}</strong>`:''}${amount(true)}</div>`
};
function dishCard(i){
 const feature=isSpecial(i),q=cart[i.id]?.qty||0;
 return `<article class="dish ${gallery||feature&&cat==='全部'?'specialty':''} ${i.available?'':'out'} ${q?'picked':''}" data-dish="${i.id}">
  <div class="foodpic">${TXJPhotos.shot(i)}${feature?'<span class="signature">招牌</span>':''}${!i.available?'<div class="unavailable">今日售罄</div>':''}</div>
  <div class="dishcopy"><h3>${esc(i.name)}</h3><div class="muted">${esc(i.description)}</div>
  <div class="price"><b>${money(i.price)}</b>${i.available?actions(i):'<span class="not-available">售罄</span>'}</div></div>
 </article>`
}
function guestTop(){
 document.body.className='visitor'+(large?' large':'');
 app.innerHTML=`<div class="guest">
 <header class="hero">
  <img src="/assets/thumbs/hero.jpg" class="brandphoto" alt="鱼籽炸酱面示意图">
  <div class="brandveil"></div>
  <div class="brand-title"><button class="readmore" data-x="story" aria-label="读读陶仙居的故事"><img class="shopmark" src="/icon.svg" alt=""><h1>陶仙居</h1>${art('ChevronRight')}</button>
   <div class="shopline">汉口过早<span></span>鱼籽炸酱面</div>
   <div class="subshop">${art('Store')}演示菜单<i></i>${trialMode?'验收专用':'到店付款'}</div></div>
  <div class="quick-display"><ui-appearance></ui-appearance>${btn(large?'标准字':'大字版','size','','type-btn')}</div>
  <small class="tag">AI 生成示意图</small>
 </header>
 <div class="front">
  <div class="dine-row">
   <div class="service" id="serving"></div>
   <div class="shortcuts">${btn(art('ReceiptText')+'订单','orders')}${trialMode?'<button class="btn" data-x="member" disabled title="验收订单不使用会员权益">'+art('UserRound')+'会员</button>':btn(art('UserRound')+'会员','member')}</div>
  </div>
  <div id="mealPair"></div>
  <div class="shelf">
   <div class="selection">
    <section class="helper">
     <form id="ask"><label for="question">${art('Sparkles')}<span>AI 帮我选</span></label>
      <input aria-label="问菜单" id="question" maxlength="120" placeholder="说说口味和预算" value="${esc(lastQuestion)}" autocomplete="off">
      <button class="query-btn" aria-label="问菜单">问 AI ${art('ArrowRight')}</button>
     </form>
     <div class="quickq" hidden>${['招牌怎么搭','20元想吃辣配饮料','15元以内'].map(x=>btn(x,'ask',x)).join('')}
       <small class="ai-note">${modelCaption()} · 只问菜品，勿填个人信息。问题与公开菜单用于推荐。</small></div>
     <div id="answer" aria-live="polite"></div>
    </section>
    <div id="menubody"></div>
    <footer class="foot">${art('CircleCheck')} 价格以门店当日为准，AI 图片已标注<br>如有忌口或食物过敏，请先向店员核实配料。${local?'<br><a href="/owner" target="_blank">打开店主台 ↗</a>':''}</footer>
   </div>
   <aside id="basket" aria-label="已选餐品"></aside>
  </div>
 </div></div>`;
 const hint=$('.quickq'),field=$('#question');
 field.onfocus=()=>{hint.hidden=false;refreshCaption()};
 field.onblur=()=>{setTimeout(()=>{if(!hint.contains(document.activeElement)&&field!==document.activeElement&&!field.value.trim())hint.hidden=true},250)};
 $('#ask').onsubmit=e=>{e.preventDefault();const q=field.value.trim();if(!q){hint.hidden=false;return}ask(q).catch(error)};
 field.onkeydown=e=>{if(e.key==='Escape'){hint.hidden=true;field.blur()}};
 field.oninput=()=>{lastQuestion=field.value;if(ans||pendingAsk){askVersion++;pendingAsk=false;ans=null;renderAnswer()}};
 renderMenu()
}
function drawServing(){
 const table=orderSeat();
 const line=tableLine(mode,table);
 const icon=mode==='堂食'?'MapPin':'ShoppingBag';
 const caption=trialMode?'<small class="trial-note">'+trialNotice+'</small>':
   scanSeat?'<small>'+(mode==='堂食'?'桌号已锁定':'切回堂食可恢复桌号')+'</small>':
   btn('模拟扫码'+art('ChevronDown'),'simulate','','seat-demo');
 $('#serving').innerHTML=`<div class="switcher">${['堂食','打包'].map(t=>`<button class="${mode===t?'here':''}" data-x="serve" data-id="${t}" aria-pressed="${mode===t}" ${trialMode&&t==='打包'?'disabled':''}>${t}</button>`).join('')}</div>
   <div id="tableContext" class="${trialMode?'trial-context':''}" aria-live="polite"><span class="seat-id">${art(icon)}${esc(line)}</span>${caption}</div>`
}
function simulateTable(){
 if(scanSeat||trialMode)return;
 const links=Array.from({length:6},(_,i)=>{
  const t='A0'+(i+1);
  return `<a class="btn seat-link" data-seat="${t}" href="/?seat=${t}">${art('MapPin')}${t} 桌</a>`
 }).join('');
 modal('模拟扫码',`<div class="seat-picker"><p>选择一张桌子，打开对应桌号的点单页。</p><div class="seat-grid">${links}</div>
 ${sub('仅模拟打开桌码链接，不会调用相机或自动下单。各桌购物袋独立，确认下单后仍会送至后厨。')}</div>`)
}
function switchMode(next){
 if(!['堂食','打包'].includes(next)||trialMode&&next!=='堂食')return;
 mode=next;drawServing()
}
function modelCaption(){
 if(!guestModel)return '获取模型配置中';
 return guestModel.available?'可用配置 · '+guestModel.label:'本机规则 · 未配置在线模型'
}
function refreshCaption(){
 const el=$('.ai-note');
 if(el)el.textContent=modelCaption()+' · 问题与公开菜单用于推荐，请勿填写个人信息。'
}
function renderAnswer(){
 const answer=$('#answer');
 const submit=$('#ask button');
 submit.disabled=pendingAsk;
 answer.dataset.source=pendingAsk?'loading':ans?.source||'idle';
 if(pendingAsk){
   answer.innerHTML=`<div class="ai-wait">${art('Sparkles')}<span>正在核对口味、预算和在售菜品…</span>${btn('收起','dismiss')}</div>`;
   return
 }
 if(!ans){answer.innerHTML='';return}
 const picks=(ans.ids||[]).map(id=>menuList.find(x=>x.id===id)).filter(x=>x&&x.available);
 const title=ans.source==='model'?ans.label+(ans.model==='deepseek-v4.1-flash-1214'?' [11]':''):'本地规则';
 answer.innerHTML=`<div class="reply"><div class="repl-h"><strong>${art('Sparkles')} ${esc(title)}</strong>${btn(art('X'),'dismiss')}</div>
 ${ans.reason?`<small class="ai-why">${esc(ans.reason)}</small>`:''}
 <p>${esc(ans.answer)}</p>
 ${picks.length?`<div class="recset">${picks.map(i=>`<button class="recitem" data-x="photoRec" data-id="${i.id}"><div class="bagthumb"><img src="${tiny(i)}" alt="${esc(i.name)}"><small>${TXJPhotos.label(i)}</small></div><b>${esc(i.name)}</b><span>${money(i.price)}</span></button>`).join('')}</div>
 <div class="ai-pick"><small>价格由本机菜单核算</small>${btn('加入推荐','pick','','primary')}</div>`:''}</div>`
}
function renderMenu(){
 drawServing();renderAnswer();
 const duo=menuList.filter(i=>i.available&&isSpecial(i));
 const price=duo.reduce((n,i)=>n+i.price,0);
 $('#mealPair').innerHTML=availablePair()&&cat==='全部'?`<button type="button" class="meal-skip" data-x="fastPair"><span><b>${cartRows().length?'已选 '+countItems()+' 份　'+money(sum()):'双招牌 · 各一份　'+money(price)}</b><small>${cartRows().length?'仅核对已选菜品，确认后下单':'鱼籽炸酱面 ＋ 财鱼烧麦'}</small></span><strong>${cartRows().length?'核对已选':'一键选好'} ${art('ChevronRight')}</strong></button>`:'';
 const selected=cartRows(),portion=c=>selected.filter(i=>c==='全部'||menuList.find(y=>y.id===i.id)?.category===c).reduce((n,i)=>n+i.qty,0);
 const cats=categoryNames.map(c=>`<button type="button" class="tabchoice" data-x="cat" data-id="${c}" aria-pressed="${cat===c}">${c}${c!=='全部'&&portion(c)?`<sup>${portion(c)}</sup>`:''}</button>`).join('');
 const matching=menuList.filter(i=>cat==='全部'||i.category===cat).sort((a,b)=>Number(isSpecial(b))-Number(isSpecial(a)));
 const special=matching.filter(i=>gallery||isSpecial(i)&&cat==='全部'),rest=matching.filter(i=>!special.includes(i));
 $('#menubody').innerHTML=`<nav class="tabs" aria-label="菜单分类">${cats}<button class="galleryToggle" aria-pressed="${gallery}" data-x="gallery" aria-label="${gallery?'恢复图文列表':'所有菜品显示大图'}" title="${gallery?'图文列表':'大图菜单'}">${gallery?art('ListChecks'):'<svg viewBox="0 0 24 24" class="ico" aria-hidden="true"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>'}<span>${gallery?'列表':'大图'}</span></button></nav>
 ${special.length?`<div class="featured ${gallery?'gallery-all':''}">${special.map(dishCard).join('')}</div>`:''}
 ${rest.length?`<div class="browse">${rest.map(dishCard).join('')}</div>`:!special.length?'<p class="muted">这个分类暂时没有菜品。</p>':''}`;
 renderBasket()
}
function cartLines(edit=true,where='side'){
 return cartRows().map(x=>{
 const i=menuList.find(y=>y.id===x.id)||x;
 const img=tiny(i);
 return `<div class="bagline">${img?`<div class="bagthumb"><img alt="${esc(i.name)}" src="${img}"><small>${TXJPhotos.label(i)}</small></div>`:''}<div class="line-name"><b>${esc(x.name)}</b><span>${money(x.price)}${edit?'':' × '+x.qty}</span></div>${edit?actions(i,where):`<strong>${money(x.price*x.qty)}</strong>`}</div>`
 }).join('')
}
function renderBasket(){
 const n=countItems(),m=customer.member;
 const content=n?`<div class="bag-body">${cartLines()}</div>`:
 `<div class="emptybag"><div class="empty-ink">${art('Soup')}</div><b>今天吃点什么？</b><p>选好的餐品会显示在这里</p>${availablePair()?btn('看看双招牌','pair'):''}</div>`;
 $('#basket').innerHTML=`<div class="deskcart">
 <div class="bag-head"><b>${art('ShoppingBag')} 已选餐品</b>${n?btn(art('Trash2')+'清空','clear','','erase'):''}</div>${content}
 <div class="bagfoot ${n?'cartbar':'idlebar'}">
 <button type="button" class="bagSum" ${n?'data-x="bag"':'disabled'} aria-label="${n?'展开已选餐品':'尚未选餐'}"><span class="bagico">${art('ShoppingBag')}${n?`<sup>${n}</sup>`:''}</span><span><b>${money(sum())}</b><small>${n?'已选 '+n+' 份':'尚未选餐'}${m&&n&&sum()>=500&&(m.voucher||m.points>=10)?' · 有优惠':''}</small></span></button>
 ${n?btn('核对订单'+art('ArrowRight'),'checkout','','accent'):'<button class="inactive" disabled>核对订单</button>'}</div>
 </div>`;
 document.body.classList.toggle('hasfood',!!n)
}
function openBag(){
 if(!cartRows().length){popup.close();return}
 modal('已选餐品',`<div class="cartdetail"><div class="between"><span>${esc(tableLine(mode,orderSeat()))}</span>${btn(art('Trash2')+'清空','clear','','erase')}</div>
 ${cartLines(true,'drawer')}<div class="payline"><span>共 ${countItems()} 份　<b>${money(sum())}</b></span>${btn('去核对','checkBag','','accent')}</div></div>`)
}
async function ask(q){
 if(!q.trim())return toast('输入预算、口味或菜名试试');
 const field=$('#question');field.blur();lastQuestion=q;field.value=q;
 const request=++askVersion;
 pendingAsk=true;ans=null;$('.quickq').hidden=true;renderAnswer();
 try{
   const result=await api('ai.guest',{q});
   if(request!==askVersion)return;
   const latest=(await api('menu')).items;
   if(request!==askVersion)return;
   if(changeMenu(latest)){renderMenu();ans={source:'local',answer:'在售菜品刚刚更新，请重新提问。',ids:[]}}
   else ans=result
 }catch(e){
   if(request===askVersion)ans={source:'local',answer:'请求未完成，仍可直接选择菜品。',reason:e.message,ids:[]}
 }finally{
   if(request===askVersion){pendingAsk=false;renderAnswer()}
 }
}
function checkout(){
 if(!cartRows().length){popup.close();return}
 if(trialMode){if(!trialReady)throw Error('验收链接未验证。');use='';mode='堂食'}
 const m=trialMode?null:customer.member,discount=use==='birthday'?500:use==='points'?100:0;
 modal('确认点单',`<div class="checkout-box">
 <div class="confirm-mode">${['堂食','打包'].map(x=>trialMode&&x==='打包'?'<button class="btn" data-x="mode" data-id="打包" disabled>'+art('ShoppingBag')+'打包</button>':btn(art(x==='堂食'?'Utensils':'ShoppingBag')+x,'mode',x,x===mode?'primary':'')).join('')}</div>
 <div class="seat-confirm"><b id="seatSummary">${esc(tableLine(mode,orderSeat()))}</b>${trialMode?'<small>'+trialNotice+'</small>':''}</div>
 <div class="confirm-list">${cartLines(false)}</div>
 <div class="fields">${mode==='堂食'?`<label>${scanSeat?'桌号已锁定':'桌号（可选）'}<input id="seat" maxlength="16" autocapitalize="characters" autocomplete="off" placeholder="如 A06" value="${esc(orderSeat())}" ${scanSeat?'readonly':''}></label>`:''}<label>口味备注<input id="note" maxlength="80" placeholder="如不加葱" value="${esc(note)}"></label></div>
 <div class="fast-notes" aria-label="常用备注">${['不加葱','少辣','酱分开'].map(t=>`<button type="button" data-x="quickNote" data-id="${t}" aria-pressed="${note.split('，').includes(t)}">${t}</button>`).join('')}</div>
 ${m&&sum()>=500&&(m.voucher||m.points>=10)?`<div class="row coupons">${btn('不用优惠','use','',!use?'primary':'')}${m.voucher?btn('生日减 5 元','use','birthday',use==='birthday'?'primary':''):''}${m.points>=10?btn('10 分抵 1 元','use','points',use==='points'?'primary':''):''}</div>`:''}
 ${discount?`<div class="between reduction"><span>本单优惠</span><b>−${money(discount)}</b></div>`:''}
 <div class="payline"><div><b>${trialMode?'试算':'应付'} ${money(sum()-discount)}</b><small>${trialMode?'仅验收，不收款':'提交即送后厨，到店付款'}</small></div>${btn('确认下单','place','','accent')}</div></div>`);
 if($('#seat')&&!scanSeat)$('#seat').oninput=e=>{
   seat=e.target.value;
   $('#seatSummary').textContent=tableLine(mode,orderSeat());
   drawServing()
 };
 $('#note').oninput=e=>{note=e.target.value;for(const b of popup.querySelectorAll('[data-x=quickNote]'))b.setAttribute('aria-pressed',String(note.split('，').includes(b.dataset.id)))}
}

async function place(){
 if(badTable||trialMode&&(!trialReady||mode!=='堂食'||use))throw Error('桌码校验未通过，请重新打开。');
 if(!cartRows().length)throw Error('请先选择餐品');
 if(mode==='堂食'&&!scanSeat){
  seat=($('#seat')?.value||'').trim();
  if(seat&&!validSeat(seat))throw Error('桌号限 1–8 位英文字母或数字，也可留空。');
  seat=seat.toUpperCase()
 }
 const total=sum()-(use==='birthday'?500:use==='points'?100:0);
 const data={items:cartRows(),mode,seat:orderSeat(),note,use,total,nonce};
 if(mode==='堂食'&&scanSeat)data.scanSeat=scanSeat;
 if(trialMode)data.trial=trial;
 basketStore.setItem(pendingKey,nonce);
 const o=await api('order',data);
 cart={};save();use='';nonce=rid();note='';popup.close();renderMenu();
 toast(tableLine(data.mode,data.seat,true)+' · '+(trialMode?'验收单 ':'取餐号 ')+o.id);
 await showOrders(o)
}
function ordersHtml(){
 const steps=trialMode?['new','cooking']:['new','cooking','ready','done'];
 return customer.orders.map((o,n)=>{
 const idx=steps.indexOf(o.status),show=idx!==-1&&(n===0||idx<3);
 const stage=show?`<div class="process${trialMode?' trial-progress':''}" aria-label="出餐进度">${steps.map((k,i)=>`<div class="${i<=idx?'met':''}" ${i===idx?'aria-current="step"':''}><i>${i<idx?art('Check'):''}</i><span>${labels[k]}</span></div>`).join('')}</div>`:'';
 return `<div class="receipt"><div class="between"><h3>${trialMode?'验收单':'取餐号'} <strong>${String(o.id).padStart(3,'0')}</strong></h3>${orderState(o)}</div>
 <div class="seat-receipt"><b>${esc(tableLine(o.mode,o.seat,true))}</b><small>${esc(o.created.replace('T',' '))}</small></div>
 ${stage}${lines(o)}${o.note?`<p class="note-line">备注　${esc(o.note)}</p>`:''}
 <div class="between due"><span>${trialMode?'验收试算 · 不收款':o.status==='done'?'已收款':o.status==='cancel'?'已取消':'到店付款'}</span><b>${money(o.total)}</b></div>
 ${!trialMode&&o.status==='done'?btn(art('RotateCcw')+'按今日价格再来一单','again',o.id,'wide'):''}</div>`
 }).join('')||`<div class="no-ticket">${art('ReceiptText')}<p>还没有订单，先选一碗面吧。</p>${btn('去点餐','close','','primary')}</div>`
}
async function showOrders(placed){
 try{customer=await mineForPage()}
 catch(e){
   if(!placed)throw e;
   toast('订单已提交，正在更新状态。')
 }
 if(placed?.created&&Array.isArray(placed.items)&&!customer.orders.some(o=>o.id===placed.id))customer.orders.unshift(placed);
 lastOrderView=ordersHtml();
 modal(trialMode?'验收订单':'我的订单',`<div id="myorders">${lastOrderView}</div>`+
  sub(trialMode?trialNotice+'，仅展示本次验收记录。':'仅显示当前浏览器最近 15 单，状态自动更新。'))
}
async function member(){
 customer=await api('mine');const m=customer.member;
 modal('街坊会员',m?`<div class="pass"><div>${esc(m.nickname)} · 累计 ${m.visits} 次消费</div><h1>${m.points} <small>积分</small></h1>${m.voucher?'本月有一张生日券，满 5 减 5':m.birth?m.birth+' 月生日券 · '+(m.used===String(new Date().getFullYear())?'本年已使用':'生日月可用'):'未设置生日月'}</div>
 ${sub('实付每满 1 元积 1 分，满 5 元可选 10 分抵 1 元或生日券。优惠在下单时锁定，取消自动退回。')}<div class="between"><b>店内消息</b>${btn(m.consent?'一键退订':'同意接收到店提醒','consent',m.consent?'off':'on',m.consent?'':'primary')}</div>${sub('仅在此会员页接收，退订立即生效。')}${m.messages.map(x=>`<div class="receipt">${esc(x.body)}${sub(x.created.replace('T',' '))}</div>`).join('')||sub('暂无店内消息')}`:
 `<div class="pass"><div>陶仙居 · 街坊卡</div><h2>吃面攒积分</h2>生日月送一张满 5 减 5 券</div>${sub('自愿加入，实付每满 1 元积 1 分。仅本浏览器识别会员，清除 Cookie 或更换浏览器将无法找回。不需要手机号，默认不接收任何提醒。')}<label>生日月（选填）<select id="birth"><option value="0">暂不提供</option>${Array.from({length:12},(_,i)=>`<option value="${i+1}">${i+1} 月</option>`).join('')}</select></label>${btn('自愿加入会员','join','','primary wide')}`)
}
async function guestAction(x,id){
 if(trialMode&&(!trialReady||['member','join','consent','use','again','simulate'].includes(x)))return;
 switch(x){
 case 'fastPair':{
   if(cartRows().length){checkout();break}
   if(!availablePair())return toast('菜品已更新，请重新选餐');
   for(const i of menuList.filter(i=>i.available&&isSpecial(i)))cart[i.id]={id:i.id,name:i.name,price:i.price,qty:1};
   save();nonce=rid();use='';renderMenu();checkout();break
 }
 case 'quickNote':{
   const value=note.split('，').filter(Boolean);
   const text=(value.includes(id)?value.filter(t=>t!==id):[...value,id]).join('，');
   if(text.length>80)throw Error('备注最多 80 字');
   $('#note').value=text;$('#note').dispatchEvent(new Event('input'));break
 }
 case 'simulate':simulateTable();break;
 case 'serve':switchMode(id);break;
 case 'bag':openBag();break;
 case 'checkBag':customer=await mineForPage();checkout();break;
 case 'sideplus':case 'sideminus':case 'drawerplus':case 'drawerminus':
   {
    const drawer=x.startsWith('drawer'), box=drawer?popup:$('.bag-body'), y=box?.scrollTop||0;
    adjust(+id,x.endsWith('plus')?1:-1);
    if(drawer){openBag();popup.scrollTop=y}
    else if($('.bag-body'))$('.bag-body').scrollTop=y;
    break;
   }
 case 'clear':modal('清空已选餐品？',sub('本次已选的 '+countItems()+' 份餐品会从购物袋移除。')+'<div class="row">'+btn('先保留','backBag')+btn('确认清空','emptyBag','','accent')+'</div>');break;
 case 'backBag':openBag();break;
 case 'emptyBag':cart={};save();use='';nonce=rid();popup.close();renderMenu();break;
 case 'gallery':gallery=!gallery;localStorage.setItem('txj_picture_mode',gallery?'yes':'no');renderMenu();break;
 case 'photoRec':TXJPhotos.display(menuList.find(t=>t.id===+id),true);break;
 case 'dismiss':askVersion++;pendingAsk=false;lastQuestion='';$('#question').value='';ans=null;renderAnswer();break;
 case 'pair':ask('招牌怎么搭').catch(error);$('#ask').scrollIntoView({block:'center'});break;
 case 'photo':TXJPhotos.display(menuList.find(t=>t.id===+id),true);break;
 case 'addPicture':adjust(+id,1);popup.close();break;
 case 'story':
 modal('一拌一蒸，汉口过早',`<div class="storyintro"><img alt="鱼籽炸酱面" src="/assets/detail.jpg"><img alt="财鱼烧麦" src="/assets/shaomei.jpg"><small class="tag">AI 生成示意图</small></div>
 <div class="storycopy">
 <p>陶宏润师傅在汉口做了多年面点。店里两样招牌，都藏着武汉人爱吃的鱼。</p>
 <p><b>一拌</b>　趁面还热，从碗底往上翻，让细小的鱼籽和酱汁裹住面条。</p>
 <p><b>一蒸</b>　财鱼烧麦的鲜味也进了米里。探店报道记下了用财鱼汤浸糯米的做法。</p>
 <p>2024 年，陶仙居鄱阳街店获武汉“十大名点”餐厅评选重油烧麦类创新奖。</p>
 <div class="muted">
 <a href="https://www.thepaper.cn/newsDetail_forward_18296690" rel="noreferrer" target="_blank">老街采访</a>　
 <a href="https://www.sohu.com/a/760392148_121106908" rel="noreferrer" target="_blank">过早探店</a>　
 <a href="https://sw.wuhan.gov.cn/xwdt/gzdt/202411/t20241115_2484896.shtml" target="_blank" rel="noreferrer">获奖名单</a></div></div>`+btn('看看今天的招牌','storymenu','','primary wide'));break;
 case 'storymenu':popup.close();ask('招牌怎么搭').catch(error);$('#ask').scrollIntoView({block:'start'});break;
 case 'again':{
   const old=customer.orders.find(x=>x.id===+id);
   const current=(await api('menu')).items;
   for(const x of old.items){
     if(!current.some(t=>t.id===x.id&&t.name===x.name&&t.available))throw Error(x.name+' 已换菜或售罄，请从今日菜单选餐');
     if(x.qty+(cart[x.id]?.qty||0)>25)throw Error('数量超过单项上限，请先调整已选菜品')
   }
   changeMenu(current);for(const x of old.items)adjust(x.id,x.qty);
   mode=old.mode;drawServing();checkout();break;
 }
 case 'size':large=!large;localStorage.setItem('txj_large',large);guestTop();break;
 case 'cat':{
 const wasSticky=$('.tabs').getBoundingClientRect().top<=1;
 cat=id;renderMenu();
 if(wasSticky)$('#menubody').scrollIntoView({block:'start'});
 break;
 }
 case 'plus':case 'minus':adjust(+id,x==='plus'?1:-1);break;
 case 'pick':if(!ans||!ans.ids.length)break;
 if(ans.ids.some(i=>(cart[i]?.qty||0)>=25))throw Error('单品份数已达上限，请先调整');
 for(const i of ans.ids)adjust(i,1);ans=null;lastQuestion='';$('#question').value='';renderAnswer();toast('推荐已加入');break;
 case 'ask':ask(id).catch(error);break;
 case 'checkout':customer=await mineForPage();checkout();break;
 case 'use':use=id;checkout();break;
 case 'mode':switchMode(id);checkout();break;
 case 'place':await place();break;
 case 'orders':await showOrders();break;
 case 'member':await member();break;
 case 'join':await api('join',{birth:+$('#birth').value});await member();break;
 case 'consent':await api('consent',{allow:id==='on'});await member();toast(id==='on'?'已订阅店内消息':'已退订');break;
 }
}
async function guestInit(){
 if(badTable||badTrial)throw Error('桌号或验收标识无效，请重新打开店主提供的链接。');
 if(trialMode){
   openingTrial??=api('trial.open',{trial,seat:scanSeat});
   const [verification,initial]=await Promise.all([openingTrial,api('menu')]);
   if(verification?.ok!==true||verification.seat!==scanSeat)throw Error('验收桌号与链接不匹配。');
   trialReady=true;changeMenu(initial.items);customer=await mineForPage()
 }else{
   const [initial,personal]=await Promise.all([api('menu'),mineForPage()]);
   changeMenu(initial.items);customer=personal
 }
 guestTop();
 api('ai.status').then(v=>{guestModel=v;refreshCaption()}).catch(()=>{guestModel={available:false};refreshCaption()});
 window.addEventListener('storage',ev=>{
  if(ev.key==='txj_large'){large=ev.newValue==='true';guestTop()}
  if(ev.storageArea===basketStore&&ev.key===basketKey){
    const current=loadBag();
    if(JSON.stringify(current)===JSON.stringify(cart))return;
    cart=current;nonce=rid();use='';
    if(popup.open && popup.querySelector('[data-x=place],.cartdetail,[data-x=emptyBag]')){popup.close();toast('其他页面已修改选餐，请重新核对')}
    renderMenu()
  }
 });
 setInterval(async()=>{try{
 if(changeMenu((await api('menu')).items))renderMenu();
 if(popup.open&&$('#myorders')){customer=await mineForPage();if($('#myorders')){const html=ordersHtml();if(lastOrderView!==html){$('#myorders').innerHTML=html;lastOrderView=html}}}
 }catch(_){toast('等待重新连接门店')}} ,2000)
}
document.addEventListener('click',async e=>{
 const node=e.target.closest('[data-x]');if(!node||lock)return;
 if(node.dataset.x==='close')return popup.close();
 lock=true;node.disabled=true;
 try{await (owner?ownerAction:guestAction)(node.dataset.x,node.dataset.id)}catch(e){error(e)}finally{node.disabled=false;lock=false}
});
async function boot(){
 if(!owner)return guestInit();
 for(const name of ['ledger','reviews','studio']){
 const l=document.createElement('link');l.rel='stylesheet';l.href='/'+name+'.css';document.head.append(l)
 }
 for(const name of ['qr','ledger','reviews','studio','tables','trial','owner']){
 await new Promise((resolve,reject)=>{const s=document.createElement('script');s.src='/'+name+'.js';s.onload=resolve;s.onerror=()=>reject(Error('无法载入 '+name));document.body.append(s)})}
 await ownerInit()
}
boot().catch(e=>{
 trialReady=false;
 const heading=trialMode?'验收链接暂不可用':badTable?'桌号无效':'暂时无法连接门店';
 app.innerHTML=`<div class="card seat-failure" role="alert"><h2>${heading}</h2><p>${esc(e.message)}</p>
 ${trialMode?'<p>本次为验收，订单不收款。验证通过后方可点单。</p>':''}<a class="btn" href="${esc(location.pathname+location.search)}">重新加载</a></div>`
})

// Opt-in keyboard operation for guests with external keyboards. Never submit on a global key.
if(!owner){
 let quickKeys=false;
 function shortcuts(on){
   quickKeys=on;
   document.querySelector('.keytip')?.remove();
   if(!on)return;
   const tip=document.createElement('div');
   tip.className='keytip';
   tip.textContent='键盘点餐　1–8 按顺序加菜　C 核对　K 退出';
   document.body.append(tip)
 }
 document.addEventListener('keydown',ev=>{
   if(ev.altKey||ev.metaKey||ev.ctrlKey||ev.isComposing||ev.repeat||ev.defaultPrevented||
      ev.target.closest('input, textarea, select, [contenteditable=true]'))return;
   const key=ev.key.toLowerCase();
   if(popup.open){
     if(quickKeys&&key==='c'&&popup.querySelector('[data-x="place"]')){
       ev.preventDefault();popup.querySelector('[data-x="place"]').focus();
     }
     return
   }
   if(key==='k'){ev.preventDefault();shortcuts(!quickKeys);return}
   if(!quickKeys)return;
   if(key==='escape')shortcuts(false);
   const cards=document.querySelectorAll('.dish');
   const target=key==='c'?document.querySelector('[data-x=checkout]'):
      /^[1-9]$/.test(key)?cards[Number(key)-1]?.querySelector('[data-x=plus]'):null;
   if(!target)return;
   ev.preventDefault();target.click()
 });
}
