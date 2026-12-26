// Shows speaker.bin (made by model.py): one mesh per group and colour. Model units are mm, front of the speaker is -y.
(function(){
var box=document.getElementById('view'),msg=document.getElementById('viewmsg'),$=function(i){return document.getElementById(i)};
function fail(t){msg.textContent=t;msg.hidden=false}
if(!window.THREE){fail('The 3D library did not load.');return}
var R;try{R=new THREE.WebGLRenderer({antialias:true,alpha:true})}catch(e){fail('This browser cannot show 3D. The pictures below show the same model.');return}
R.setPixelRatio(Math.min(devicePixelRatio||1,2));R.outputEncoding=THREE.sRGBEncoding;R.localClippingEnabled=true;box.insertBefore(R.domElement,msg);
var S=new THREE.Scene(),C=new THREE.PerspectiveCamera(32,1.6,5,3000);C.up.set(0,0,1);
var O=new THREE.OrbitControls(C,R.domElement);O.enableDamping=false;O.minDistance=60;O.maxDistance=1400;
S.add(new THREE.HemisphereLight(0xffffff,0x9aa0aa,.95));
[[-500,-700,800,.8],[700,200,500,.45],[0,800,300,.35],[100,-100,-800,.4]].forEach(function(a){var l=new THREE.DirectionalLight(0xffffff,a[3]);l.position.set(a[0],a[1],a[2]);S.add(l)});
// how far each group moves when taken apart: x, y, z in mm
var far={knob:[0,0,150],shell:[0,0,95],board:[0,0,48],board_screws:[0,0,62],roof:[0,0,22],roof_screws:[0,0,34],gland:[0,0,14],cables:[0,0,48],plate_side:[-40,0,95],plate_rear:[0,40,95],plate_screws:[0,0,95],drivers:[0,-70,95],driver_screws:[0,-95,95],grille:[0,-125,95],pack:[0,0,-75],hatch:[0,0,-105],hatch_screws:[0,0,-125],woofer_screws:[0,0,-60],shell_screws:[0,0,-60],feet:[0,0,-30]};
var skin=['shell','plate_side','plate_rear','plate_screws','grille','knob','drivers','driver_screws','shell_screws'],only=['board'];
var G={},cut=new THREE.Plane(new THREE.Vector3(-1,0,0),90),mode='all',due=false;
function draw(){if(due)return;due=true;requestAnimationFrame(function(){due=false;R.render(S,C)})}
function size(){var w=box.clientWidth,h=Math.max(320,Math.min(w*.6,660));R.setSize(w,h);C.aspect=w/h;C.updateProjectionMatrix();draw()}
function apart(){var u=+$('sa').value/100;for(var k in G){var f=far[k]||[0,0,0];G[k].position.set(f[0]*u,f[1]*u,f[2]*u)}$('oa').textContent=Math.round(u*100)+' %';draw()}
function section(){var v=+$('sc').value;cut.constant=v>=85?1e4:v;$('oc').textContent=v>=85?'off':v+' mm';draw()}
function show(m){mode=m;for(var k in G)G[k].visible=m==='all'||(m==='open'?skin.indexOf(k)<0:only.indexOf(k)>=0);document.querySelectorAll('[data-show]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.show===m)});draw()}
var V={front:[[-215,-290,190],[0,74,36]],apart:[[-330,-440,270],[0,50,50]],cut:[[330,-190,190],[0,76,36]],rear:[[215,430,185],[0,80,36]],under:[[-140,-170,-320],[0,80,38]],top:[[-40,-10,420],[0,78,60]],board:[[0,-50,250],[-12,92,62]]};
function look(n){var v=V[n],k=C.aspect<1.3?1.3/C.aspect:1;C.position.set(v[1][0]+(v[0][0]-v[1][0])*k,v[1][1]+(v[0][1]-v[1][1])*k,v[1][2]+(v[0][2]-v[1][2])*k);O.target.fromArray(v[1]);O.update();draw()}
O.addEventListener('change',draw);window.addEventListener('resize',size);
var u0=0,c0=85;$('sa').addEventListener('input',function(){if(!u0&&+this.value)look('apart');u0=+this.value;apart()});$('sc').addEventListener('input',function(){if(c0>=85&&+this.value<85)look('cut');c0=+this.value;section()});
document.querySelectorAll('[data-show]').forEach(function(b){b.onclick=function(){show(b.dataset.show);look(b.dataset.look)}});
document.querySelectorAll('[data-turn]').forEach(function(b){b.onclick=function(){look(b.dataset.turn)}});
$('home').onclick=function(){u0=0;c0=85;$('sa').value=0;$('sc').value=85;apart();section();show('all');look('front')};
fetch('speaker.bin').then(function(r){if(!r.ok)throw 0;return r.arrayBuffer()}).then(function(b){
 var n=new DataView(b).getUint32(0,true),h=JSON.parse(new TextDecoder().decode(new Uint8Array(b,4,n))),o=4+n;
 h.forEach(function(p){var s=o+p.o,pb=p.v*6,pp=pb+(-pb&3),nb=p.v*3,np=nb+(-nb&3),g=new THREE.BufferGeometry(),q=new Int16Array(b.slice(s,s+pb)),f=new Float32Array(nb),z=new Int8Array(b,s+pp,nb),m=new Float32Array(nb);
  for(var i=0;i<nb;i++){f[i]=q[i]/50;m[i]=z[i]/100}
  g.setAttribute('position',new THREE.BufferAttribute(f,3));g.setAttribute('normal',new THREE.BufferAttribute(m,3));g.setIndex(new THREE.BufferAttribute(new Uint32Array(b.slice(s+pp+np,s+pp+np+p.i*12)),1));
  if(!G[p.g]){G[p.g]=new THREE.Group();S.add(G[p.g])}
  G[p.g].add(new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:new THREE.Color(p.c[0],p.c[1],p.c[2]).convertSRGBToLinear(),roughness:.65,metalness:.05,side:THREE.DoubleSide,transparent:p.a<1,opacity:p.a,clippingPlanes:[cut]})))});
 msg.hidden=true;box.dataset.ready='1';apart();section();show('all');look('front')}).catch(function(){fail('The 3D model did not load. The pictures below show the same model.')});
size();look('front');
})();
