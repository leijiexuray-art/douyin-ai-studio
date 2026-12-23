// Run offscreen with Three.js r180 and OrenCut's renderer.js. Frame times are in seconds.
import * as T from './package/build/three.module.js'
const rad=Math.PI*2, clamp=x=>Math.max(0,Math.min(1,x)), ease=x=>1-(1-clamp(x))**3
let seed=728
const rand=()=> (seed=seed*16807%2147483647)/2147483647
function canvas(w,h){return Object.assign(document.createElement('canvas'),{width:w,height:h})}
const renderer=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true})
renderer.setSize(1500,1500)
const scene=new T.Scene(),cam=new T.PerspectiveCamera(33,1,.01,100)
scene.background=new T.Color(0x050609)
const optical=new T.Group()
scene.add(optical)
const gold=0xeab978
function ring(r,z,d,color,rough=.27){
 const mesh=new T.Mesh(new T.TorusGeometry(r,d,16,192),new T.MeshStandardMaterial({color,roughness:rough,metalness:.85}))
 mesh.position.z=z
 optical.add(mesh)
 return mesh
}
for(let i=0;i<9;i++){
 ring(.89+.058*i,-i*.096,.056,i%3===0?gold:0x353538)
 ring(.92+.058*i,-i*.096+.041,.008,0xffeed9)
}
for(let i=0;i<24;i++)ring(.39+i*.021,-.1+i*.004,.009,i%7?0x26272b:gold)
const iris=new T.Mesh(new T.SphereGeometry(.89,96,56),new T.MeshPhongMaterial({color:0x03090f,specular:0x88b8c9,shininess:16}))
iris.scale.z=.31;iris.position.z=-.245;optical.add(iris)
const ticks=new T.InstancedMesh(new T.BoxGeometry(.013,.09,.048),new T.MeshStandardMaterial({color:gold,metalness:.77}),360)
const obj=new T.Object3D()
for(let i=0;i<360;i++){
 let a=i*rad/360
 obj.position.set(1.22*Math.cos(a),1.22*Math.sin(a),-.44)
 obj.rotation.z=a+Math.PI/2;obj.scale.y=i%10?.48:1.4;obj.updateMatrix();ticks.setMatrixAt(i,obj.matrix)
}
optical.add(ticks)
function light(c,n,x,y,z){let l=new T.PointLight(c,n);l.position.set(x,y,z);scene.add(l);return l}
const key=light(0xffcd8b,130,-3,1,2)
light(0x9bbfd8,78,3,-2,1);light(0xfca24e,85,-.6,2,-2)
scene.add(new T.AmbientLight(0xffd3a4,.42))
const disk=new T.Group()
scene.add(disk)
const pts=[],colors=[]
for(let i=0;i<52000;i++){
 const a=rand()*rad,r=1.05+rand()**2*2.7, b=rand()**4
 pts.push(Math.sin(a)*r,(rand()-.5)*(.16+(r-1)*.15)*rand(),Math.cos(a)*r)
 colors.push(.3+b,.095+b*.61,.037+b*.23)
}
const geo=new T.BufferGeometry()
geo.setAttribute('position',new T.Float32BufferAttribute(pts,3))
geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
const cloud=new T.Points(geo,new T.ShaderMaterial({
 vertexColors:true,transparent:true,depthWrite:false,blending:T.AdditiveBlending,
 uniforms:{time:{value:0}},vertexShader:`
 uniform float time;varying vec3 c;
 void main(){
 float a=time*1.6/pow(length(position),1.5);
 vec3 p=position;p.xz=mat2(cos(a),sin(a),-sin(a),cos(a))*p.xz;
 vec4 mv=modelViewMatrix*vec4(p,1.);
 gl_Position=projectionMatrix*mv;gl_PointSize=clamp(29.*color.r/-mv.z,1.,13.);
 c=color*3.2*(.7+.3*sin(position.z*150.+time*4.));}`,
 fragmentShader:`varying vec3 c;void main(){float q=length(gl_PointCoord-.5);gl_FragColor=vec4(c,1.-smoothstep(.01,.5,q));}`
}))
disk.add(cloud)
function optic(t){
 const product=t>=18.5&&t<26, s=product?t-18.5:t<11?t-7:t-34.5
 cam.position.z=product?4.4+2.4*ease(s/3)-1.35*ease((s-5)/2):5.3+2.4*ease(s/4)
 optical.rotation.set(product?.44*Math.sin(s*.8):.04,product?-1.25+1.84*ease(s/6):.08,t*.25)
 optical.children.slice(0,18).forEach((m,i)=>m.position.z=-Math.floor(i/2)*(.096+(product?.21*Math.sin(clamp(s/5.7)*Math.PI):0))+(i%2)*.041)
 disk.rotation.set(.22+.14*Math.sin(t*.6),.2,product?-.42:-.21+.16*Math.cos(t*.51))
 cloud.material.uniforms.time.value=t
 key.position.set(Math.sin(t*1.23)*3,1.6*Math.cos(t),2.2)
 renderer.render(scene,cam)
 return renderer.domElement
}
const load=async url=>{let im=new Image();im.src=url;await im.decode();return im}
const library=await Promise.all(Array.from({length:33},(_,i)=>load('orencut/previews/'+String(i+1).padStart(2,'0')+'.jpg')))
const grain=canvas(320,320), g=grain.getContext('2d'), ns=g.createImageData(320,320)
for(let i=0;i<ns.data.length;i+=4){ns.data.fill(rand()*255,i,i+3);ns.data[i+3]=255}g.putImageData(ns,0,0)
// OrenCut 23 FilmWall motion paths, 19 FloorMarker and 07 two-line reveal. See motion/LICENSE and NOTICE.
const wallTracks = [
  [[0,0,0],[30,88,12],[73,171,5],[110,240,-2],[151,302,-17],[190,376,-31],[225,442,-44],[283,552,-65]],
  [[0,0,0],[30,-37,7],[73,-126,28],[110,-211,52],[151,-294,86],[190,-374,107],[225,-441,130],[283,-551,154]],
  [[0,0,0],[30,106,-22],[73,224,-48],[110,310,-72],[151,397,-99],[190,481,-120],[225,558,-138],[283,664,-164]],
  [[0,0,0],[30,-42,-3],[73,-137,1],[110,-219,13],[151,-311,25],[190,-393,40],[225,-466,56],[283,-577,76]],
]
function wall(c,t){
 const s=t-28,f=s*43,scale=2.4-1.38*ease(s/4.6)+1.8*clamp((s-5)/1.5)**3
 c.save();c.rotate(-.192+.13*ease(s/6));c.scale(scale,scale)
 for(let j=-4;j<=4;j++){
  const track=wallTracks[(j+4)%4],n=track.findIndex(v=>v[0]>=f)
  const [a,x]=track[Math.max(n-1,0)],[b,y]=track[n]
  const dx=x+(y-x)*(f-a)/(b-a||1)
  for(let k=-6;k<=6;k++){
   const tile=library[(k+6+(j+4)*11)%33]
   const left=k*368+dx-180,top=j*215-100
   c.save();c.beginPath();c.roundRect(left,top,352,198,8);c.clip()
   const h=352*tile.height/tile.width
   c.drawImage(tile,left,top+(198-h)/2,352,h);c.restore()
  }
 }
 c.restore()
}
const cuts=[0,4,7,10.5,14.5,18.5,25.5,28,34.5], sources=['M','G',null,'P','A',null,'P',null,null]
const frames=[canvas(1920,1080),canvas(1080,1920)]
window.frame=async (i,cover=false)=>{
 const t=i/30,k=cuts.findLastIndex(v=>t>=v),s=t-cuts[k],p=sources[k]
 const im=p?await load('plates/'+p+String(1+Math.floor(s*30+.001)+(k===6?22:0)).padStart(3,'0')+'.jpg'):k===7?null:optic(t)
 return frames.map((out,portrait)=>{
 const w=out.width,h=out.height,c=out.getContext('2d')
 c.save();c.fillStyle='#050609';c.fillRect(0,0,w,h);c.translate(w/2,h/2)
 function glow(x,y,r,b,col){
  c.save();c.translate(x,y);c.scale(r,b)
  const g=c.createRadialGradient(0,0,0,0,0,1);g.addColorStop(0,col);g.addColorStop(1,'transparent')
  c.fillStyle=g;c.fillRect(-1,-1,2,2);c.restore()
 }
 function type(str,x,y,size,spacing,color='#ffdfac',font='Arial',weight=500){
  c.save();c.fillStyle=color;c.font=weight+' '+size+'px '+font;c.textAlign='center';c.textBaseline='middle'
  c.letterSpacing=spacing+'px';c.shadowColor='#000';c.shadowBlur=16;c.fillText(str,x+spacing/2,y,w*.89);c.restore()
 }
 if(p){
  const z=Math.max(h/im.height,w/im.width)*(1.04+.06*Math.cos(s*1.3))
  const a=im.width*z,b=im.height*z
  c.drawImage(im,-a/2,-b/2,a,b)
  c.save();c.globalCompositeOperation='color';c.fillStyle=k===4?'#4582ac88':'#e19b46ae';c.fillRect(-w/2,-h/2,w,h);c.restore()
  if(k===6){
   c.fillStyle='#030609d0';c.fillRect(-w/2,-h/2,w,h)
   c.save();c.scale(.67+.33*ease(s/2),.67+.33*ease(s/2))
   const fit=(x,y,a,b)=>{c.save();c.beginPath();c.roundRect(x-a/2,y-b/2,a,b,10);c.clip();c.drawImage(im,x-b*8/9,y-b/2,b*16/9,b);c.restore()}
   if(portrait){fit(0,-345,864,486);fit(0,326,406,722)}
   else{fit(-233,0,1056,594);fit(573,0,405,720)}
   c.restore()
  }
 }else if(k===7){
  wall(c,t);c.fillStyle='rgba(3,6,9,'+(.21+.58*ease((s-1.4)/2))+')';c.fillRect(-w/2,-h/2,w,h)
 }else{
  glow(-360,-230,950,580,'#61391f90');glow(490,220,870,660,'#23476389')
  const size=(portrait?1430:1570)*(k===5?1.09:1)
  c.save();c.globalCompositeOperation="screen";c.drawImage(im,-size/2+(portrait||k!==5?0:195),-size/2,size,size);c.restore()
  c.save();c.globalCompositeOperation='lighter'; c.translate(portrait||k!==5?0:195,0);glow(0,0,150,140,'#ff9f4094');glow(0,0,34,34,'#fff6cb');glow(0,0,830,4,'#ffbe67cb');c.restore()
 }
 const shade=c.createRadialGradient(0,0,155,0,0,1100)
 shade.addColorStop(0,'transparent');shade.addColorStop(1,'#01030ae8');c.fillStyle=shade;c.fillRect(-w/2,-h/2,w,h)
 const offset=portrait?605:315
 if(k===0||k===1){
  c.globalAlpha=ease(s/.9)
  type(k?'02    /    NEURAL FIELD':'01    /    SILICON',0,offset,21,7)
  c.globalAlpha=1
 }
 if(k===2||k===8){
  c.fillStyle='#01020692';c.fillRect(-w/2,-h/2,w,h)
  c.save();c.globalAlpha=ease(s/.7)
  type(k===2?'光的引力':'SILKLAB',0,-31,k===2?143:135,22+20*Math.exp(-s),'#fff1d6',k===2?'"Songti SC",serif':'Didot,serif',600)
  c.globalAlpha=ease((s-.78)/.65)
  type(k===2?'GRAVITY OF LIGHT':'电影级 AI 影像  ×  程序化动效定制平台',0,111,k===2?26:35,k===2?12:5,'#fad096','"PingFang SC",sans-serif')
  if(k===8)type('丝 光 影 像     /     ORIGINAL FILMS',0,offset,21,5)
  c.restore()
 }
 if(!cover&&(k===3||k===5)){
  const y=portrait?635:295,x=portrait?0:-578
  glow(x,y,390,170,"#040508bb");c.save();c.globalAlpha=ease(s/.5)
  type(k===3?'商业叙事':'光学重构',x,y,56,9,'#fff6e2','"Songti SC",serif',700)
  type(k===3?'I    /    STORY':'III    /    OPTICS',x,y+66,18,5)
  c.restore()
 }
 if(k===4){
  const value=OrenCutRenderer.counterValue(Math.floor(s*30),1260)
  const x=portrait?0:-540,y=portrait?486:150
  glow(x,y,530,300,'#02050cfa')
  type(String(value).padStart(4,'0'),x,y,146,4,'#fff2d8','Didot,serif')
  type('II    /    光流采样    ·    FRAMES',x,y+112,24,4)
  const rise=[45,38.5,17.2,10.6,6.6,4.1,2.5,1.6,.8,0],age=Math.floor(s*30)-21
  if(age>=0){
   const x=159+65*Math.cos(t),y=-77+74*Math.sin(t),dy=-188+rise[Math.min(age,9)]*4
   c.fillStyle='#f6cb84';c.fillRect(x,y+dy,2,-dy);c.fillRect(x,y+dy,166,50)
   type('L 03   /   锁定',x+83,y+dy+25,20,1,'#171411')
   c.strokeStyle='#fff2d8';c.lineWidth=2;c.beginPath();c.arc(x,y,22+12*Math.sin(t*6),0,rad);c.stroke()
  }
 }
 if(k===7&&s>1.6){
  c.save();c.globalAlpha=ease((s-1.6)/.6)
  type('33',0,-41,226,1,'#fff0cd','Didot,serif')
  type('动效矩阵    /    MOTION LIBRARY',0,128,27,5);c.restore()
 }
 if(s<.45&&k>0){c.globalAlpha=.5*(1-s/.45)**4;c.fillStyle='#ffe6bd';c.fillRect(-w/2,-h/2,w,h);c.globalAlpha=1}
 c.globalAlpha=.04;c.fillStyle=c.createPattern(grain,'repeat');c.translate(i%61,i%101);c.fillRect(-w,-h,w*2,h*2);c.restore()
 if(!portrait){c.fillStyle='#030305';c.fillRect(0,0,w,94);c.fillRect(0,h-94,w,94)}
 return out.toDataURL('image/jpeg',.94).split(',')[1]
 })
}
