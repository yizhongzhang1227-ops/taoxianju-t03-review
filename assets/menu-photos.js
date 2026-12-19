/* The menu name determines the preset. A renamed dish must not inherit the earlier picture. */
window.TXJPhotos=(()=>{
 const presets=new Map([
   ['鱼籽炸酱面','detail'],['蟹黄鱼籽炸酱面','crab'],['热干面','regan'],['香辣鸡肉炸酱面','spicy'],
   ['财鱼烧麦','shaomei'],['香菇烧麦','mushroom'],['鱼糊粉','fishsoup'],['酸梅汤','plum']
 ]);
 function resolve(i){
   if(i.photo && /^[0-9a-f]{24}$/.test(i.photo))return '/dish-photo/'+i.photo+'.jpg';
   const name=presets.get(i.name);return name?'./assets/menu/'+name+'.jpg':''
 }
 function label(i){return i.photo&&!i.ai?'店主配图':'AI 生成'}
 function shot(i,kind='card'){
   const src=resolve(i).replace('./assets/menu/','./assets/thumbs/');
   if(!src)return kind==='admin'?'<div class="mini missing">待配图</div>':'';
   const cls=kind==='card'?'foodshot':'mini';
   const detail=kind==='card'?'放大查看':'查看';
   return `<button type="button" class="${cls}" data-x="photo" data-id="${i.id}" aria-label="${detail}${esc(i.name)}图片"><img src="${src}" alt="${esc(i.name)} · ${label(i)}" decoding="async"><small class="tag">${label(i)}</small></button>`
 }
 function display(i,back=false){
   if(!i||!resolve(i))return;
   modal(esc(i.name),`<div class="photoBig"><img src="${resolve(i)}" alt="${esc(i.name)}"><small class="tag">${label(i)} · 仅供参考</small></div><p>${esc(i.description)}</p>
   <div class="between"><strong>${money(i.price)}</strong>${!i.available?chip('已售罄','hot'):back?btn('加入一份','addPicture',i.id,'primary'):btn('返回','close')}</div>`);
 }
 function fields(i){
   const src=resolve(i);
   return `<section class="photoEditor"><div class="between"><b>菜品图片</b><small class="muted" id="photostatus">${src?label(i):'新菜请配图'}</small></div>
   <div class="row"><img id="samplephoto" alt="图片预览" ${src?'src="'+src+'"':'hidden'}><div class="uploadBox"><label class="btn" for="uploadphoto">选择图片</label>
   <input id="uploadphoto" type="file" accept="image/png,image/jpeg,image/webp" hidden><button type="button" class="btn" id="resetphoto">按菜名匹配</button></div></div>
   <label class="uploadFlag" hidden><input type="checkbox" id="isai" checked> 图片由 AI 生成</label>
   <small class="muted">仅使用有权展示的图片。保存后顾客可见。</small></section>`
 }
 function editor(i){
   const file=$('#uploadphoto'),img=$('#samplephoto'),flag=$('.uploadFlag'),submit=$('[data-x=save]'),name=$('#dishname');
   let generation=0;
   function show(src,note){img.hidden=!src;if(src)img.src=src;else img.removeAttribute('src');$('#photostatus').textContent=note}
   function preset(reset=false){
     generation++;submit.disabled=false;file.value='';flag.hidden=true;
     const current=!reset&&i.name===name.value.trim()&&i.photo?i:{name:name.value.trim()};
     const src=resolve(current);file.dataset.mode=current.photo?'keep':'preset';
     show(src,src?label(current):'保存新菜前请选图')
   }
   file.dataset.mode=i.photo?'keep':'preset';
   $('#resetphoto').onclick=()=>preset(true);
   name.oninput=()=>{if(!['upload','processing'].includes(file.dataset.mode))preset(file.dataset.mode==='preset')};
   file.onchange=async()=>{
     const f=file.files[0];if(!f)return;
     const n=++generation;file.dataset.mode='processing';submit.disabled=true;
     try{
       if(f.size>12*1024*1024||!['image/jpeg','image/webp','image/png'].includes(f.type))throw Error('请选 12 MB 内的 JPG、PNG 或 WebP。');
       const tmp=new Image(),link=URL.createObjectURL(f);
       try{tmp.src=link;await tmp.decode()}finally{URL.revokeObjectURL(link)}
       if(generation!==n)return;
       if(!tmp.naturalWidth||tmp.naturalWidth*tmp.naturalHeight>32000000)throw Error('请使用 3200 万像素以内的图片。');
       const ratio=Math.min(1,1080/Math.max(tmp.naturalWidth,tmp.naturalHeight));
       const canvas=document.createElement('canvas');
       canvas.width=Math.max(1,Math.round(tmp.naturalWidth*ratio));canvas.height=Math.max(1,Math.round(tmp.naturalHeight*ratio));
       const ctx=canvas.getContext('2d');ctx.fillStyle='#f6f0e1';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(tmp,0,0,canvas.width,canvas.height);
       let src=canvas.toDataURL('image/jpeg',.86);
       if(src.length>880000)src=canvas.toDataURL('image/jpeg',.64);
       if(src.length>880000)throw Error('图片压缩后仍过大，请选更小的文件。');
       file.dataset.mode='upload';show(src,'待保存');flag.hidden=false;$('#isai').checked=true;
     }catch(e){if(n===generation){preset();error(e)}}finally{if(n===generation)submit.disabled=false}
   }
 }
 function payload(){
   const mode=$('#uploadphoto').dataset.mode;
   if(mode==='processing')throw Error('正在准备图片，请稍候');
   if(mode==='upload')return {image:$('#samplephoto').src,ai:$('#isai').checked};
   if(mode==='keep')return {};
   if(!presets.has($('#dishname').value.trim()))throw Error('请先为这道菜选择一张图片');
   return {image:'preset'}
 }
 return {resolve,label,shot,display,fields,editor,payload};
})();
