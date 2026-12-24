/* Navigation, catalogue and media are local to this document. No remote image requests. */
(()=>{
'use strict'
const $=id=>document.getElementById(id),esc=s=>String(s??'').replace(/[&<>"']/g,s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]))
const pad=(n,l=2)=>String(n).padStart(l,'0'),num=n=>n.toLocaleString('en-US')
const tc=m=>(m>=3600000?pad(Math.floor(m/3600000))+':':'')+pad(Math.floor(m/60000)%60)+':'+pad(Math.floor(m/1000)%60)+'.'+pad(Math.floor(m%1000),3)
const ms=f=>{const t=f*1001,q=Math.floor(t/24);return t%24===12?q+q%2:Math.round(t/24)}
const stamp=f=>tc(ms(f)).replace(':','-')
const unique=a=>[...new Set(a)], data=readings, S=data.series, local=edition.local
// Keep the original six-series sheet offsets stable. Only the offline edition has every new candidate.
const baseNotes=S.notes.length, extra=supplement
Object.assign(S.names,extra.names)
Object.assign(S.entries,extra.entries)
Object.assign(candidates,extra.candidates)
S.notes.push(...extra.notes)
data.groups.push(...extra.groups)
const by=new Map(), uppercase=new Map(), backrefs=new Map(), feature=new Map(data.featured.map((id,i)=>[id,i]))
const types={x:'跨库对读',t:'六部路线',f:'专题对读',l:'逐集选读',m:'剪辑手法',s:'构图手法',r:'实景笔记',a:'分镜段落',z:'制作对照',b:'截图批注',n:'作品选读',c:'待看候选',e:'分集静帧',d:'剪辑区间',q:'快剪镜段',p:'片尾选区',h:'应用图例',v:'应用图例'}
const add=r=>{by.set(r.id,r);uppercase.set(r.id.toUpperCase(),r.id);return r}
const get=id=>by.get(id),related=(a,b)=>{let list=backrefs.get(a);if(!list)backrefs.set(a,list=[]);if(!list.includes(b))list.push(b)}
const lookup=q=>{
 let k=q.replace(/\s/g,'').toUpperCase().replace(/^K(?=\d{4}$)/,'B').replace(/^(\d{4})$/,'B$1')
 return uppercase.get(k)||uppercase.get(k.replace(/^(.*?):F?0*(\d+)$/,'$1:$2'))
}
const rows={}
for(const t of ['b','q','p']){
 rows[t]=catalogue[t].map((r,i)=>add({...r,i}))
}
const E=rows.e=frames.map(([ep,f,tag],i)=>{
 const code='E'+pad(ep),id=code+'F'+f,a=tag.split('/'),clips=[]
 return add({t:'e',id,i,ep,code,f,n:a[0],a,clips,ms:ms(f),...data.ep[id]})
})
rows.d=ranges.map(([ep,f,end,tag,lo,hi],i)=>{
 const code='E'+pad(ep),a=tag.split('/'),id='cut'+i
 for(let j=lo;j<hi;j++)E[j].clips.push(i)
 return add({t:'d',id,ep,code,f,end,lo,hi,i,a,n:a[0],ms:ms(f)})
})
const noted=new Map(S.notes.map((v,i)=>[v[0]+':'+v[1],[i,v]]))
rows.c=[];rows.n=[]
for(const [code,fs]of Object.entries(candidates)){
 const [name,kind]=S.entries[code],marks=extra.chapters[code]?.slice().reverse()
 fs.forEach(([f,time,bits],j)=>{
  const part=marks?.find(([start])=>start<=time)?.[1],episode=part?name+' · '+part:name
  const id=code+':'+f,a=S.labels.filter((_,k)=>bits&(1<<k)),r={id,t:'c',fresh:Object.hasOwn(extra.entries,code),ci:rows.c.length,j,code,f,ms:time,episode,kind,bits,a,n:a[0]||'候选画面'}
  if(noted.has(id)){
   const [i,[,,time,key,n,o,u,start,end,from,to]]=noted.get(id)
   Object.assign(r,{t:'n',i,n,o,u,key,method:S.methods[key],start,end,from,to})
   rows.n.push(r)
  }
  rows.c.push(add(r))
 })
}
for(const [a,b]of data.matched){get(a).twin=b;get(b).twin=a}
rows.work=(edition.works||[]).map(add)
const essays=new Map(data.groups.map(g=>[g.id,g]))
for(const g of (edition.groups||[]))essays.set(g.id,g.t==='f'?{...g,t:'z'}:g)
for(const g of essays.values()){
 add(g)
 for(const id of g.ids)related(id,g.id)
}
const groups=ts=>[...essays.values()].filter(g=>ts.includes(g.t))
const byStyle=Object.fromEntries(groups('s').map(g=>[g.n,g.id]))
const all=rows.b,cards=all.filter(r=>r.g==='文字卡'),space=all.filter(r=>r.s.length)
const fresh=rows.n.filter(r=>r.fresh)
for(const r of fresh)r.facets=['构置排'.includes(r.key)?'text':'shape',...(extra.windows[r.id]?['motion']:[])]
const books={
 home:['卷首',groups('x'),'跨库对读','每组挑一个具体问题。点开看图和制作练习，也可以选取不同分册的画面并排比较。'],
 new:['新片选读',fresh,'新片选读','从《终物语》到外传季与怪物季。按作品或手法筛选，点开画面看原片位置与制作步骤。六部合辑按连播时间计帧。搜「历树」等章节名可直达《历物语》的对应段落。'],
 focus:['专题',groups('xtflmsr'),'专题与技法','按主题阅读。组内次序是画面对照，实际剪接以帧号和区间为准。'],
 card:['文字卡',cards,'文字卡','从一个音节到整页文字。先选主类，再看细节、颜色与留白。'],
 space:['特殊构图',space,'特殊构图','图示、场景和空场与兼有构图价值的文字卡交叉收录。同一张图可以属于多种手法。'],
 all:['截图集',all,'截图与逐图批注','保留原图编号与近似版本。B、Z、C 分别标记《化物语》《伤物语》和两张封面。'],
 note:['全部选读',rows.n,'作品里的字与形','按 11 种手法读图。时间码取自对应版本，从 0 帧开始，止帧不含。'],
 scan:['候选',rows.c,'逐帧筛选的候选画面',local?'按视觉特征筛查，选读与候选共用编号。':'原六套保留全部候选索引，新增片源只展示已选读的画面。'],
 tv:['分集',E,'《化物语》逐集研习','15 集按零基帧号排列。进入静帧可查看覆盖它的所有剪辑区间。自动标签仅供检索。'],
 cuts:['剪辑段',rows.d,'剪辑区间','点开区间看所含的全部入选静帧。可按所在集数与剪辑手法缩小范围。'],
 quick:['快剪',rows.q,'开场与回忆快剪','16 段参考中的镜号。EP 的帧号相对于切片，EP15 与 EP15m 是不同片段。'],
 ed:['片尾',rows.p,'片尾人物与图形','7 首片尾曲。同一帧的不同选区分开记录，红框标出观察位置。'],
 ...(local?{app:['应用',groups('za').concat(rows.work),'本地创作应用','对照制作稿与分镜，示例单独编目。这里的作品不计入动画原帧。']}:{}),
 search:['全库',[],'全库检索','空格分隔多个条件。输入准确图号可直达对应画面。']
}
books.search[1]=[...essays.values(),...rows.n,...all,...rows.p,...rows.q,...rows.work,...E,...rows.d,...rows.c.filter(r=>r.t==='c')]
const sections={home:'home',local:'focus/l','space/s':'focus/s','space/images':'space','local/e':'tv','local/q':'quick','local/p':'ed','local/l':'focus/l','local/m':'focus/m','app/r':'focus/r','app/a':'app/a','app/f':'app/z','app/h':'app/h'}
const names={h:'本机',b:'截图',q:'片内',p:'片尾'}
const more=r=>r.t==='b'?data.styles[r.c].n:r.t==='d'?r.code+' F'+r.f+'–'+(r.end-1):r.t==='e'?r.code+' · '+tc(r.ms):r.t==='n'||r.t==='c'?r.episode+' · '+tc(r.ms):r.t==='p'?r.a[1]:r.t==='q'?(r.layout||'动作与场景')+' · '+(r.end-r.f)+' 帧':r.ids?types[r.t]+' · '+r.ids.length+' 幅':r.prov
const title=r=>r.t==='b'?r.o:r.n
const blurb=r=>r.t==='b'?data.styles[r.c].n:r.t==='n'?r.method:types[r.t]
const files=new Map(),urls=new Map(),keys=new Map()
const clean=s=>s.normalize('NFC')
const bundled=new Set(['0001','0002','0003','0004','0031','0052','0087','0140','0221','0266','0399','0423','0571','0751'])
const upstream='https://raw.githubusercontent.com/scillidan/asset_screenshot-bakemonogatari/'+data.rev+'/'
let online=!local&&location.hostname==='hanajd.github.io'

function bindKeys(){
 if(keys.size)return
 for(const r of E)keys.set(r.code+'_'+stamp(r.f)+'_'+pad(r.f,5)+'_',r.id)
 for(const r of rows.d)keys.set(r.code+'_'+stamp(r.f)+'_'+stamp(r.end)+'_',r.id)
 for(const r of all)keys.set(r.src.split('/').pop(),r.id)
 for(const r of rows.n)for(const ext of ['jpg','mp4'])keys.set(r.code+'/F'+pad(r.f,5)+'.'+ext,r.id+(ext==='mp4'?'/clip':''))
 for(const r of rows.q)keys.set(r.a[0]+'.mp4',r.a[0])
 for(const r of rows.p.concat(rows.q))keys.set(r.id+'.jpg',r.id)
 for(const [k,size] of Object.entries({b:20,q:8,p:6,n:8,c:113}))for(let i=0;i<size;i++){
  const name=k+pad(i,3)+'.webp';keys.set(name,name)
 }
}
function linked(k){
 if(!files.has(k))return ''
 if(!urls.has(k))urls.set(k,URL.createObjectURL(files.get(k)))
 return urls.get(k)
}
function photo(r,full){
 if(!full&&local&&!['h','v'].includes(r.t))return ''
 if(linked(r.id)&&(full||r.t==='b'||r.t==='n'||r.t==='p'||r.t==='q'||r.t==='e'))return linked(r.id)
 if(!local){
  if(r.t==='b'){
   if(r.id[0]==='B'&&bundled.has(r.id.slice(1)))return '../assets/stills/'+r.id.slice(1)+'.png'
   if(online&&!files.has('b'+pad(Math.floor(r.i/64),3)+'.webp'))return upstream+r.src
  }
  return ''
 }
 if(r.t==='b')return '../素材库.nosync/截图原图/'+r.src
 if(r.t==='n')return '../素材库.nosync/实例/'+r.code+'/F'+pad(r.f,5)+'.jpg'
 return edition.pic[r.id]||''
}
function sheet(r,full){
 if(r.fresh){
  if(r.t==='n')return ['supplement/'+pad(Math.floor((r.i-baseNotes)/36))+'.webp',6,r.i-baseNotes]
  return ['../素材库.nosync/图版/'+r.code+'/'+pad(Math.floor(r.j/64),3)+'.jpg',8,r.j]
 }
 if(r.t==='e')return ['atlas/'+pad(Math.floor(r.i/100),3)+'.webp',10,r.i]
 if(r.t==='c'&&local&&full)return ['../素材库.nosync/图版/'+r.code+'/'+pad(Math.floor(r.j/64),3)+'.jpg',8,r.j]
 const side=r.t==='c'?20:8,i=r.t==='c'?r.ci:r.i,file=r.t+pad(Math.floor(i/(side*side)),3)+'.webp'
 if(linked(file)||local)return [linked(file)||'plates/'+file,side,i]
 if(feature.has(r.id))return ['featured.webp',8,feature.get(r.id)]
 if(['n','q','p'].includes(r.t))return ['select-'+r.t+'.webp',24,r.i]
 return null
}
function image(r,full=false){
 if(r.t==='d')r=E[r.lo]
 const alt=esc(r.id+' '+r.n),src=photo(r,full),s=src?null:sheet(r,full)
 let inner=''
 if(src)inner=`<img data-id="${r.id}" decoding="async" referrerpolicy="no-referrer" loading="lazy"  alt="${alt}" src="${esc(src)}">`
 else if(s){
  const [url,n,i]=s
  inner=`<span role="img" aria-label="${alt}" class="sprite" data-src="${esc(url)}" style="background-size:${n*100}% ${n*100}%;background-position:${i%n*100/(n-1)}% ${Math.floor(i/n)%n*100/(n-1)}%"></span>`
 }else{
  return `<span class="plate empty" style="--swatch:${r.hx||'#526c74'}"><b>${esc(r.id)}</b><span>${esc(r.t==='b'?data.styles[r.c].n:r.n)}</span><small>${r.t==='b'?'可查看来源原图':'连接素材看图'}</small></span>`
 }
 const box=r.box?`<i class="box" style="left:${r.box[0]/19.2}%;top:${r.box[1]/10.8}%;width:${(r.box[2]-r.box[0])/19.2}%;height:${(r.box[3]-r.box[1])/10.8}%"></i>`:''
 return `<span class="plate">${inner}${box}</span>`
}
document.addEventListener('error',event=>{
 const img=event.target
 if(img.tagName!=='IMG'||!img.dataset.id)return
 const r=get(img.dataset.id),p=img.parentElement
 if(!r||!p)return
 if(r.t==='b'&&local&&!img.dataset.retry){img.dataset.retry='1';img.src=edition.pic[r.id];return}
 p.classList.add('empty')
 p.innerHTML='<b>'+esc(r.id)+'</b><span>'+esc(blurb(r))+'</span><small>图片不可用，请接入本地图版</small>'
},true)
const io=new IntersectionObserver(items=>{for(const x of items)if(x.isIntersecting){
 const p=x.target;p.style.backgroundImage='url("'+encodeURI(p.dataset.src).replace(/"/g,'%22')+'")';io.unobserve(p)
}},{rootMargin:'450px'})
function loadPics(container=document){
 for(const x of container.querySelectorAll('.sprite'))io.observe(x)
}
const findText=r=>r.text??(r.text=[r.id,r.t==='d'?r.code+'F'+r.f:'',types[r.t],r.n,r.t==='b'?data.styles[r.c].n:'',r.g,r.col,r.a,r.s,r.u,r.o,r.w,r.old,r.past,r.method,r.episode,r.layout,r.times,r.code,r.f!=null?'F'+r.f:'',r.ms!=null?tc(r.ms):'',r.prov,r.ids,r.twin,r.kind].join(' ').toLowerCase())
let book='home',filters={},page=1,query='',current=[],pins=[],active='',timer,toastTimer,stack=[],sequence=[],lastScroll=0
const perPage=24
const action=(id,label,cl='chip')=>`<button class="${cl}" data-open="${esc(id)}">${esc(label)}</button>`
const ext=(url,label)=>`<a target="_blank" rel="noopener noreferrer" href="${esc(url)}">${esc(label)} ↗</a>`
const pin=id=>`<button class="pin" data-pin="${id}" aria-pressed="${pins.includes(id)}" aria-label="${pins.includes(id)?'移出':'加入'}对照 ${id}">${pins.includes(id)?'✓':'＋'}</button>`
function tile(r){
 if(r.ids){
  const preview=r.ids.map(get).find(x=>x.t==='n'&&(x.fresh||feature.has(x.id)))||r.ids.map(get).find(x=>['e','n','p','q'].includes(x.t))||get(r.ids[0])
  return `<div class="tile group"><button data-open="${r.id}">${image(preview)}<span class="small">${esc(more(r))}<em>${r.id.toUpperCase()}</em></span><strong>${esc(r.n)}</strong><span class="snippet">${esc(r.o)}</span></button></div>`
 }
 return `<div class="tile"><button data-open="${r.id}">${image(r)}<span class="small">${esc(r.id)}<em>${esc(more(r))}</em></span><strong>${esc(title(r))}</strong></button>${pin(r.id)}</div>`
}
function link(hash,label,cls=''){return `<a class="${cls}" href="#${esc(hash)}">${esc(label)}</a>`}
function cover(){
 const first=get('B02:25319')
 return `<div class="lead"><div class="lede"><span class="eyebrow">卷首对读　／　第一组</span><h2>蟹的腿，<br>在哪里打弯<span>？</span></h2><p>挡住蟹身，只看红字沿着哪几处折点落到地上。再换一张图，看看少了哪些笔画，轮廓依然成立。</p><div class="row">${action('x01','打开四图对读　→','primary')}${local?edition.labs[0]:action('t01','沿着 14 幅图追踪','text')}</div></div><button class="heroPic" data-open="B02:25319">${image(first,local)}<span>化物语　第二话 <em>17:36.013　／　F25319</em></span></button></div>
 <div class="census">${[['all','1,218','逐图批注'],['note',num(rows.n.length),'作品选读'],['tv','20,643','分集静帧'],['cuts','1,259','剪辑区间'],['quick','477','快剪镜段'],['ed','335','片尾选区']].map(([k,v,n])=>`<a href="#${k}"><b>${v}</b>${n}</a>`).join('')}</div>
 <a class="recent" href="#new"><span class="recentPics">${extra.picks.slice(0,3).map(id=>image(get(id))).join('')}</span>
 <span><b>新片选读 · ${fresh.length} 例</b><span>看「ふ」如何盘成蛇，小「木」如何拼回大「木」</span></span><span>看全部增补　→</span></a>`
}
function shelf(){
 return `<div class="shelf">${extra.picks.map(id=>{
  const r=get(id)
  return `<button data-open="${id}">${image(r)}<span class="small">${esc(r.episode)}</span><strong>${esc(r.n)}</strong></button>`
 }).join('')}</div><div class="row freshLinks">${extra.groups.map(g=>action(g.id,g.n+' ↗')).join('')}</div>`
}
function option(key,name,list){
 const values=Array.isArray(list)?Object.fromEntries(unique(list.filter(Boolean)).map(k=>[k,k])):list
 return `<select data-filter="${key}" aria-label="${name}"><option value="">${name}</option>${Object.entries(values).map(([k,n])=>`<option value="${esc(k)}" ${filters[key]===k?'selected':''}>${esc(n)}</option>`).join('')}</select>`
}
function choices(items){
 let a=''
 if(['focus','search','app'].includes(book)){
  a+=option('t','所有类型',Object.fromEntries(unique(items.map(r=>r.t==='v'?'h':r.t)).map(k=>[k,types[k]])))
  if(book==='app')a+=option('a','应用曲目',unique(groups('a').map(g=>g.a[0])).sort())
 }
 if(['all','card','space'].includes(book)){
  if(book==='all')a+=option('g','所有大类',items.map(r=>r.g))
  a+=option('prov','作品',items.map(r=>r.prov))
  a+=option('c','版面主类',Object.fromEntries(Object.entries(data.styles).filter(([k])=>items.some(r=>r.c===k)).map(([k,v])=>[k,k+'　'+v.n])))
  a+=option('s','构图手法',items.flatMap(r=>r.s))
  a+=option('a','细节',items.flatMap(r=>r.a))+option('col','主色',items.map(r=>r.col))+option('old','旧版选样',{'*':'全部 176 张选样',...Object.fromEntries(Object.keys(data.old).map(k=>[k,k]))})
  a+=option('rel','比对状态',['已比对画面','近似画面待核'])
 }
 if(['note','new','scan'].includes(book)){
  if(book==='new')a+=option('facets','选读类型',{text:'文字与字形',shape:'构图与剪接',motion:'四格拆镜'})
  const present=new Set(items.map(r=>r.code))
  const names=Object.fromEntries([...present].map(k=>[k[0],S.names[k[0]]]))
  a+=option('series','作品',names)+option('kind','来源类型',unique(items.map(r=>r.kind)))
  const codes=[...present].filter(k=>(!filters.series||k[0]===filters.series)&&(!filters.kind||S.entries[k][1]===filters.kind))
  a+=option('code','具体片源',Object.fromEntries(codes.map(k=>[k,k+'　'+S.entries[k][0]])))
  if(book!=='scan')a+=option('key','观察手法',S.methods)
  if(book==='scan')a+=option('a','候选特征',S.labels)+option('t','核读进度',{n:'有逐图选读',c:'未写选读'})
 }
 if(book==='tv'||book==='cuts')a+=option('code','所有集数',items.map(x=>x.code))+option('a','全部手法',unique(items.flatMap(x=>x.a)).sort())
 if(book==='tv'||book==='note')a+=option('twin','跨版本核对',{yes:'有同帧对照'})
 if(book==='quick')a+=option('a','片段编号',items.map(x=>x.a[0]))+option('kind','全部种类',{scene:'场景',card:'字卡',credit:'署名',graphic:'图形',single:'单字',blank:'空场',title:'标题'})+option('layout','版面',items.map(x=>x.layout))
 if(book==='ed')a+=option('a','片尾曲',items.map(x=>x.a[1]))
 if(!local&&['card','all','space'].includes(book))a+='<button id="origin">'+(online?'停用来源原图':'从上游显示原图')+'</button>'
 if(a)a+='<button id="reset">清除筛选</button>'
 return a
}
function passes(r){
 for(const [k,v]of Object.entries(filters)){
  if(!v)continue
  if(k==='t'&&v==='h'&&r.t==='v')continue
  if(k==='series'){if(r.code[0]!==v)return false}
  else if(k==='twin'){if(!r.twin)return false}
  else if(k==='rel'){if(!r.rel?.some(z=>z[1]===v))return false}
  else if(k==='old'&&v==='*'){if(!r.old)return false}
  else if(Array.isArray(r[k])?!r[k].includes(v):r[k]!==v)return false
 }
 return true
}
function render(scroll=false){
 io.disconnect()
 const [,items,name,summary]=books[book]
 const terms=query.trim().toLowerCase().split(/\s+/).filter(Boolean),direct=lookup(query)
 current=items.filter(r=>passes(r)&&(direct?r.id===direct:!terms.length||terms.every(w=>findText(r).includes(w))))
 const max=Math.max(1,Math.ceil(current.length/perPage));page=Math.max(1,Math.min(max,page))
 $('nav').innerHTML=Object.entries(books).filter(([k])=>k!=='search').map(([k,v])=>`<a href="#${k}" ${book===k?'aria-current="page"':''}>${v[0]}</a>`).join('')
 $('hero').innerHTML=book==='home'?cover():book==='new'&&!Object.values(filters).some(Boolean)&&page===1?shelf():''
 $('title').textContent=name
 $('count').textContent=num(current.length)+(book==='home'?' 组':' 条')
 $('mode').innerHTML=book==='home'?link('focus','全部专题　→'):book==='tv'?link('cuts','按剪辑段看 →'):book==='cuts'?link('tv','按静帧看 →'):book==='card'?link('new/text','新片里的字与形 →'):book==='space'?link('focus/s','构图手法对读')+'　'+link('new/shape','新片构图 →'):book==='new'?link('new/motion','四格拆镜')+'　'+link('note','全部作品选读 →'):book==='scan'?link('note','只看选读 →'):book==='note'?link('scan','展开全部候选 →'):''
 $('filters').innerHTML=choices(items)
 const tips=[filters.c&&data.styles[filters.c]?.u,filters.key&&S.briefs[filters.key],filters.old&&data.old[filters.old]?.focus].filter(Boolean)
 $('intro').textContent=tips.join('　')||summary
 $('grid').className='grid'+(book==='home'||book==='focus'?' essays':'')
 $('grid').innerHTML=current.slice((page-1)*perPage,page*perPage).map(tile).join('')||'<p class="nothing">没有符合条件的画面。试试减少一个条件，或使用「蟹」「文字构形」「E01F383」检索。</p>'
 $('pages').innerHTML=max>1?`<button data-page="${page-1}" ${page===1?'disabled':''}>← 上页</button><label><input type="number" id="number" min="1" max="${max}" value="${page}" aria-label="跳转到页"> / ${max}</label><button data-page="${page+1}" ${page===max?'disabled':''}>下页 →</button>`:''
 $('extras').innerHTML=book==='home'?`<h2>从声音找剪法</h2>${data.sounds.map(([k,n,ids])=>`<details><summary>${esc(k)}</summary><p>${esc(n)}</p><div class="row">${ids.map(i=>action(data.method[i],get(data.method[i]).n)).join('')}</div></details>`).join('')}`:''
 if(book==='app')$('extras').innerHTML=localLinks()
 loadPics()
 if(scroll)window.scrollTo(0,0)
}

const paragraph=(label,text)=>text?`<section class="copy"><b>${esc(label)}</b><p>${esc(text)}</p></section>`:''
function localLinks(){return edition.links||''}
const mediaControls=()=>`<h3>接入本机画面</h3><p>选取解压后的素材目录。支持原图、图版、选读实例、分集静帧、剪辑与快剪。可多次选择不同目录，文件只在当前标签页使用，刷新后断开。</p>
 <div class="row"><button class="primary" data-pick>选择文件夹</button>${files.size?'<button data-clear>断开</button>':''}<span>已匹配 ${num(files.size)} 个文件</span></div>`
function about(media=false){
 return `<div class="essay"><small>物语　／　图鉴</small><h2 id="readTitle">${media?'连接素材':'怎样读这本图鉴'}</h2>${media?mediaControls():''}
 <p>${local?'本机已连接原图与原片切段。':'网页收录精选图版与分集预览。在线版按需读取 scillidan 固定版本的来源原图，可在截图集停用。文件版默认离线，允许手动开启。也可直接接入本机图版。'}点击图目读批注，用 ＋ 选两至四幅并排比较。方向键切换前后项，Esc 返回。内容含剧透与强闪，视频默认暂停。</p>
 ${paragraph('图号','B0001 至 B1064 中保留原集的 1,000 个文件号，缺号不补，Z 对应《伤物语》，C 为封面。旧的四位 K 号仍会跳到同号 B 图。B02:25319 带冒号，表示片源和帧号。A 是终物语上篇，W 是下篇，X 是续·终物语，H、L、Y、D 依次为花、恋、凭、历。M 为外传季与怪物季，M65 是特别篇。')}
 ${paragraph('时间轴','E02F… 是《化物语》分集帧，EP02-… 是快剪片内镜号，P 是片尾选区。帧从 0 起，区间包含起帧、不包含止帧。每个编号按本片时间戳计时。终物语上篇的《扇公式》分成两集。六部长篇合辑使用连播时间，勿直接套用分集播放时间。')}
 ${paragraph('关系','1,218 张截图含原来的 176 张选样。特殊构图和文字卡有 120 张交集。'+num(rows.n.length)+' 条选读都在当前版本的 '+num(rows.c.length)+' 张候选内。截图与静帧、快剪有 34 对已比对、1,008 对待核。另有 103 对选读和分集静帧经同号画面对照，均可双向跳转。')}
 ${paragraph('来源','六套片源包括化、伪、猫、倾、囮、鬼物语。猫分黑白两篇，总集篇另列。新增 34 份片源，包括 27 集、1 部特别篇与 6 部连播合辑。分集 E 索引独立计帧。抽样、标签和画面配对不代表整集逐帧复审。')}
 <p>${ext(data.src+'tree/'+data.rev,'scillidan · 截图集（固定版本）')}　${ext('https://www.bilibili.com/video/BV1YV1vznEtL/','首蛞蝓《我把物语系列带进了现实》')}　<a href="episodes.html">分集放映室 ↗</a>　${ext('https://github.com/hanajd/monogatari-cuts','GitHub')}</p><p>非官方研习项目。影像与截图权利归原权利人，个人练习与参考资料单独标明。</p>${media?'':mediaControls()}${localLinks()}</div>`
}
const serveCut=k=>linked('cut'+k)||edition.movie?.['cut'+k]
function videos(r){
 const out=[]
 function clip(src,name,start=0,end=null,rate=24000/1001){if(src)out.push({src,name,start,end,rate})}
 if(r.t==='q'){
  const k=r.a[0],src=linked(k)||edition.movie?.[k]||'../assets/clips/'+k+'.mp4'
  clip(src,'单镜　F'+r.f+'–'+(r.end-1),r.f,r.end);clip(src,'整段　'+k)
 }
 if(r.t==='n')clip(linked(r.id+'/clip')||(local?'../素材库.nosync/实例/'+r.code+'/F'+pad(r.f,5)+'.mp4':''),'选读片段　'+tc(r.from)+' – '+tc(r.to),0,null,S.entries[r.code][4])
 if(r.t==='v')clip(edition.movie[r.id],'制作对照',0,null,24)
 if(r.t==='e'||r.t==='d'){
  const nums=r.t==='d'?[r.i]:r.clips
  for(const k of nums){
   const [,a,b]=ranges[k],src=serveCut(k)
   if(src&&r.f>a)clip(src,'从当前帧看　F'+r.f,r.f-a)
   clip(src,'完整区间　F'+a+'–'+(b-1))
  }
  for(const [e,a,b,f]of samples)if(e===r.ep&&(r.t==='e'?(a<=r.f&&r.f<b):(r.f<=a&&a<r.end)))clip('samples/'+f,'精选　F'+a+'–'+(b-1))
 }
 return out
}
let clips=[],clipIndex=0,runVideo=0
function player(){
 if(!clips.length)return ''
 return `<div class="player"><div class="row">${clips.map((v,i)=>`<button data-clip="${i}">${esc(v.name)}</button>`).join('')}</div>
 <div id="film" hidden><video playsinline controls preload="auto" muted></video><div class="row"><button data-frame="-1">− 1 帧</button><button data-frame="1">＋ 1 帧</button><button data-restart>回到开头</button><a target="_blank" rel="noopener" id="asset">打开视频 ↗</a></div><small>画面含快速切换，浏览器步进近似定位。</small></div></div>`
}
function selectClip(i,offset=0){
 const n=++runVideo,c=clips[i],v=$('film').querySelector('video');clipIndex=i
 $('film').hidden=false;v.pause();v.src=c.src;$('asset').href=c.src
 $('film').parentElement.querySelectorAll('[data-clip]').forEach((b,j)=>b.classList.toggle('sel',j===i))
 v.onloadedmetadata=()=>{v.currentTime=(c.start+offset)/c.rate}
 v.onplay=()=>{
  if(c.end&&v.currentTime>=(c.end-0.5)/c.rate)v.currentTime=c.start/c.rate
  const loop=()=>{
   if(n!==runVideo||v.paused)return
   if(c.end&&v.currentTime>=(c.end-.35)/c.rate){v.pause();v.currentTime=(c.end-1)/c.rate}
   else requestAnimationFrame(loop)
  };if(c.end)requestAnimationFrame(loop)
 }
 v.onerror=()=>toast('视频未能打开，请检查本机素材或解码支持')
}
function meta(r){
 if(['n','c'].includes(r.t)){
  const mix=r.code==='B09'||r.code==='B06'&&r.f>=700&&r.f<=740||r.code==='B15'&&r.f>=35833&&r.f<=36147
  return [r.episode,S.entries[r.code][1],r.fresh?extra.entries[r.code][7]:mix?'CASO MP4':'VCB-S MKV',tc(r.ms),'F'+r.f,r.t==='n'?'选读区间 ['+r.start+', '+r.end+')':'候选特征'].join('　·　')
 }
 if(r.t==='e')return '化物语 · '+r.code+'　CASO　'+tc(r.ms)+'　F'+r.f
 if(r.t==='d')return '化物语 · '+r.code+'　['+r.f+', '+r.end+')　'+tc(r.ms)+' – '+tc(ms(r.end))
 if(r.t==='b')return [r.prov,r.g,r.c+' '+data.styles[r.c].n,r.col+' '+r.hx].join('　·　')
 if(r.t==='q')return '快剪　'+r.a[0]+'　'+(r.layout||r.kind)+'　片内 ['+r.f+', '+r.end+')'
 return [r.prov,...(r.a||[]),r.times].filter(Boolean).join('　·　')
}
function fullImage(r){
 const z=r.t==='d'?E[r.lo]:r,src=photo(z,true),has=src||sheet(z,true)
 const srcLink=z.t==='b'?ext(data.src+'blob/'+data.rev+'/'+z.src,'来源原图'):''
 const img=`<button class="full" ${has?'data-zoom="'+z.id+'"':'data-open="media"'}>${image(z,true)}</button>`
 return `<div>${img}<div class="row imageLinks">${has?`<button data-zoom="${z.id}">放大</button>`:''}${src?ext(src,'打开图片'):''}${srcLink}${local&&z.t==='p'?ext(edition.crops[z.id],'查看选区'):''}${!has?action('media','连接素材'):''}<button data-pin="${r.id}">${pins.includes(r.id)?'移出对照':'＋ 加入对照'}</button></div></div>`
}
function pictures(ids,caption=false){
 return `<div class="panels ${ids.length===2?'pair':''}">${ids.map((i,k)=>{
  const r=get(i)
  return `<section><button class="full" data-open="${i}">${image(r,true)}<span class="small">${pad(k+1)}　${esc(i)}　／　${esc(blurb(r))}</span></button>
  <div class="row"><b>${esc(r.n)}</b>${pin(i)}</div>${caption?'<p>'+esc(r.o||more(r))+'</p>':''}</section>`
 }).join('')}</div>`
}
function groupPage(g){
 const method=g.x&&data.method[g.x],source=g.t==='r'?ext(g.x,'首蛞蝓 · 我把物语系列带进了现实'):''
 return `<div class="essay"><small>${esc(types[g.t])}　／　${esc(g.id.toUpperCase())}　${esc(g.times)}</small>
 <h2 id="readTitle">${esc(g.n)}</h2><p class="leadNote">${esc(g.o)}</p>${pictures(g.ids)}
 <div class="row">${g.ids.length<=4&&g.ids.length>=2?`<button data-set="${g.id}" class="primary">并排细读这 ${g.ids.length} 幅</button>`:''}${source}${method?action(method,get(method).n):''}${local&&['x01','t01'].includes(g.id)?edition.labs[1]:''}</div>
 ${paragraph('试一试',g.u)}${paragraph('检查',g.w)}${paragraph('对照',g.cite)}
 ${g.t==='r'?'<p>时间码对应外部实景视频。上方配图是图鉴中的对照例子。</p>':''}
 ${g.t==='s'?`<button data-go="space" data-fill="s" data-val="${esc(g.n)}">看这一手法的全部图目 →</button>`:''}</div>`
}
function strip(r){
 const w=extra.windows[r.id]
 if(!w)return ''
 const tag=clips.length?'button':'div'
 return `<section class="sequence"><h3>${esc(w.title)}</h3>
  <div class="moments">${w.ticks.map(([f,t],i)=>{
    const j=w.offset+i
    return `<${tag} ${clips.length?'data-moment="'+(f-r.start)+'"':''}><span class="plate"><span class="sprite" role="img" aria-label="${esc(t)}" data-src="supplement/change.webp" style="background-size:800% 800%;background-position:${j%8*100/7}% ${Math.floor(j/8)*100/7}%"></span></span><small>F${f}</small><b>${esc(t)}</b></${tag}>`
  }).join('')}</div>${clips.length?'<small>点任一画面，定位到片段里的对应帧。</small>':''}</section>`
}
function panel(r){
 const sty=data.styles[r.c],old=data.old[r.old],others=unique([...(backrefs.get(r.id)||[]),...(r.s||[]).map(z=>byStyle[z]),sty&&data.method[sty.m],...(r.a||[]).map(t=>data.method[t.slice(0,2)])].filter(Boolean))
 const moreLinks=others.map(id=>action(id,get(id).n)).join('')
 const rel=[...(r.twin?[[r.twin,'跨版本同帧 · 已核对']]:[]),...(r.rel||[])]
 const near=r.code&&['c','n'].includes(r.t)?rows.c.slice(Math.max(0,r.ci-2),r.ci+3).filter(x=>x.code===r.code&&x!==r):[]
 clips=videos(r)
 return `<small>${esc(r.id)}　／　${esc(blurb(r))}</small><h2 id="readTitle">${esc(r.n)}</h2><p class="byline">${esc(meta(r))}</p>
 <div class="split"><div>${fullImage(r)}${player()}${!clips.length&&['d','e','n'].includes(r.t)&&!local?action('media','接入本地视频'):''}</div><div>
 ${paragraph('画面',r.o)}${paragraph('制作',r.u)}${paragraph('检查',sty?.u)}
 ${r.t==='c'?paragraph('提示','这是一条视觉特征候选，暂未写逐图分析。可对看前后候选，复核画面变化。'):''}
 ${r.t==='b'?`<button class="chip" data-go="all" data-fill="c" data-val="${r.c}">读同一主类　${esc(sty.n)}</button>`:''}
 ${r.fresh?`<button class="chip" data-go="new" data-fill="code" data-val="${r.code}">看这部片的选读</button>`:''}
 ${r.key?`<button class="chip" data-go="note" data-fill="key" data-val="${r.key}">同一手法　${esc(r.method)}</button>`:''}
 <div class="row">${unique([...(r.a||[]),...(r.s||[])]).map(t=>`<button data-term="${esc(t)}" class="tag">${esc(t)}</button>`).join('')}</div>
 ${old?`<details><summary>旧版选样　${esc(r.old)}</summary>${paragraph('旧注',r.past)}${paragraph('用法',old.use)}${paragraph('注意',old.avoid)}</details>`:''}
 ${local&&r.id==='B02:25319'?edition.labs[2]:''}
 ${rel.length?'<h3>画面对照</h3><div class="row">'+rel.map(([i,n])=>action(i,n+'　'+i)+(n.includes('已')?`<button class="text" data-pair="${i}">并排看</button>`:'')).join('')+'</div>':''}
 ${moreLinks?'<h3>相关专题</h3><div class="row">'+moreLinks+'</div>':''}
 ${r.clips?.length?'<h3>覆盖本帧的片段</h3><div class="row">'+r.clips.map(i=>action('cut'+i,'F'+ranges[i][1]+'–'+(ranges[i][2]-1))).join('')+'</div>':''}
 </div></div>${strip(r)}${near.length?'<h3>'+(r.fresh&&!local?'同一片源的相邻选读':'同一片源的相邻候选')+'</h3><div class="grid">'+near.map(tile).join('')+'</div>':''}
 ${r.t==='d'?'<h3>区间内的入选静帧</h3><div class="grid">'+E.slice(r.lo,r.hi).map(tile).join('')+'</div>':''}`
}
function toast(text){$('msg').textContent=text;$('msg').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('msg').hidden=true,3000)}
function refreshPins(){
 $('compare').innerHTML='并排看 <b>'+pins.length+'</b>'
 $('tray').hidden=!pins.length
 $('tray').innerHTML=pins.map(id=>`<button data-pin="${id}">${id} ×</button>`).join('')+`<button class="primary" data-open="compare" ${pins.length<2?'disabled':''}>并排看</button><button data-empty>清空</button>`
 document.querySelectorAll('[data-pin]:not(#tray button)').forEach(b=>{
  const a=pins.includes(b.dataset.pin)
  if(b.classList.contains('pin')){b.textContent=a?'✓':'＋';b.setAttribute('aria-pressed',a);b.setAttribute('aria-label',(a?'移出':'加入')+'对照 '+b.dataset.pin)}
  else b.textContent=a?'移出对照':'＋ 加入对照'
 })
}
function togglePin(id){
 if(pins.includes(id))pins=pins.filter(i=>i!==id)
 else if(pins.length<4)pins.push(id)
 else return toast('最多同时对照四幅，请先移出一幅。')
 refreshPins()
 if(active==='compare')open('compare',false)
}
function replaceHash(fragment){
 const url=new URL(location.href);url.hash=fragment
 try{history.replaceState(null,'',url.href)}catch{}
}
function open(id,remember=true,seq=null){
 if(!get(id)&&!['media','about','compare'].includes(id))return
 if(active&&remember&&active!==id)stack.push({id:active,sequence,y:$('reader').scrollTop})
 const prev=get(active)
 if(seq)sequence=seq
 else if(prev?.ids?.includes(id))sequence=prev.ids
 else if(!sequence.includes(id)){
  const r=get(id)
  sequence=current.some(x=>x.id===id)?current.map(x=>x.id):r?.ids?groups(r.t).map(x=>x.id):rows[r?.t]?.map(x=>x.id)||[]
 }
 active=id;clips=[];runVideo++
 if(id==='compare'){
  $('detail').innerHTML=`<div class="essay"><h2 id="readTitle">并排看</h2>${pins.length>1?pictures(pins,true):'<p>点画面上的 ＋ 选两至四幅，在这里比较版面、颜色与轮廓。</p>'}</div>`
 }else if(id==='about'||id==='media')$('detail').innerHTML=about(id==='media')
 else $('detail').innerHTML=get(id).ids?groupPage(get(id)):panel(get(id))
 $('reader').querySelectorAll('[data-step]').forEach(b=>{const i=sequence.indexOf(id);b.disabled=i<0||!sequence[i+Number(b.dataset.step)]})
 $('place').textContent=sequence.includes(id)?(sequence.indexOf(id)+1)+' / '+num(sequence.length):''
 if(!$('reader').open){lastScroll=window.scrollY;$('reader').showModal()}
 $('reader').scrollTop=0;document.body.classList.add('locked')
 loadPics($('detail'));refreshPins()
 replaceHash(id==='compare'?'compare/'+pins.join(','):id)
}
function returnHash(){
 if(book==='search')return 'search/'+encodeURIComponent(query)
 if(book!=='new')return book
 const parts=Object.entries(filters).filter(([,v])=>v)
 if(parts.length===1&&['code','facets'].includes(parts[0][0]))return 'new/'+parts[0][1]
 return parts.length?'new/?'+new URLSearchParams(parts):'new'
}
function dismiss(update=true){
 active='';stack=[];sequence=[];runVideo++
 if($('reader').open){$('reader').close();$('detail').replaceChildren();document.body.classList.remove('locked');window.scrollTo(0,lastScroll)}
 if(update)replaceHash(returnHash())
}
function back(){if(!stack.length)return dismiss();const x=stack.pop();open(x.id,false,x.sequence);$('reader').scrollTop=x.y}
function step(n){const i=sequence.indexOf(active);if(i>=0&&sequence[i+n])open(sequence[i+n],false,sequence)}
function change(k,fs={},q=''){
 clearTimeout(timer);dismiss(false);book=books[k]?k:'home';filters=fs;page=1;query=q;$('q').value=q
 replaceHash(returnHash());render(true)
}
function search(q,submit=false){
 const raw=q;q=q.trim()
 const id=lookup(q)
 if(id&&submit){open(id);return}
 if(!q&&book!=='search')return
 change(q?'search':'home',{},q);if(!submit)$('q').value=raw
}
function route(){
 let h='';try{h=decodeURIComponent(location.hash.slice(1))}catch{}
 if(h.startsWith('search/'))return search(h.slice(7))
 if(h.startsWith('compare/')){
  pins=unique(h.slice(8).split(',').filter(i=>get(i)&&!get(i).ids)).slice(0,4);open('compare');return
 }
 const id=lookup(h)
 if(id||h==='about'||h==='media'){open(id||h);return}
 const [k,sub]=(Object.prototype.hasOwnProperty.call(sections,h)?sections[h]:h).split('/')
 if(k==='new'&&sub?.startsWith('?')){
  const fs={}
  for(const [key,v] of new URLSearchParams(sub))if(['series','kind','code','facets','key'].includes(key)&&v)fs[key]=v
  return change('new',fs)
 }
 if(k==='new'&&['text','shape','motion'].includes(sub))return change('new',{facets:sub})
 if(k==='new'&&Object.hasOwn(extra.entries,sub))return change('new',{code:sub})
 change(Object.hasOwn(books,k)?k:'home',sub&&['focus','app'].includes(k)?{t:sub}:{})
}
$('folder').onchange=e=>{
 bindKeys()
 let count=0
 for(const f of e.target.files){
  const name=clean(f.name),path=clean(f.webkitRelativePath||name),pair=path.split('/').slice(-2).join('/')
  const opening=name.match(/^化物语_(EP\d\d)_.*\.mp4$/)
  const fast=opening?opening[1]+(/春假回忆/.test(name)?'m':''):''
  const k=keys.get(pair)||keys.get(name)||keys.get(fast+'.mp4')||(/^E\d\d_.*\.(jpg|mp4)$/i.test(name)&&keys.get(name.split('_',3).join('_')+'_'))
  if(!k||!f.size)continue
  if(urls.has(k)){URL.revokeObjectURL(urls.get(k));urls.delete(k)}
  files.set(k,f);count++
 }
 e.target.value='';render();open('media',false);toast('本次匹配 '+num(count)+' 个文件')
}
document.addEventListener('click',e=>{
 if(book==='new'&&e.target.closest('nav a[href="#new"]')){e.preventDefault();return change('new')}
 const b=e.target.closest('button');if(!b||b.disabled)return
 const d=b.dataset
 if(d.open)return open(d.open)
 if(d.pin)return togglePin(d.pin)
 if(d.empty!=null){pins=[];refreshPins();return}
 if(d.set||d.pair){pins=d.set?get(d.set).ids.slice():[active,d.pair];return open('compare')}
 if(d.zoom){$('zoom').querySelector('div').innerHTML=image(get(d.zoom),true);$('zoom').showModal();loadPics($('zoom'));return}
 if(d.page){page=Number(d.page);render();$('list').scrollIntoView();return}
 if(d.step)return step(Number(d.step))
 if(d.term)return change('search',{},d.term)
 if(d.go)return change(d.go,{[d.fill]:d.val})
 if(d.pick!=null)return $('folder').click()
 if(d.clear!=null){urls.forEach(u=>URL.revokeObjectURL(u));urls.clear();files.clear();render();return open('media',false)}
 if(d.clip!=null)return selectClip(Number(d.clip))
 if(d.moment!=null){
  const offset=Number(d.moment),v=$('film').querySelector('video')
  v.pause()
  if(v.readyState>=1)v.currentTime=offset/clips[0].rate
  else selectClip(0,offset)
  for(const b of document.querySelectorAll('[data-moment]'))b.classList.toggle('sel',b===e.target.closest('button'))
  $('film').scrollIntoView({block:'center'})
  return
 }
 if(d.frame||d.restart!=null){
  const c=clips[clipIndex],v=$('film').querySelector('video');v.pause()
  const max=c.end||Math.round(v.duration*c.rate)
  if(!Number.isFinite(max))return
  v.currentTime=(d.restart!=null?c.start:Math.min(max-1,Math.max(c.start,Math.round(v.currentTime*c.rate)+Number(d.frame))))/c.rate
  return
 }
 switch(b.id){
 case 'media':return open('media')
 case 'origin':online=!online;return render()
 case 'reset':filters={};page=1;replaceHash(returnHash());return render()
 case 'compare':return open('compare')
 case 'unzoom':return $('zoom').close()
 case 'back':return back()
 case 'close':return dismiss()
 }
})
$('reader').addEventListener('cancel',e=>{e.preventDefault();back()})
$('reader').onclick=e=>{if(e.target===$('reader'))dismiss()}
$('zoom').onclick=e=>{if(e.target!==$('unzoom'))$('zoom').close()}
$('q').oninput=e=>{clearTimeout(timer);if(e.isComposing)return;timer=setTimeout(()=>search($('q').value),220)}
$('find').onsubmit=e=>{e.preventDefault();clearTimeout(timer);search($('q').value,true)}
$('filters').onchange=e=>{
 const k=e.target.dataset.filter
 if(k==='series'||k==='kind')delete filters.code
 filters[k]=e.target.value;page=1
 if(book==='new')replaceHash(returnHash())
 render()
}
$('pages').onchange=e=>{page=Number(e.target.value)||1;render();$('list').scrollIntoView()}
document.addEventListener('keydown',e=>{
 if(['INPUT','SELECT','VIDEO'].includes(e.target.tagName)||$('zoom').open)return
 if(active&&['ArrowRight','ArrowLeft'].includes(e.key)){e.preventDefault();step(e.key==='ArrowRight'?1:-1)}
 if(!active&&e.key==='/'){e.preventDefault();$('q').focus()}
})
window.addEventListener('hashchange',route)
$('kind').textContent=local?'本机合订本':'公开研习版'
render();route();refreshPins()
})()
