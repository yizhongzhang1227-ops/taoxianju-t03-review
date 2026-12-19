'use strict';
const ownerTheme=document.createElement('link');
ownerTheme.rel='stylesheet';
ownerTheme.href='./assets/owner-ui.css';
document.head.append(ownerTheme);
const ownerAiTheme=document.createElement('link');
ownerAiTheme.rel='stylesheet';
ownerAiTheme.href='./assets/owner-ai.css';
document.head.append(ownerAiTheme);
let ownerCategory='全部', kitchenView='';
const tabs={
 home:['今日经营','House',''],ai:['AI 店长','ChartNoAxesCombined',''],kitchen:['后厨接单','ChefHat','17'],tables:['堂食桌码','QrCode','17'],trial:['计时验收','Hourglass','17'],menu:['菜单管理','BookOpen','17'],
 ledger:['记账备料','Mic','18'],reviews:['评价回复','MessageSquareText','19'],
 studio:['门店物料','Image','20'],members:['街坊会员','Users','21'],about:['门店与说明','Info','']
};
let section='',snapshot,filters='进行中',demoMembers=false,refreshing=false;
const icon=k=>`<svg class="ico" aria-hidden="true"><use href="./assets/icons.svg#${k}"></use></svg>`;
const stat=(name,value,desc,ic)=>`<div class="card stat"><div class="between"><span class="muted">${name}</span>${icon(ic)}</div><b>${value}</b><small>${desc}</small></div>`;
const gap=(message,ic='CookingPot')=>`<div class="empty">${icon(ic)}${message}</div>`;
const linkTo=(k,name,cls='')=>`<a class="btn ${cls}" href="#${k}">${name} ${icon('ArrowRight')}</a>`;
const activeOrders=()=>snapshot.orders.filter(o=>!['done','cancel'].includes(o.status));
const pending=()=>activeOrders().filter(x=>x.status==='new');
const stages=[['new','待接单','Hourglass'],['cooking','制作中','CookingPot'],['ready','可取餐','ShoppingBag']];
const eatMode=o=>esc(o.mode)+(o.seat?' · '+esc(o.seat)+' 桌':'');
function elapsed(o){
 const n=Math.max(0,Math.floor((Date.now()-Date.parse(o.created))/60000));
 return !Number.isFinite(n)?'':n<1?'刚下单':n<60?n+' 分钟前':Math.floor(n/60)+' 小时 '+n%60+' 分钟前'
}
function statusSteps(open,asFilter=false){
 return `<div class="op-steps">${stages.map(([k,name,ic])=>{
 const inner=`${icon(ic)}<span>${name}</span><strong>${open.filter(o=>o.status===k).length}</strong>`;
 return asFilter?`<button type="button" data-x="step" data-id="${k}" aria-pressed="${filters==='进行中'&&kitchenView===k}" class="op-step s-${k}">${inner}</button>`:
 `<a data-view="${k}" href="#kitchen" class="op-step s-${k}">${inner}</a>`
 }).join('')}</div>`
}
function home(){
 const d=snapshot,open=activeOrders().reverse(),paid=d.orders.filter(o=>o.status==='done'&&o.paid?.startsWith(d.today)),sales=paid.reduce((a,b)=>a+b.total,0);
 const sold=d.items.filter(i=>!i.available),counts=new Map();
 for(const order of paid)for(const i of order.items)counts.set(i.name,(counts.get(i.name)||0)+i.qty);
 const best=Array.from(counts).sort((a,b)=>b[1]-a[1]).slice(0,4);
 const shortcuts=[
  ['menu','更新供应',sold.length?'售罄 '+sold.length+' 款，查看供应状态':'店内菜品均在售'],
  ['reviews','回复评价',d.bad+' 条差评待处理，含模拟评价'],
  ['ledger','记进货与备料','查看今日流水和明日用量'],
  ['studio','重印菜单','使用当前售价和供应状态']
 ];
 return `<section class="banner op-top"><div class="op-welcome"><span class="op-picture"><img src="./assets/thumbs/detail.jpg" alt="鱼籽炸酱面 AI 示意图"><small>AI 生成</small></span><div><h2>陶仙居 · 门店概览</h2><p class="muted">${d.today.replaceAll('-',' / ')}　汉口过早</p></div></div>
 <div class="row"><a class="btn" href="#tables">堂食桌码</a><a class="btn" target="_blank" href="./">预览点单页 ${icon('ArrowUpRight')}</a>${linkTo('kitchen','进入后厨','accent')}</div></section>
 <section class="stats op-mainstats">${stat('今日点单实收',money(sales),paid.length?'客单价 '+money(Math.round(sales/paid.length)):'按今日确认收款统计','Wallet')}${stat('待接单',pending().length,'共 '+open.length+' 单进行中','ChefHat')}${stat('已完成',paid.length,'今日已收款订单','ReceiptText')}${stat('在售菜品',d.items.length-sold.length,'售罄 '+sold.length+' 款','Soup')}</section>
 <a class="ai-quick" href="#ai"><span class="oai-glyph">${icon('ChartNoAxesCombined')}</span><span><strong>AI 店长</strong><span>查今日实收和复购率，问出餐与备料</span></span><span class="oai-open">去提问 ${icon('ArrowRight')}</span></a>
 <div class="op-board"><div><section class="card op-live"><div class="between"><h3>后厨动态</h3><a href="#kitchen" class="op-more">全部订单 ${icon('ArrowRight')}</a></div>
 ${statusSteps(open)}
 ${open.length?open.slice(0,5).map(o=>`<a class="op-order" data-view="${o.status}" href="#kitchen"><strong>#${String(o.id).padStart(3,'0')}</strong><div><b>${eatMode(o)}</b><span class="muted">${o.items.map(i=>esc(i.name)+' × '+i.qty).join('、')}</span></div><time data-start="${o.id}">${elapsed(o)}</time>${orderState(o)}</a>`).join(''):gap('暂时没有进行中的订单。<br>顾客点单后，这里会自动更新。')}
 </section>
 ${best.length?`<section class="card section op-best"><div class="between"><h3>今日畅销</h3><small class="muted">已收款 · 按份数</small></div>${best.map(([name,n])=>`<div class="op-rank"><span>${esc(name)}</span><i><em style="width:${n/best[0][1]*100}%"></em></i><b>${n} 份</b></div>`).join('')}</section>`:''}</div>
 <section class="card op-work"><h3>门店待办</h3>${shortcuts.map(([k,n,t])=>`<a class="tile" href="#${k}"><span>${icon(tabs[k][1])}</span><div><b>${n}</b><div class="muted">${t}</div></div>${icon('ArrowRight')}</a>`).join('')}
 ${sold.length?sub('售罄中 · '+sold.map(i=>esc(i.name)).join('、')):''}</section></div>`
}
function kitchen(){
 const open=activeOrders(),live=filters==='进行中',closed=snapshot.orders.filter(o=>['done','cancel'].includes(o.status));
 const show=live?open.filter(o=>!kitchenView||o.status===kitchenView).reverse():closed;
 return `<div class="op-pagehead between"><div><h2>后厨出餐台</h2>${sub('未完成订单按下单时间排列，收款确认后入账。')}</div>
 <div class="row op-switch"><a class="btn" href="#trial">验收餐票</a>${['进行中','今日已结束'].map((t,i)=>btn(t+' '+(i?closed.length:open.length),'filter',t,t===filters&&!kitchenView?'primary':'')).join('')}</div></div>
 ${statusSteps(open,true)}
 ${!show.length?gap('暂无'+(kitchenView?labels[kitchenView]:filters)+'订单') :`<div class="queue">${show.map(o=>{
 const next={new:['接单制作','cooking'],cooking:['通知取餐','ready'],ready:['核对收款','done']}[o.status];
 return `<article class="card ticket s-${o.status}" data-order="${o.id}">
 <div class="between op-id"><h2>#${String(o.id).padStart(3,'0')}</h2>${orderState(o)}</div>
 <div class="between op-channel"><strong>${eatMode(o)}</strong><span>${o.created.slice(11,16)}${next?` · <time data-start="${o.id}">${elapsed(o)}</time>`:''}</span></div>
 <div class="op-lines">${lines(o)}</div>
 ${o.note?`<p class="note"><strong>备注</strong>　${esc(o.note)}</p>`:''}
 <div class="between op-total"><b>${money(o.total)}</b>${next?`<div class="row">${btn('取消','cancel',o.id)}${btn(next[0],next[1],o.id,'primary')}</div>`:orderState(o)}</div></article>`}).join('')}</div>`}`
}
function ownerMenu(){
 const items=snapshot.items, categories=['全部',...new Set(items.map(i=>i.category)),'已售罄'];
 const match=(i,c)=>c==='全部'||(c==='已售罄'?!i.available:i.category===c);
 const shown=items.filter(i=>match(i,ownerCategory));
 return `<div class="between op-pagehead"><div><h2>门店菜单</h2>${sub('更新后顾客端同步显示，历史订单保留原价。')}</div>
 <div class="row">${linkTo('studio','制作菜单')}${btn('＋ 添加菜品','edit',0,'primary')}</div></div>
 <div class="row op-cats">${categories.map(c=>btn(esc(c)+' '+items.filter(i=>match(i,c)).length,'ocategory',esc(c),ownerCategory===c?'primary':'')).join('')}</div>
 <section class="card op-list">${shown.map(i=>`<div class="tableline" data-menu="${i.id}">${TXJPhotos.shot(i,'admin')}<div class="adminName"><b>${esc(i.name)}</b> ${chip(i.category)}${i.available?'':' '+chip('已售罄','hot')}<div class="muted">${esc(i.description)}</div></div><b>${money(i.price)}</b>${btn(i.available?'标售罄':'恢复供应','toggle',i.id,i.available?'':'accent')}${btn('编辑','edit',i.id)}</div>`).join('')||gap('此分类暂无菜品','Soup')}</section>
 <div class="row section">${linkTo('studio','按现价制作菜单')}${btn('查看桌码','qr')}</div>`
}
function menuEdit(id){
 const i=snapshot.items.find(t=>t.id===id)||{id:0,name:'',category:'面食',description:'',price:0,available:1};
 modal(i.id?'编辑菜品':'添加菜品',`<label>菜名<input id="dishname" maxlength="32" value="${esc(i.name)}"></label>
 <div class="fields"><label>参考单价（元）<input type="number" step=".01" min=".01" max="9999" id="dishprice" value="${i.price/100}"></label><label>分类<select id="category">${['面食','烧麦','粉汤','饮品'].map(k=>`<option ${k===i.category?'selected':''}>${k}</option>`).join('')}</select></label></div>
 <label>菜品介绍<textarea id="desc" maxlength="65">${esc(i.description)}</textarea></label>
 ${TXJPhotos.fields(i)}
 <label><input id="available" type="checkbox" ${i.available?'checked':''}> 当前可售</label>${btn('保存并更新菜单','save',id,'primary wide')}`)
 TXJPhotos.editor(i)
}
function memberships(){
 const ms=snapshot.members.filter(x=>Boolean(x.demo)===demoMembers),bought=ms.filter(x=>x.visits>0).length,repeat=ms.filter(x=>x.visits>1).length,
 allow=ms.filter(x=>x.consent).length;
 return `<div class="between op-pagehead"><div><h2>街坊会员</h2>${sub('复购率按累计已收款至少两次的会员数 ÷ 有消费的会员数计算。')}</div><div class="row op-switch">${btn('本机入会','ms','0',!demoMembers?'primary':'')}${btn('模拟会员','ms','1',demoMembers?'primary':'')}</div></div>
 <section class="stats">${stat('会员数',ms.length,demoMembers?'仅模拟数据':'仅本机新入会','Users')}${stat('复购率',bought?+(repeat/bought*100).toFixed(1)+'%':'—',repeat+' 人复购 / '+bought+' 人消费','ChartNoAxesCombined')}${stat('已订阅',allow,'仅会员页消息','MessageSquareText')}${stat('可用积分',ms.reduce((s,x)=>s+x.points,0),'已扣除锁定积分','BadgeCheck')}</section>
 <div class="grid2 op-members"><section class="card"><div class="between"><h3>街坊名册</h3>${chip(demoMembers?"模拟名单":"本机入会")}</div>${ms.map(m=>`<div class="tableline"><div><b>${esc(m.nickname)}</b><div class="muted">消费 ${m.visits} 次 · ${m.points} 分</div></div>${chip(m.consent?'已订阅':'未订阅')}</div>`).join('')||gap('还没有会员。顾客端点「会员」即可自愿加入。','Users')}</section>
 <div><section class="card"><h3>到店提醒</h3>${sub('仅在会员页展示。发送时再次核对订阅状态，不发短信或微信。')}
 ${demoMembers?chip('模拟会员不接收消息'):`<label>提醒内容<textarea id="notice" rows="3" maxlength="90">街坊，今天想吃面还是烧麦？来之前可以先看看今天的菜单。</textarea></label>${allow?btn('核对接收范围','notice',allow,'primary wide'):sub('当前没有同意接收提醒的会员。')}`}</section>
 <section class="card section"><h3>积分与生日券</h3>${sub('实付每满 1 元积 1 分。消费满 5 元，可用 10 分抵 1 元或生日月券抵 5 元。每年限用一张，取消订单自动退回。')}</section></div></div>`
}
async function qrDialog(enable){
 const previous=popup.open&&$('#qrseat')?$('#qrseat').value:'';
 const net=await api('network',enable==null?{}:{enable}),url=net.url||net.local;
 modal('顾客点单码',`<div class="row section"><a class="btn" href="#tables">六桌演示与打印</a><a class="btn" href="#trial">微信计时验收</a></div><div id="qrview" class="qr"></div><label>桌号（可选）<input id="qrseat" maxlength="8" placeholder="例如 A06"></label>
 ${sub(net.url?'已开启局域网点单，仅在可信 Wi-Fi 下使用。顾客扫码可提交演示订单。':'当前只在本机运行。需要手机扫码时，请将手机与本机连入同一可信 Wi-Fi 并开启局域网点单。')}
 <div class="row">${btn(net.url?'关闭局域网':'开启局域网点单','network',net.url?'off':'on','primary')}<a class="btn" id="dlqr" download="陶仙居点单码.svg">保存桌码</a></div>`)
 function draw(){
 const seat=$('#qrseat').value.trim().toUpperCase();
 if(!/^[A-Z0-9]{0,8}$/.test(seat)){$('#dlqr').hidden=true;$('#qrview').textContent='请输入 1 至 8 位英文字母或数字';return}
 $('#dlqr').hidden=false;
 const loc=url+(seat?'?seat='+encodeURIComponent(seat):'');
 const code=qrcode(0,'M');code.addData(loc);code.make();const svg=code.createSvgTag(5,22);
 $('#qrview').innerHTML=svg+`<div><a target="_blank" href="${esc(loc)}">${esc(loc)}</a></div>`;
 $('#dlqr').href='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg)
 }
 $('#qrseat').value=previous;$('#qrseat').oninput=draw;draw()
}
function about(){
 return `<div class="banner"><img src="./assets/shaomei.jpg" alt="AI 生成财鱼烧麦"><span class="eyebrow">汉口　/　陶仙居</span><h1>面要拌，烧麦要蒸。</h1><p>从街坊的两样过早，看一家店的手艺。</p><small class="tag">AI 生成示意图</small></div>
 <div class="grid2 section info"><section class="card"><h2>从老店到今天的菜单</h2>
 <p><b>汉口的面点手艺</b>　陶宏润学过多家武汉老字号的面点，曾在会宾酒楼做白案。老店的炸酱面和烧麦各有几种口味。<a href="https://www.thepaper.cn/newsDetail_forward_18296690" target="_blank" rel="noreferrer">[1] 兰陵路老店采访</a></p>
 <p><b>鱼籽和财鱼</b>　探店报道记录了陶师傅由花楼街到鄱阳街的经历，以及将鲤鱼籽用于拌面、用财鱼汤浸糯米做烧麦的思路。<a href="https://www.sohu.com/a/760392148_121106908" target="_blank" rel="noreferrer">[2] 2024 年探店</a></p>
 <p><b>2024 年</b>　鄱阳街店获武汉“十大名点”餐厅评选重油烧麦类创新奖。<a href="https://sw.wuhan.gov.cn/xwdt/gzdt/202411/t20241115_2484896.shtml" target="_blank" rel="noreferrer">[3] 武汉市商务局名单</a></p>
 <p><b>2025 年</b>　湖北日报在山海关路“山海食记”的报道中提到陶仙居鱼籽杂酱面。<a href="https://news.hubeidaily.net/mobile/c_3599537.html" target="_blank" rel="noreferrer">[4] 湖北日报</a></p>
 ${sub('以上为公开历史资料。菜单价格、配方、店址与营业时间以店主当日确认为准。')}</section>
 <section class="card" id="ownerModelDetails"><h2>功能与模型</h2>
 <p><b>17 顾客问菜单</b>　<span class="op-llm">所配置的模型</span> 按在售菜单回答问题。未配置或模型请求失败时，由本地规则按菜单、口味词和预算推荐。</p>
 <p><b>21 街坊会员</b>　服务端用本地规则核价、核销、计算积分和复购率。</p>
 <p><b>18 语音记账</b>　可选离线 OpenAI Whisper large-v3-turbo，MLX 转换权重 mlx-community/whisper-large-v3-turbo，修订 a4aaeec0。仅转文字，金额由本地规则解析、店主确认。无权重可用文字。</p>
 <a href="https://huggingface.co/openai/whisper-large-v3-turbo" target="_blank">[5] 原始模型卡</a>　<a href="https://huggingface.co/mlx-community/whisper-large-v3-turbo" target="_blank">[6] MLX 权重</a>　<a href="https://arxiv.org/abs/2212.04356" target="_blank">[7] Whisper 论文</a>
 <p><b>19 评价回复</b>　本地关键词分类。店主可用 <span class="op-llm">所配置的模型</span> 辅助起草，模型不可用时采用本地模板。确认只做本地归档，未连接外卖平台。</p>
 <p><b>20 图文</b>　开发时使用 OpenAI ImageGen 制作九张菜品图，工具未返回具体模型版本或权重。排版和重印使用本地模板。<a href="https://developers.openai.com/api/docs/guides/image-generation/" target="_blank">[8] 图像生成文档（仅作背景）</a></p>
 <p><b>AI 店长 · 经营助手</b>　<span class="op-llm">所配置的模型</span> 仅接收公开菜单、非敏感问题和去标识的运营概况。实收、客单价等经营数据在本机计算。账目、核算出的金额、订单原文和顾客资料不会发给模型。仅需本机核算的问题无需联网，模型请求未成功时会标明本机规则和原因。助手不会自动执行操作。</p>
 <p><b>模型与接口</b>　<span id="op-llm-status">正在核对配置。</span>模型标识 <code id="op-llm-id">待确认</code>。赛事通道见 [9]，对话请求格式见 [10]，默认版本说明见 [11]。</p>
 <a href="https://llm.markyin.com/saig/" target="_blank" rel="noreferrer">[9] SAIG 赛事通道</a>　<a href="https://api-docs.deepseek.com/api/create-chat-completion" target="_blank" rel="noreferrer">[10] DeepSeek 对话接口</a>　<a href="https://api-docs.deepseek.com/zh-cn/news/news261214/" target="_blank" rel="noreferrer">[11] 官方版本说明（2026-12-14）</a>
 ${sub('陶仙居门店系统 1.5.0 · 本机演示版。未接收银支付、短信或外卖平台，非店方授权的正式营业页面。')}</section></div>`
}
function ownerModelName(meta){
 const id=typeof meta?.model==='string'?meta.model.trim():'';
 if(id==='deepseek-v4.1-flash-1214')return 'DeepSeek V4.1 Flash 1214';
 return id||'版本未标明';
}
function bindModelNotes(){
 const details=$('#ownerModelDetails');
 api('ai.status').then(s=>{
   if(!details?.isConnected)return;
   const reference=s.model==='deepseek-v4.1-flash-1214'?' [11]':'';
   for(const n of details.querySelectorAll('.op-llm'))n.textContent=ownerModelName(s)+reference;
   details.querySelector('#op-llm-id').textContent=s.model||'未取得型号';
   details.querySelector('#op-llm-status').textContent=s.available&&s.mode!=='local'?'已配置，具体来源以每次回答为准。':'当前使用本机规则。';
 }).catch(()=>{if(details?.isConnected)details.querySelector('#op-llm-status').textContent='暂时无法确认模型配置。'});
}
const ownerAiPrompts=[
 ['ChefHat','怎么处理待接订单？','kitchen'],
 ['Soup','哪些菜适合一起推荐？','menu'],
 ['MessageSquareText','差评如何改进？','reviews'],
 ['ClipboardList','明日备料怎么安排？','ledger'],
 ['Wallet','今日实收和客单价是多少？','home'],
 ['Users','会员复购率是多少？','members']
];
const ownerAiDraftKey='txj.owner.ai.draft.v1';
let ownerAiDraft='', ownerAiSession=true;
try{ownerAiDraft=sessionStorage.getItem(ownerAiDraftKey)||''}catch{ownerAiSession=false}
const ownerAiState={busy:false,result:null};
function privateOwnerQuestion(value){
 return /(?:\d[\s\-]*){6,}|[\w.+-]+@[\w.-]+|(?:微信号|手机号|身份证号|家庭住址|收货地址|订单号|银行账号|联系电话|api[_ -]?key|bearer\s+|sk-[\w-]{6})/i.test(value.normalize('NFKC'));
}
function keepOwnerDraft(value){
 ownerAiDraft=value;
 try{
  if(value&&!privateOwnerQuestion(value))sessionStorage.setItem(ownerAiDraftKey,value);
  else sessionStorage.removeItem(ownerAiDraftKey);
 }catch{ownerAiSession=false}
 const note=$('#ownerAiDraftStatus');
 if(note)note.textContent=privateOwnerQuestion(value)?'敏感内容不保存，请先修改':ownerAiSession?'本标签页自动保留草稿':'浏览器已阻止草稿保存';
}
function ownerAiPage(){
 return `<div class="oai">
 <div class="between oai-intro"><div><h2>门店经营助手</h2><p class="muted">本机核对经营数据，建议由你决定是否采纳。</p></div>
 <span id="ownerAiStatus" role="status">正在检查模型配置…</span></div>
 <div class="oai-layout"><div>
 <form class="card oai-composer" id="ownerAiForm">
 <label for="ownerQuestion">想解决什么经营问题？</label>
 <textarea id="ownerQuestion" name="question" maxlength="120" rows="4" aria-describedby="ownerAiPrivacy" placeholder="例如，堂食和打包订单同时来了，怎么安排出餐？">${esc(ownerAiDraft)}</textarea>
 <div class="between oai-actions"><small class="muted" id="ownerAiDraftStatus"></small><div class="row">
 <button type="button" class="btn" id="ownerAiClear">清空</button>
 <button type="submit" class="btn primary" id="ownerAsk">提问 ${icon('ArrowRight')}</button></div></div>
 </form>
 <div class="card oai-result" id="ownerAiResult" role="status" aria-live="polite" data-source="idle" hidden></div>
 </div><aside class="oai-prompts card"><h3>一键提问</h3>
 ${ownerAiPrompts.map(([ic,q],i)=>`<button type="button" data-owner-quick="${i}">${icon(ic)}<span>${esc(q)}</span>${icon('ArrowRight')}</button>`).join('')}
 </aside></div>
 <div class="oai-privacy" id="ownerAiPrivacy">${icon('BadgeCheck')}<div><strong>提问前请去掉私人信息</strong>
 <p>模型仅接收公开菜单、非敏感问题和去标识的运营概况。账目、核算出的金额、订单原文和顾客资料留在本机。请勿在问题中填写实际流水、订单、姓名或联系方式。</p>
 <a href="#about">查看模型与使用说明</a></div></div>
 </div>`
}
function ownerFacts(r){
 return Array.isArray(r?.facts)?r.facts.filter(x=>typeof x==='string'&&x.trim()):[];
}
function presentOwnerAi(){
 const out=$('#ownerAiResult');
 if(!out||section!=='ai')return;
 const s=ownerAiState,r=s.result,busy=s.busy;
 const submit=$('#ownerAsk');
 submit.innerHTML=busy?'正在整理…':`提问 ${icon('ArrowRight')}`;
 const empty=!ownerAiDraft.trim();
 submit.disabled=busy||empty;
 $('#ownerAiClear').disabled=busy||(!ownerAiDraft&&!r);
 for(const b of document.querySelectorAll('[data-owner-quick]'))b.disabled=busy;
 out.hidden=!r;
 out.dataset.source=busy?'loading':r?.source||'idle';
 out.dataset.localOnly=String(r?.localOnly===true);
 out.setAttribute('aria-busy',String(busy));
 if(!r){out.innerHTML='';return}
 const question=`<div class="oai-q">${esc(r.question)}</div>`;
 if(busy){
   out.innerHTML=`${question}<div class="oai-wait">${icon('Hourglass')}正在整理门店信息，请稍候…</div>`;
   return;
 }
 if(r.source==='error'){
   out.innerHTML=`${question}<p role="alert">${esc(r.reason)}</p>`;
   return;
 }
 const facts=ownerFacts(r), localOnly=r.localOnly===true;
 const model=!localOnly&&r.source==='model';
 const message=facts.length?r.advice:r.answer;
 const advice=typeof message==='string'?message.trim():'';
 const timing=Number.isFinite(r.elapsed)&&r.elapsed>=0?' · '+(r.elapsed/1000).toFixed(1)+' 秒':'';
 const next=['ledger','reviews','members','kitchen','menu','home'].includes(r.view)?
   r.view:ownerAiPrompts.find(([,q])=>q===r.question)?.[2];
 const source=model?'模型建议 · '+ownerModelName(r):localOnly?
   (facts.length?'本机建议':'仅在本机处理'):'本机规则 · 离线建议';
 const basis=typeof r.basis==='string'&&r.basis.trim()?
   `<div class="oai-basis"><strong>核算依据</strong>${esc(r.basis)}</div>`:'';
 const reason=typeof r.reason==='string'&&r.reason.trim()&&r.reason.trim()!==advice?
   `<p class="oai-reason">${esc(r.reason)}</p>`:'';
 const summary=facts.length?`<section class="oai-facts" aria-label="本机核算">
 <div class="oai-facthead">${icon('BadgeCheck')}<strong>本机核算</strong><small>${localOnly?'未请求模型':'截至提问时'}</small></div>
 <ul>${facts.map(f=>`<li>${esc(f)}</li>`).join('')}</ul>${basis}</section>`:'';
 const answer=advice?`<section class="oai-advice">
 <div class="oai-source">${icon(model?'ChartNoAxesCombined':'Store')}<span>${esc(source)}${timing}</span></div>
 ${reason}<div class="oai-answer">${esc(advice)}</div>${facts.length?'':basis}
 </section>`:reason;
 out.innerHTML=`${question}${summary}${answer}
 <div class="between oai-next"><small>仅供核对，未执行任何操作。</small>${next?linkTo(next,'查看'+tabs[next][0]):''}</div>`

}
async function queryOwnerAi(text){
 if(ownerAiState.busy)return;
 const q=text.trim();
 if(!q){$('#ownerQuestion')?.focus();return}
 const pane=$('#ownerAiResult');
 // 常见敏感格式优先留在浏览器，后端另行校验。快捷提问不替换未完成的手写草稿。
 if(privateOwnerQuestion(q)){
   ownerAiState.result={question:'请修改提问',source:'error',reason:'可能包含个人资料或敏感内容，尚未发送。请删除具体信息后再试。'};
   presentOwnerAi();return;
 }
 ownerAiState.busy=true;ownerAiState.result={question:q};
 presentOwnerAi();
 if(pane){
   const top=pane.getBoundingClientRect().top;
   if(top<0||top>innerHeight-160)pane.scrollIntoView({block:'start'});
 }
 try{
  const r=await api('ai.owner',{q});
  if(!['model','local'].includes(r?.source)||(!ownerFacts(r).length&&
     (typeof r.answer!=='string'||!r.answer.trim())))throw Error('没有收到有效结果，请重试。');
  ownerAiState.result={...r,question:q};
 }catch(e){
  ownerAiState.result={question:q,source:'error',reason:e.message||'暂时无法获取建议，稍后再试。'};
 }finally{ownerAiState.busy=false;presentOwnerAi()}
}
function bindOwnerAi(){
 const form=$('#ownerAiForm'),input=$('#ownerQuestion'),status=$('#ownerAiStatus');
 const update=()=>{
  keepOwnerDraft(input.value);
  $('#ownerAsk').disabled=ownerAiState.busy||!ownerAiDraft.trim();
  $('#ownerAiClear').disabled=ownerAiState.busy||(!ownerAiDraft&&!ownerAiState.result);
 };
 input.oninput=update;
 form.onsubmit=e=>{e.preventDefault();queryOwnerAi(input.value)};
 input.onkeydown=e=>{if(!e.isComposing&&(e.ctrlKey||e.metaKey)&&e.key==='Enter'){e.preventDefault();queryOwnerAi(input.value)}};
 $('#ownerAiClear').onclick=()=>{if(ownerAiState.busy)return;input.value='';ownerAiState.result=null;update();presentOwnerAi();input.focus()};
 for(const b of document.querySelectorAll('[data-owner-quick]'))b.onclick=()=>queryOwnerAi(ownerAiPrompts[Number(b.dataset.ownerQuick)][1]);
 update();presentOwnerAi();
 api('ai.status').then(s=>{
   if(!status.isConnected)return;
   status.textContent=s.available&&s.mode!=='local'?'已配置 · '+ownerModelName(s):'本机规则 · 未启用模型';
 }).catch(()=>{status.textContent='暂时无法确认配置'});
}
async function ownerAction(x,id){
 const key=+id;
 switch(x){
 case 'qr':return qrDialog();
 case 'network':return qrDialog(id==='on');
 case 'photo':return TXJPhotos.display(snapshot.items.find(t=>t.id===key));
 case 'edit':return menuEdit(key);
 case 'filter':filters=id;kitchenView='';return paint();
 case 'step':filters='进行中';kitchenView=kitchenView===id?'':id;return paint();
 case 'ocategory':ownerCategory=id;return paint();
 case 'ms':demoMembers=id==='1';return paint();
 case 'toggle':{const i=snapshot.items.find(t=>t.id===key);await api('menu.save',{...i,available:!i.available});break}
 case 'save':{const price=$('#dishprice');if(!price.value||!price.checkValidity())throw Error('请填写有效价格，最多两位小数');
 await api('menu.save',{id:key,name:$('#dishname').value,price:Math.round(+price.value*100),category:$('#category').value,description:$('#desc').value,available:$('#available').checked,...TXJPhotos.payload()});ownerCategory='全部';break}
 case 'notice':{const body=$('#notice').value;modal('确认到店提醒',`<p id="sendbody">${esc(body)}</p>${sub('仅发给确认时仍订阅的会员，目前 '+key+' 人。')}${btn('确认发送站内提醒','send','','primary wide')}`);return}
 case 'send':{const res=await api('notify',{approve:true,body:$('#sendbody').textContent});toast('已写入 '+res.count+' 个会员的站内消息');break}
 case 'cancel':case 'done':{const o=snapshot.orders.find(t=>t.id===key);modal(x==='done'?'确认线下收款':'取消该订单',`<p>取餐号 #${key} · ${money(o.total)}</p>${lines(o)}${sub(x==='done'?'确认已收到实付款后，计入营收与会员积分。':'取消后返还本单已锁定的积分或生日券。')}${btn(x==='done'?'已收到 '+money(o.total):'确定取消此单','confirm-'+x,id,'primary wide')}`);return}
 case 'cooking':case 'ready':case 'confirm-done':case 'confirm-cancel':
 await api('advance',{id:key,status:x.replace('confirm-','')});break;
 default:return
 }
 popup.close();await refresh(true)
}
async function paint(){
 let el=$('#main');
 if(!el||!snapshot)return;
 if(['ledger','reviews','studio','tables','trial'].includes(section)){
 const next=document.createElement('main');next.id='main';el.replaceWith(next);
 await ({ledger:renderLedger,reviews:renderReviews,studio:renderStudio,tables:renderTables,trial:renderTrial})[section](next);return
 }
 el.innerHTML=({home,ai:ownerAiPage,kitchen,menu:ownerMenu,members:memberships,about})[section]();
 if(section==='ai')bindOwnerAi();
 if(section==='about')bindModelNotes()
}
async function refresh(force){
 if(refreshing&&!force)return;
 refreshing=true;
 try{
 const data=await api('summary'),changed=JSON.stringify(data)!==JSON.stringify(snapshot);
 const membersChanged=JSON.stringify(data.members)!==JSON.stringify(snapshot?.members);
 snapshot=data;
 $('#kcnt').textContent=pending().length||'';$('#rcnt').textContent=data.bad||'';
 $('#stamp').textContent='本机演示 · '+new Date().toLocaleTimeString('zh-CN',{hour12:false});
 $('#stamp').classList.remove('offline');
 for(const t of document.querySelectorAll('[data-start]')){
   const order=data.orders.find(o=>o.id===+t.dataset.start);
   if(order)t.textContent=elapsed(order);
 }
 if(force||(changed&&['home','kitchen','menu'].includes(section)))await paint()
 else if(section==='members'&&membersChanged&&!demoMembers){
  const field=$('#notice'), focused=field&&document.activeElement===field;
  const draft=field?.value,start=field?.selectionStart,end=field?.selectionEnd;
  await paint();
  const next=$('#notice');
  if(next&&draft!=null){
   next.value=draft;
   if(focused){next.focus({preventScroll:true});next.setSelectionRange(start,end)}
  }
 }
 }finally{refreshing=false}
}
async function navigate(){
 section=Object.hasOwn(tabs,location.hash.slice(1))?location.hash.slice(1):'home';
 popup.close();const [name,,num]=tabs[section];
 document.title=name+' · 陶仙居';
 $('#heading').textContent=name;
 $('.shell').dataset.view=section;
 if(section!=='kitchen'){filters='进行中';kitchenView=''}
 if(section!=='menu')ownerCategory='全部';
 for(const a of document.querySelectorAll('.side nav a')){
  const current=a.hash==='#'+section;
  a.classList.toggle('active',current);
  if(current){a.setAttribute('aria-current','page');a.scrollIntoView({block:'nearest',inline:'nearest'})}
  else a.removeAttribute('aria-current');
 }
 $('#main').innerHTML='';window.scrollTo(0,0);await refresh(true)
}
async function ownerInit(){
 document.body.classList.add('op-owner');
 app.addEventListener('click',e=>{
  const jump=e.target.closest('[data-view][href="#kitchen"]');
  if(jump){filters='进行中';kitchenView=jump.dataset.view}
  if(e.target.closest('nav a[href="#kitchen"]')&&section==='kitchen'){filters='进行中';kitchenView='';paint()}
 });
 app.innerHTML=`<div class="shell"><aside class="side">${badge}<nav>${Object.entries(tabs).map(([k,t])=>`<a href="#${k}">${icon(t[1])}${t[0]}${k==='kitchen'?'<span id="kcnt" class="tabnum"></span>':k==='reviews'?'<span id="rcnt" class="tabnum"></span>':''}</a>`).join('')}</nav><a href="./" target="_blank">${icon('Store')}顾客点单页 ↗</a></aside><div class="area"><header class="between"><b id="heading"></b><div class="row"><ui-appearance></ui-appearance><span class="muted" id="stamp"></span>${btn(icon('QrCode')+' 点单码','qr')}</div></header><main id="main"></main></div></div>`;
 window.onhashchange=()=>navigate().catch(error);await navigate();
 setInterval(()=>refresh(false).catch(()=>{$('#stamp').textContent='连接中断，等待重连';$('#stamp').classList.add('offline')}),2000)
}
