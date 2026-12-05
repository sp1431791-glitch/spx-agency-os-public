/* SPX orb v3: JARVIS particle orb, three.js point cloud. Violet morphing blob with fuzzy
   surface, depth and glow; collapses into a ring on a slow cycle. Reference: owner's reel
   @TAPASKUMAR13. State stays real: working when roster_state.json has a role "active".
   three.js r160 vendored locally (MIT, see vendor/three/LICENSE).
   Simplex noise: Ashima Arts / Ian McEwan webgl-noise (MIT). */
import * as THREE from './vendor/three/three.module.js';
(function(){
var SNOISE=`
vec3 mod289(vec3 x){return x-floor(x*(1.0/289.0))*289.0;}
vec4 mod289(vec4 x){return x-floor(x*(1.0/289.0))*289.0;}
vec4 permute(vec4 x){return mod289(((x*34.0)+1.0)*x);}
vec4 taylorInvSqrt(vec4 r){return 1.79284291400159-0.85373472095314*r;}
float snoise(vec3 v){
 const vec2 C=vec2(1.0/6.0,1.0/3.0);const vec4 D=vec4(0.0,0.5,1.0,2.0);
 vec3 i=floor(v+dot(v,C.yyy));vec3 x0=v-i+dot(i,C.xxx);
 vec3 g=step(x0.yzx,x0.xyz);vec3 l=1.0-g;vec3 i1=min(g.xyz,l.zxy);vec3 i2=max(g.xyz,l.zxy);
 vec3 x1=x0-i1+C.xxx;vec3 x2=x0-i2+C.yyy;vec3 x3=x0-D.yyy;
 i=mod289(i);
 vec4 p=permute(permute(permute(i.z+vec4(0.0,i1.z,i2.z,1.0))+i.y+vec4(0.0,i1.y,i2.y,1.0))+i.x+vec4(0.0,i1.x,i2.x,1.0));
 float n_=0.142857142857;vec3 ns=n_*D.wyz-D.xzx;
 vec4 j=p-49.0*floor(p*ns.z*ns.z);
 vec4 x_=floor(j*ns.z);vec4 y_=floor(j-7.0*x_);
 vec4 x=x_*ns.x+ns.yyyy;vec4 y=y_*ns.x+ns.yyyy;vec4 h=1.0-abs(x)-abs(y);
 vec4 b0=vec4(x.xy,y.xy);vec4 b1=vec4(x.zw,y.zw);
 vec4 s0=floor(b0)*2.0+1.0;vec4 s1=floor(b1)*2.0+1.0;vec4 sh=-step(h,vec4(0.0));
 vec4 a0=b0.xzyw+s0.xzyw*sh.xxyy;vec4 a1=b1.xzyw+s1.xzyw*sh.zzww;
 vec3 p0=vec3(a0.xy,h.x);vec3 p1=vec3(a0.zw,h.y);vec3 p2=vec3(a1.xy,h.z);vec3 p3=vec3(a1.zw,h.w);
 vec4 norm=taylorInvSqrt(vec4(dot(p0,p0),dot(p1,p1),dot(p2,p2),dot(p3,p3)));
 p0*=norm.x;p1*=norm.y;p2*=norm.z;p3*=norm.w;
 vec4 m=max(0.6-vec4(dot(x0,x0),dot(x1,x1),dot(x2,x2),dot(x3,x3)),0.0);m=m*m;
 return 42.0*dot(m*m,vec4(dot(p0,x0),dot(p1,x1),dot(p2,x2),dot(p3,x3)));}`;
var VERT=SNOISE+`
uniform float uT,uAmp,uSpeed,uRing,uSize,uBloom;
attribute float aRand;
varying float vN;
void main(){
 vec3 dir=normalize(position);
 float t=uT*uSpeed;
 float n=snoise(dir*2.6+vec3(0.0,t*0.35,t*0.22));
 n+=0.45*snoise(dir*5.5-vec3(t*0.5));
 float amp=uAmp*(0.8+0.2*sin(uT*0.8+aRand*6.283));
 vec3 blob=position*(1.0+amp*n);
 blob+=dir*(aRand-0.5)*0.07;
 float ang=aRand*6.2831853;
 vec3 ring=vec3(cos(ang)*1.42,(fract(aRand*7.0)-0.5)*0.07,sin(ang)*1.42);
 vec3 p=mix(blob,ring,uRing);
 vec4 mv=modelViewMatrix*vec4(p,1.0);
 gl_Position=projectionMatrix*mv;
 float ps=uSize*(1.0+uBloom*2.4)*(0.65+0.7*fract(aRand*13.0));
 gl_PointSize=ps*(300.0/-mv.z);
 vN=n;}`;
var FRAG=`
uniform float uBloom;
varying float vN;
void main(){
 vec2 uv=gl_PointCoord-0.5;float d=length(uv);
 float a=smoothstep(0.5,0.04,d);
 float k=clamp(vN*0.5+0.5,0.0,1.0);
 vec3 col=mix(vec3(0.40,0.16,0.88),vec3(0.78,0.71,0.99),k);
 col=mix(col,vec3(1.0),smoothstep(0.78,1.0,k)*0.55);
 float alpha=a*(uBloom>0.5?0.09:0.7);
 gl_FragColor=vec4(col,alpha);}`;
function Orb(el,opt){opt=opt||{};var size=opt.size||340,self=this;
 this.n=0;this.work=false;this.dead=false;
 var renderer;
 try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power'});}
 catch(e){el.style.background='radial-gradient(circle,rgba(124,58,237,.5),rgba(7,7,26,0) 70%)';this.set=function(){};return;}
 renderer.setPixelRatio(Math.min(devicePixelRatio||1,2));renderer.setSize(size,size);
 renderer.domElement.style.width=size+'px';renderer.domElement.style.height=size+'px';
 el.appendChild(renderer.domElement);
 var scene=new THREE.Scene();
 var cam=new THREE.PerspectiveCamera(42,1,0.1,50);cam.position.z=4.4;
 var N=parseInt(new URLSearchParams(location.search).get('n')||'9000'),pos=new Float32Array(N*3),rnd=new Float32Array(N);
 for(var i=0;i<N;i++){var y=1-(i/(N-1))*2,r=Math.sqrt(Math.max(0,1-y*y)),th=2.399963*i;
  pos[i*3]=Math.cos(th)*r;pos[i*3+1]=y;pos[i*3+2]=Math.sin(th)*r;rnd[i]=Math.random();}
 var geo=new THREE.BufferGeometry();
 geo.setAttribute('position',new THREE.BufferAttribute(pos,3));
 geo.setAttribute('aRand',new THREE.BufferAttribute(rnd,1));
 function mat(bloom){return new THREE.ShaderMaterial({vertexShader:VERT,fragmentShader:FRAG,
  uniforms:{uT:{value:0},uAmp:{value:0.22},uSpeed:{value:0.45},uRing:{value:0},uSize:{value:size/340*(bloom?0.10:0.045)},uBloom:{value:bloom}},
  transparent:true,depthWrite:false,blending:THREE.AdditiveBlending});}
 var group=new THREE.Group();group.rotation.x=0.35;scene.add(group);
 var glow=new THREE.Points(geo,mat(1));group.add(glow);
 var core=new THREE.Points(geo,mat(0));group.add(core);
 var ry=0,rx=0.35,try_=0,trx=0.35,drag=null;
 el.addEventListener('pointerdown',function(e){drag={x:e.clientX,y:e.clientY}});
 addEventListener('pointermove',function(e){if(!drag)return;try_+=(e.clientX-drag.x)*0.006;trx=Math.max(-1.2,Math.min(1.2,trx+(e.clientY-drag.y)*0.005));drag={x:e.clientX,y:e.clientY}});
 addEventListener('pointerup',function(){drag=null});
 var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
 var amp=0.22,spd=0.45,tAmp=0.22,tSpd=0.45,ring=0,ringT=0,t0=performance.now(),last=0;
 this.set=function(w){this.work=w;tAmp=w?0.42:0.22;tSpd=w?1.15:0.45};
 function frame(ts){requestAnimationFrame(frame);if(document.hidden||ts-last<30)return;var dt=Math.min(0.05,(ts-last)/1000);last=ts;
  var t=(ts-t0)/1000;
  amp+=(tAmp-amp)*dt*2;spd+=(tSpd-spd)*dt*2;
  if(!reduce){var cyc=t%16;if(cyc>11&&cyc<13.5)ringT=1;else ringT=0;}
  ring+=(ringT-ring)*dt*1.6;
  if(!drag){try_+=dt*(0.12+amp*0.25)}
  ry+=(try_-ry)*Math.min(1,dt*6);rx+=(trx-rx)*Math.min(1,dt*6);
  group.rotation.y=ry;group.rotation.x=rx+(ring*0.5);
  [core,glow].forEach(function(p){p.material.uniforms.uT.value=t;p.material.uniforms.uAmp.value=amp;p.material.uniforms.uSpeed.value=spd;p.material.uniforms.uRing.value=ring;});
  renderer.render(scene,cam);}
 requestAnimationFrame(frame);}
function poll(o,base){function f(){fetch((base||'')+'roster_state.json?t='+Date.now()).then(function(r){return r.json()}).then(function(j){var a=0;for(var k in j.roles||{})if(j.roles[k].state==='active')a++;o.set(a>0);if(o.label)o.label.textContent=a>0?('working: '+a+' role'+(a>1?'s':'')):'idle, all roles waiting';o.n=a}).catch(function(){o.set(false);if(o.label)o.label.textContent='no data'})}f();setInterval(f,10000)}
window.SPXOrb={mount:function(el,opt){var o=new Orb(el,opt||{});if(opt&&opt.label)o.label=opt.label;poll(o,opt&&opt.base);return o}};
})();
