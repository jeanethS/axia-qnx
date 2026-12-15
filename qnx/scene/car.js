import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
window.createCar = function(canvas){
  const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true});
  renderer.setPixelRatio(Math.min(2,devicePixelRatio));
  const scene=new T.Scene(), camera=new T.OrthographicCamera(-3,3,3,-3,.1,50);
  scene.add(new T.HemisphereLight(0xf4faff,0x81919f,1.8));
  for(const [x,y,z,k] of [[-3,6,4,2.5],[3,3,-5,2.4]]){
    const light=new T.DirectionalLight(0xfffdf8,k);light.position.set(x,y,z);scene.add(light);
  }
  const dark=0x263441, metal=0x848d7d,bright=0xc6d1b1, rubber=0x18212a,steel=0x67735c;
  const body=new T.Group(); scene.add(body);
  const markers={},active=new T.MeshStandardMaterial({color:0xff6a1d,emissive:0xef4105,emissiveIntensity:.68,roughness:.45,depthTest:false});
  function make(g,color,x,y,z,zone){
    const mat=color.isMaterial?color:new T.MeshStandardMaterial({color,metalness:.24,roughness:.52});
    const obj=new T.Mesh(g,mat);
    obj.position.set(x,y,z);scene.add(obj);
    if(zone) (markers[zone]??=[]).push({obj,mat});
    return obj;
  }
  function box(x,y,z,w,h,d,col,zone,r=.022){
    return make(new RoundedBoxGeometry(w,h,d,1,r),col,x,y,z,zone);
  }
  function rod(a,b,r,c,zone,n=24){
    const p=new T.Vector3(...a),q=new T.Vector3(...b),mid=p.clone().lerp(q,.5);
    const m=make(new T.CylinderGeometry(r,r,p.distanceTo(q),n),c,...mid.toArray(),zone);
    m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),q.sub(p).normalize());return m;
  }
  const shaft=(x,y,z,l,r,c,zone)=>rod([x,y,z-l/2],[x,y,z+l/2],r,c,zone,48);
  function wire(points,c,r=.009,parent=scene,zone){
    const curve=new T.CatmullRomCurve3(points.map(v=>new T.Vector3(...v)));
    const obj=make(new T.TubeGeometry(curve,Math.max(points.length*2,24),r,7,false),c,0,0,0,zone);parent.add(obj);
  }
  const axle=1.36;
  for(const side of [-1,1]){
    const z=side*.79;
    box(0,.29,side*.53,3.6,.135,.115,steel);
    box(.06,.34,side*.69,2.07,.095,.075,metal);
    for(const x of [-axle,axle]){
      const y=.355;
      const tire=make(new T.TorusGeometry(.285,.07,18,64),rubber,x,y,z);
      tire.scale.z=1.67;
      for(let i=-2;i<=2;i++)make(new T.TorusGeometry(.346-.004*i*i,.008,8,64),dark,x,y,z+.038*i);
      for(let s of [-1,1])make(new T.TorusGeometry(.233,.014,8,48),bright,x,y,z+s*.103);
      shaft(x,y,z,.14,.232,dark);
      shaft(x,y,z+side*.074,.014,.185,metal);
      shaft(x,y,z+side*.105,.035,.059,bright,x>0?'rear':side<0?'frontRight':'frontLeft');
      shaft(x,y,z+side*.127,.016,.039,steel);
      for(let j=0;j<10;j++){
        const a=2*Math.PI*j/10;
        const sp=box(x+Math.cos(a)*.134,y+Math.sin(a)*.134,z+side*.101,.2,.027,.027,bright);
        sp.rotation.z=a+.15;
      }
      box(x+.14,y+.04,z+side*.078,.075,.15,.036,steel);
      rod([x,y,z*.62],[x,.84,z*.73],.045,metal);
      wire(Array.from({length:100},(_,i)=>[x+.082*Math.cos(i*.38),.53+i*.003,z*.73+.082*Math.sin(i*.38)]),dark,.014);
      shaft(x,.325,z*.6,.55,.035,steel);
      for(const d of [-1,1])rod([x,.26,z*.9],[x+d*.29,.23,z*.49],.035,metal);
    }
  }
  for(const x of [-1.82,-1.01,.24,1.36,1.82])box(x,.29,0,.1,.105,1.13,steel);
  box(.08,.29,0,1.78,.062,.95,metal);
  box(1.41,.37,0,.55,.2,.76,steel);
  wire([[-1.34,.5,.25],[-1.02,.2,.19],[0,.185,.19],[1.14,.19,.13],[1.73,.19,.38],[2.18,.21,.38]],bright,.045,scene,'exhaust');
  box(1.79,.2,.37,.45,.16,.32,metal);
  // Steering linkage, front half shafts and column.
  shaft(-1.06,.415,0,1.33,.036,bright,'rack');
  shaft(-1.06,.415,0,.74,.074,metal,'rack');
  for(const s of [-1,1]){
    rod([-1.06,.415,.54*s],[-1.35,.35,.74*s],.024,metal,'rack');
    for(let i=0;i<6;i++)shaft(-1.06,.415,(.38+i*.026)*s,.021,.064-i*.003,rubber,'rack');
  }
  rod([-1.06,.415,.27],[-.38,.93,.36],.036,metal);
  const wheel=make(new T.TorusGeometry(.17,.018,10,40),dark,-.38,.93,.36);wheel.rotation.y=1.57;wheel.rotation.x=-.85;
  for(let j=0;j<3;j++)rod([-.38,.93,.36],[-.38-.122*Math.cos(2.094*j),.93+.107*Math.cos(2.094*j),.36+.16*Math.sin(2.094*j)],.015,steel);
  shaft(-1.36,.34,.42,.55,.043,steel,'shaft');shaft(-1.36,.34,.48,.09,.082,bright,'shaft');
  // Simplified engine assembly.
  box(-1.43,.52,0,.49,.37,.69,steel);
  box(-1.45,.754,0,.52,.125,.72,metal);
  box(-1.46,.831,0,.45,.075,.66,dark);
  box(-1.89,.535,0,.078,.4,1.02,steel);
  for(let i=0;i<22;i++)box(-1.935,.535,-.46+.043*i,.015,.33,.01,metal);
  for(let i=0;i<4;i++){
    const z=-.24+i*.16;
    wire([[-1.39,.85,z],[-1.26,.86,z],[-1.16,.68,z],[-1.21,.59,z]],bright,.039);
    box(-1.55,.875,z,.15,.043,.082,metal,'rocker');
    rod([-1.65,.726,z],[-1.67,.85,z],.03,steel,'inject');
    rod([-1.465,.42,z],[-1.465,.66,z],.034,metal);
    shaft(-1.465,.45,z,.078,.071,bright,'rod');
    rod([-1.465,.64,z],[-1.465,.7,z],.066,bright);
    make(new T.TorusGeometry(.068,.009,8,32),steel,-1.465,.68,z,'piston').rotation.x=Math.PI/2;
  }
  shaft(-1.46,.49,.388,.085,.112,metal);
  shaft(-1.69,.63,.395,.097,.089,steel,'pump');
  shaft(-1.69,.63,.445,.02,.044,bright,'pump');
  for(const x of [-1.53,-1.32])shaft(x,.753,.384,.045,.074,steel);
  wire([[-1.59,.75,.42],[-1.57,.84,.42],[-1.29,.82,.42],[-1.27,.73,.42],[-1.42,.45,.42],[-1.52,.43,.42],[-1.59,.75,.42]],rubber,.022,scene,'guide');
  wire([[-1.545,.48,.42],[-1.588,.625,.42],[-1.59,.75,.42]],metal,.034,scene,'guide');
  rod([-1.73,.74,-.25],[-1.73,.86,-.25],.058,metal,'turbo');
  box(-1.73,.845,-.18,.07,.065,.095,dark,'turbo');
  shaft(-1.35,.67,.51,.052,.08,bright,'pulley');
  wire([[-1.41,.42,.51],[-1.27,.66,.51],[-1.36,.75,.51],[-1.74,.70,.51],[-1.76,.57,.51],[-1.49,.39,.51],[-1.41,.42,.51]],rubber,.016,scene,'belt');
  // Cross-sections along the vehicle form a translucent shell.
  const profile=[[-2.16,.77,.585],[-2.05,.875,.748],[-1.7,.916,.868],[-.91,.908,.966],[-.26,.867,1.422],[.06,.858,1.476],[.75,.866,1.455],[1.16,.883,1.31],[1.63,.903,1.008],[2.01,.862,.888],[2.105,.8,.72]];
  const contours=profile.map(([x,w,y])=>{
    const half=[[0,y+.033],[w*.65,y],[w*.795,y-.055],[w*.975,Math.min(y-.11,.898)],[w,Math.min(y-.19,.706)],[w*.95,.245]];
    return [...half.slice(1).reverse().map(([z,h])=>[x,h,-z]),...half.map(([z,h])=>[x,h,z])];
  });
  const clear=new T.MeshBasicMaterial({color:0xcdeaa0,transparent:true,opacity:.17,side:T.DoubleSide,depthWrite:false});
  const glass=new T.MeshBasicMaterial({color:0x3b5215,transparent:true,opacity:.29,side:T.DoubleSide,depthWrite:false});
  const trim=new T.MeshBasicMaterial({color:0xe1f3b0,transparent:true,opacity:.74,depthWrite:false});
  for(let i=1;i<contours.length;i++){
    for(let j=0;j<10;j++){
      const a=contours[i-1],b=contours[i];
      const g=new T.BufferGeometry().setFromPoints([a[j],a[j+1],b[j+1],b[j]].map(v=>new T.Vector3(...v)));
      g.setIndex([0,1,2,0,2,3]);
      body.add(new T.Mesh(g,i>=4&&i<=8&&((i===4||i===8)?j>1&&j<8:j===2||j===7)?glass:clear));
    }
  }
  for(const j of [0,2,3,7,8,10])wire(contours.map(row=>row[j]),trim,.007,body);
  for(const i of [0,3,4,6,8,10])wire(contours[i].slice(i===0||i===10?0:2,i===0||i===10?11:9),trim,.007,body);
  for(const side of [-1,1]){
    for(const x of [-axle,axle])wire(Array.from({length:21},(_,i)=>[x-.405*Math.cos(i*Math.PI/20),.305+.456*Math.sin(i*Math.PI/20),side*.92]),trim,.012,body);
    wire([[.39,.25,.889*side],[.4,.84,.889*side],[.36,1.4,.69*side]],trim,.012,body);
    wire([[-2.16,.56,.45*side],[-2.113,.64,.741*side],[-1.92,.703,.884*side]],bright,.038,body);
    wire([[2.1,.65,.39*side],[2.1,.659,.75*side],[1.95,.69,.86*side]],steel,.032,body);
    body.add(rod([-.55,.94,side*.85],[-.62,.99,side*.99],.018,steel));
    body.add(box(-.62,1,side*.986,.18,.083,.137,metal));
  }
  body.add(box(-2.07,.405,0,.17,.305,1.493,glass));
  for(const y of [.255,.54])wire([[-2.01,y,-.865],[-2.15,y,-.73],[-2.166,y,0],[-2.15,y,.73],[-2.01,y,.865]],trim,.017,body);
  for(let i=0;i<4;i++)body.add(box(-2.16,.325+i*.059,0,.027,.025,.833,steel));
  const shade=document.createElement('canvas');shade.width=shade.height=256;
  const ctx=shade.getContext('2d'), gradient=ctx.createRadialGradient(128,128,0,128,128,128);
  gradient.addColorStop(0,'#293b5090');gradient.addColorStop(.65,'#34495048');gradient.addColorStop(1,'#34495000');
  ctx.fillStyle=gradient;ctx.fillRect(0,0,256,256);
  const shadow=make(new T.PlaneGeometry(6.1,3.2),new T.MeshBasicMaterial({map:new T.CanvasTexture(shade),transparent:true,depthWrite:false}),0,-.018,0);
  shadow.rotation.x=-Math.PI/2;
  for (const side of [-1,1]) {
    const z=.406*side;
    for (const x of [.025,.91]) {
      box(x,.51,z,.46,.146,.54,0x677354,null,.07);
      box(x+.21,.775,z,.128,.57,.54,0x46533a,null,.06).rotation.z=-.16;
      box(x+.256,1.122,z,.15,.19,.32,0x3c4732,null,.055);
      for(const offset of [-.09,.09])rod([x+.25,1,z+offset],[x+.25,1.13,z+offset],.012,bright);
      for(const d of [-1,1])box(x+.12,.8,z+.24*d,.14,.46,.08,0x59644a,null,.035).rotation.z=-.14;
    }
  }
  box(-.62,.77,0,.24,.18,1.47,0x515c40,null,.06);
  box(.12,.51,0,1.12,.19,.165,metal);
  const pin=new T.MeshBasicMaterial({color:0xfa6816,transparent:true,opacity:.86,depthTest:false});
  const targets=[
    ['inject',-1.65,.81,0],['rod',-1.46,.45,0],['pump',-1.69,.63,.42],
    ['belt',-1.55,.56,.51],['pulley',-1.35,.67,.52],['exhaust',.33,.17,.21],
    ['guide',-1.5,.69,.42],['rear',axle,.355,.89],['rear',axle,.355,-.89],
    ['frontRight',-axle,.355,-.89],['frontLeft',-axle,.355,.89]
  ].map(([id,x,y,z])=>{
    const ring=make(new T.TorusGeometry(.16,.019,8,44),pin,x,y,z);
    ring.renderOrder=6;
    return {id,ring};
  });
  const center=new T.Vector3(0,.64,0);
  let angle,pitch,drag,focus=false,zone='';
  function draw(){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!w||!h)return;
    const size=focus?Math.max(1.45,1.24*w/h):Math.max(5.28,(2.9+1.42*Math.abs(Math.sin(angle)))*w/h);
    camera.left=-size/2;camera.right=size/2;camera.top=size*h/(2*w);camera.bottom=-camera.top;
    camera.position.set(Math.sin(angle)*Math.cos(pitch),Math.sin(pitch),Math.cos(angle)*Math.cos(pitch)).multiplyScalar(9).add(center);
    camera.lookAt(center);camera.updateProjectionMatrix();
    for(const {ring} of targets) ring.quaternion.copy(camera.quaternion);
    renderer.render(scene,camera);
  }
  function pose(){
    angle=zone==='frontRight'?-2.65:-.76;
    if(zone==='wheels'||zone==='rear')angle=-.16;
    pitch=zone==='wheels'||zone==='rear'?1.40:.73;
    const point=targets.find(t=>t.ring.visible);
    if(focus&&point)center.copy(point.ring.position);
    else center.set(0,.64,0);
    draw();
  }
  function mark(key,reported=false){
    zone=key;focus=false;
    const selected=id=>key===id || (key==='wheels'&&['rear','frontRight','frontLeft'].includes(id));
    pin.color.setHex(reported?0x008376:0xd1ff15);
    active.color.copy(pin.color);active.emissive.copy(pin.color);
    for(const [id,list] of Object.entries(markers))for(const {obj,mat} of list){
      obj.material=selected(id)?active:mat;obj.renderOrder=selected(id)?4:0;
    }
    for(const {id,ring} of targets) ring.visible=selected(id);
    pose();
  }
  function rotate(x,y){angle+=x;pitch=T.MathUtils.clamp(pitch+y,-.25,1.567);draw()}
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY]};
  canvas.onpointermove=e=>{if(drag){rotate((drag[0]-e.clientX)*.01,(e.clientY-drag[1])*.01);drag=[e.clientX,e.clientY]}};
  canvas.onlostpointercapture=()=>drag=null;
  canvas.onkeydown=e=>{
    const delta={ArrowUp:[0,.12],ArrowDown:[0,-.12],ArrowLeft:[.18,0],ArrowRight:[-.18,0]}[e.key];
    if(delta){e.preventDefault();rotate(...delta)}
  };
  new ResizeObserver(()=>{renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);draw()}).observe(canvas);
  return {mark,reset(){focus=false;pose()},zoom(){focus=!focus;pose()},shell(){body.visible=!body.visible;draw();return body.visible}};
};
