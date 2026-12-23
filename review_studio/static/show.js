'use strict'
const $=id=>document.getElementById(id)
const film=$('film'), scene=$('scene'), hero=film.parentElement
const reels={
  'mech-battle':['怒潮','BREAKWATER','暴雨海港 · 臂刃与火箭重拳','10'],
  'commerce-swap':['一镜三穿','ONE TAKE, THREE LOOKS','服装电商 · 同源动作换装与换模重塑','13'],
  gravity:['光的引力','GRAVITY OF LIGHT','电影级 AI 影像 × 程序化动效定制','42']
}
function loadFilm(){
  const reel=hero.dataset.reel, mode=hero.querySelector('[data-mode][aria-pressed=true]')
  film.src='/film/'+reel+'-'+mode.dataset.mode+'.mp4'
  film.poster=reel==='gravity'?'/film/poster-'+mode.dataset.mode+'.jpg':'/film/'+reel+'.jpg'
  film.ariaLabel=reels[reel][0]+' '+mode.textContent
  film.replaceChildren()
  if(reel==='gravity'){
    const track=document.createElement('track')
    Object.assign(track,{kind:'captions',srclang:'zh',label:'简体中文',src:'/film/gravity.vtt'})
    film.append(track)
  }
}
for(const tab of $('reels').children)tab.onclick=()=>{
  hero.dataset.reel=tab.dataset.film
  activate($('reels'),tab)
  const [title,en,tag,seconds]=reels[tab.dataset.film]
  hero.querySelector('h1').textContent=title
  hero.querySelector('.english').textContent=en
  $('tagline').textContent=tag
  $('play').textContent='▶　播放全片　00:'+seconds
  loadFilm()
}
function leave(){
  film.pause()
  hero.classList.remove('active','theater')
  $('close').hidden=true
  if(document.fullscreenElement===film)document.exitFullscreen()
}
$('close').onclick=leave
film.onended=leave
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&hero.classList.contains('theater'))leave()})
function play(full){
  scene.pause()
  hero.classList.add('active')
  $('close').hidden=false
  film.muted=false
  film.currentTime=0
  film.play().catch(()=>film.focus())
  if(full){
    const maximize=()=>hero.classList.add('theater')
    if(film.requestFullscreen)film.requestFullscreen().catch(maximize)
    else if(film.webkitEnterFullscreen)film.webkitEnterFullscreen()
    else maximize()
  }
}
$('play').onclick=()=>play(false)
$('full').onclick=()=>play(true)
document.querySelectorAll('[data-mode]').forEach(button=>button.onclick=()=>{
  if(button.ariaPressed==='true')return
  const pos=film.currentTime, running=!film.paused
  hero.querySelector('[data-mode][aria-pressed=true]').ariaPressed='false'
  button.ariaPressed='true'
  loadFilm()
  film.currentTime=pos
  if(running)film.play().catch(()=>film.focus())
})
const shots=[
  ['光影分镜',18.5,25.5,'镜组分离，光穿过粒子盘','从微观电路切到光学镜组。用三维环体沿光轴拉开间距，让点光源扫过金属边缘。','Three.js · 52,000 颗粒子 / 360 道刻度\n镜头视角 33° · 旋转 −1.25 → 0.59 rad','27'],
  ['程序化合成',14.5,18.5,'让数字跟上脉搏','把 OrenCut 的滚数曲线与空间标记叠到神经球动态底片。数字对应全片总帧数，金色标签在第 21 帧升起。','＃27 目标 1260 · ＃19 坐标锁定\n28 秒起用 ＃23 斜向矩阵 · 倾角 −11°','27'],
  ['旁白与混音',4,10.5,'给重音留出空间','「一瞬间，世界有了引力。」旁白从 4.42 秒进入，低频冲击在 7 秒落下。播放镜头可听到原片混音。','gemini-3.8-flash-tts · “Quiet power. Short dramatic pause at each comma.”\n48 kHz 立体声 · 实测 −15.1 LUFS','07'],
  ['多端交付',25.5,34.5,'同一幕，两种构图','横版左右排布，竖版上下重排。33 张组件封面分排滑入，再汇聚成矩阵。此处播放竖版，片首可切换对照。','＃23 FilmWall · H.264 / AAC · 30 fps\n1920 × 1080 与 1080 × 1920','23']
]
function button(text,fn){
  const el=document.createElement('button')
  el.textContent=text
  el.onclick=fn
  return el
}
function activate(parent,el){
  for(const b of parent.children)b.ariaPressed=String(el===b)
}
shots.forEach(([title,start,stop,name,desc,settings,id],i)=>{
  const step=button('0'+(i+1)+'　'+title,()=>{
    activate($('steps'),step)
    scene.pause()
    // Pages can return the entire MP4 for a range request, so each shot starts at zero.
    scene.poster='/film/shot-'+(i+1)+'.jpg'
    scene.src='/film/shot-'+(i+1)+'.mp4'
    $('time').textContent='IN  '+start.toFixed(2)+'s　—　OUT  '+stop.toFixed(2)+'s'
    $('shot').textContent=name
    $('process').textContent=desc
    $('params').textContent=settings
    $('seek').onclick=()=>{film.pause();scene.currentTime=0;scene.muted=false;scene.play().catch(()=>scene.focus())}
    $('try').textContent='试用 ＃'+id+' ↓'
    $('try').onclick=()=>{scene.pause();selectId(id)}
  })
  $('steps').append(step)
})
scene.onplay=()=>film.pause()
$('steps').firstChild.click()

const engine=window.OrenCutRenderer, source=$('source'),canvas=$('canvas')
let catalog=[],selected,raf,group=''
const chosen=new Set()
const samples=new Map()
function motionName(item){
  return item.id==='27'?'斜体滚数与副标题':item.title
}
function props(){
  const amount=$('amount')
  return {title:$('title').value.trim(),caption:$('subtitle').value.trim(),
    endValue:amount.value===''?null:Math.max(0,Math.min(9999,Math.round(amount.valueAsNumber))),silk:true}
}
function paint(){
  if(source.readyState<2||!selected)return
  const frame=Math.floor(source.currentTime*selected.fps)
  engine.drawFrame(canvas,source,selected,props(),frame)
  $('scrub').value=source.currentTime/source.duration*1000||0
}
function draw(){
  paint()
  if(!source.paused)raf=requestAnimationFrame(draw)
}
source.onplay=()=>{cancelAnimationFrame(raf);$('toggle').textContent='暂停';draw()}
source.onpause=()=>{$('toggle').textContent='播放';cancelAnimationFrame(raf)}
source.onloadeddata=paint
source.onseeked=paint
source.onerror=()=>{$('status').textContent='未能载入预览，请检查网络或下载离线组件包。'}
$('toggle').onclick=()=>source.paused?source.play():source.pause()
$('scrub').oninput=e=>{if(isFinite(source.duration))source.currentTime=e.target.value*source.duration/1000}
for(const id of ['title','amount','subtitle'])$(id).oninput=paint
function select(item,el){
  selected=item
  activate($('list'),el)
  $('spec').textContent='#'+item.id+'　/　'+item.width+' × '+item.height
  $('name').textContent=motionName(item)
  $('duration').textContent=item.durationSeconds.toFixed(2)+'s'
  $('pack').href='/motion/downloads/orencut-'+item.id+'.zip'
  canvas.width=item.width
  canvas.height=item.height
  source.src='/motion/'+(item.editPath||item.previewPath)
  source.play().catch(()=>{$('toggle').textContent='播放'})
  $('status').textContent=item.id==='27'?'修改标题、目标数字和副标题，直接重绘滚数镜头。':'保留原样片内容，叠加你的品牌、动态数字和副标题。'
  sync()
}
function list(id){
  $('list').replaceChildren()
  const items=catalog.filter(item=>!group||item.group===group)
  for(const item of items){
    const b=button('#'+item.id+'  '+motionName(item),()=>select(item,b))
    const img=new Image()
    img.src='/motion/'+item.posterPath
    img.alt=''
    img.loading='lazy'
    b.prepend(img)
    b.dataset.id=item.id
    $('list').append(b)
  }
  const b=$('list').querySelector('[data-id="'+id+'"]')||$('list').firstChild
  b.click()
  $('list').scrollTop=b.offsetTop-$('list').firstChild.offsetTop
  $('list').scrollLeft=b.offsetLeft-$('list').firstChild.offsetLeft
}
function selectId(id){
  if(!catalog.length)return
  group=''
  activate($('filters'),$('filters').firstChild)
  list(id)
}
$('save').onclick=async()=>{
  if(!selected||!$('amount').reportValidity())return
  const item=selected,values=props(),save=$('save')
  save.disabled=true
  source.pause()
  try{
    save.textContent='正在加载…'
    const res=await fetch('/motion/'+(item.editPath||item.previewPath))
    if(!res.ok)throw Error('读取样片失败，请重试。')
    const blob=await res.blob()
    const output=values.title||values.caption||values.endValue!==null||item.editPath?
      await engine.encode(item,values,blob,p=>save.textContent='正在编码 '+Math.round(p*100)+'%'):blob
    const link=document.createElement('a')
    link.href=URL.createObjectURL(output)
    link.download='SilkLab-'+item.id+'.mp4'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),60000)
    $('status').textContent='已生成 '+link.download+'，请查看浏览器下载记录。'
  }catch(e){$('status').textContent=e.message}
  finally{save.disabled=false;save.textContent='导出定制 MP4 ↓'}
}
const form=$('order')
function checkbox(where,text,value,checked=false){
  const label=document.createElement('label'),box=document.createElement('input')
  box.type='checkbox'
  box.value=value
  box.checked=checked
  label.append(box,text)
  $(where).append(label)
  return box
}
;['品牌电影大片','财经科技深度拆解','产品三维与数据动效','商业门店 Vlog','海外多语种投放'].forEach((s,i)=>checkbox('types',s,s,i===0))
function sync(){
  const f=form.elements
  const types=[...$('types').querySelectorAll(':checked')].map(x=>x.value)
  const names=catalog.filter(x=>chosen.has(x.id)).map(x=>'#'+x.id+' '+motionName(x)+(samples.get(x.id)||''))
  const extra=(f.format.selectedIndex===2?2:0)+Math.max(0,types.length-1)+Math.floor(names.length/4)
  const days=[3,6,12][f.namedItem('length').selectedIndex]+extra
  const text=['丝光影像 SILKLAB · 定制制片方案单','品牌　'+(f.brand.value.trim()||'待确认'),'类型　'+(types.join('、')||'待沟通'),
    '规格　'+f.format.value+'　/　'+f.namedItem('length').value,'诉求　'+(f.goal.value.trim()||'待补充'),
    '动效　'+(names.join('、')||'由导演推荐'),'期望周期　'+(f.date.value.trim()||'待确认'),
    '预估工期　'+days+'–'+(days+Math.ceil(days/2))+' 个工作日','交付　分镜确认 → 样片审阅 → 配音混音 → 高清母版','从素材齐备起算，实际排期及报价以沟通确认为准。']
  $('plan').textContent=text.join('\n')
  $('count').textContent='需求单 ('+chosen.size+')'
  $('add').textContent=chosen.has(selected?.id)?'✓ 已加入 · 点击移除':'＋ 加入需求单'
}
form.oninput=sync
form.onsubmit=e=>e.preventDefault()
$('add').onclick=()=>{
  if(!selected||!$('amount').reportValidity())return
  const {title,endValue,caption}=props()
  const sample=[title,endValue,caption].filter(x=>x!==null&&x!=='').join(' / ')
  if(sample)samples.set(selected.id,'（'+sample+'）')
  $('choices').querySelector('[value="'+selected.id+'"]').click()
}
$('copy').onclick=async()=>{
  try{
    await navigator.clipboard.writeText($('plan').textContent)
    $('notice').textContent='已复制，可粘贴到微信、BOSS 或邮件。'
  }catch{
    const range=document.createRange()
    range.selectNodeContents($('plan'))
    getSelection().removeAllRanges()
    getSelection().addRange(range)
    $('notice').textContent='已选中需求单，请使用系统复制命令。'
  }
}
sync()
fetch('/motion/catalog.json').then(r=>r.json()).then(data=>{
  catalog=data.components
  for(const item of catalog){
    const box=checkbox('choices','#'+item.id,item.id)
    box.parentNode.title=item.title
    box.onchange=()=>{
      if(box.checked)chosen.add(item.id)
      else{chosen.delete(item.id);samples.delete(item.id)}
      sync()
    }
  }
  const groups=['',...new Set(catalog.map(x=>x.group))]
  groups.forEach((g,i)=>{
    const count=catalog.filter(x=>!g||x.group===g).length
    const b=button(['全部','矩阵巡礼','章节落版','金融图表','空间聚焦','清单引文'][i]+'  '+count,()=>{
      group=g
      activate($('filters'),b)
      list()
    })
    $('filters').append(b)
  })
  $('title').value='丝光影像'
  $('amount').value=1260
  $('subtitle').value='每一帧，都有引力'
  selectId('27')
}).catch(()=>{$('status').textContent='组件库加载失败，请刷新重试。'})
