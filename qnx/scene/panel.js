const $=id=>document.getElementById(id);
const icon=id=>'<svg aria-hidden="true"><use href="#'+id+'"/></svg>';
const fmt=n=>n.toLocaleString('es-MX',{maximumFractionDigits:1,minimumFractionDigits:1});
const cases=[
  {title:'Honda Civic FK2',part:'Distribución y válvulas',zone:'guide',info:'El taller sustituyó el kit de distribución, el árbol de levas y ocho válvulas. Cambiaron las RPM. No se puede aislar una pieza.',source:'Pico e Interworld',link:'https://www.interworldna.com/pico/Auto/honda_rattle_idle.php'},
  {title:'TestingAutos',part:'Rodamiento trasero',zone:'rear',info:'El editor reportó un cambio de rodamiento trasero sin precisar el lado.',source:'TestingAutos',link:'https://www.youtube.com/watch?v=SdskUMHc7wQ'},
  {title:'Audi A4 B8',part:'Rodamiento delantero derecho',zone:'frontRight',info:'El propietario reportó cambiar este rodamiento. Las condiciones de carretera variaron.',source:'Arnee Teaches Tech',link:'https://www.youtube.com/watch?v=9n0q44GNlSs'}
];
const parts={
  belt:['Banda de accesorios','belt','Comparar el ruido de la banda con el de las poleas.'],
  rod:['Cojinete de biela','rod','Pedir al taller que localice el golpeteo y compruebe la lubricación.'],
  injector:['Inyector','inject','Comparar el funcionamiento de los inyectores.'],
  pulley:['Polea del alternador','pulley','Distinguir el ruido del alternador del tensor de la banda.'],
  pump:['Bomba de agua','pump','Revisar si hay fugas y comprobar el origen del ruido cerca de la bomba.'],
  timing:['Distribución','guide','Revisar la guía, el recorrido del tensor y la sincronización.'],
  exhaust:['Fuga de escape','exhaust','Comprobar la estanqueidad del escape en el taller.'],
  normal:['Motor de referencia','','La similitud con un motor de referencia no descarta daños.'],
  knock:['Golpeteo','','El patrón no identifica una pieza. Hace falta localizar la vibración.']
};
const shots=clips.map(pair=>({pair}));
let index=0,side=0,view='library',sound,url,frame,car,revealed=false,engine,loading=false;
const activeShot=()=>shots[index];
const sample=()=>activeShot().pair[side];
const name=i=>i===3?'Mi audio':'Caso 0'+(i+1);
const pcm=b64=>new Int16Array(unpack(b64).buffer);
const norm=x=>Float32Array.from(x,v=>v/32768);
function predict(before){
  const values=norm(pcm(before));
  return matchSound(bank,segments(values));
}
function measure(b64){
  engine??=new WebAssembly.Instance(new WebAssembly.Module(unpack('WASM_BASE64'))).exports;
  const v=analyze({clip:{rate:16000,tenths:40,motion:[],pcm16le:b64},rpm:0,mode:0},engine);
  const bins=v.trace.slice(8,808);
  return {bins,peak:Math.round(100*Math.max(...bins)/255),rms:v.db,tone:v.tone,count:v.count};
}
function metrics(s,k){s.values??=[];return s.values[k]??=measure(s.pair[k])}
function mark(key='',report=false){
  car?.mark(key,report);
  $('location').hidden=!key||!car;
  const label=report?'Reporte':activeShot().selected?'Exploración':'Hipótesis';
  $('location').textContent=label+' · '+$('piece').textContent+' ↓';
  $('zoom').hidden=!car||!key||key==='rear';
  $('zoom').textContent='Acercar';
}
function progress(t){
  const x=100*t/4;
  $('needle').style.left=x+'%';
  $('stamp').style.left='clamp(0px, calc('+x+'% - 20px), calc(100% - 48px))';
  $('stamp').textContent=fmt(t)+' s';
}
function stop(){
  cancelAnimationFrame(frame);
  if(sound){sound.pause();sound.removeAttribute('src');sound.load();URL.revokeObjectURL(url);sound=null}
  document.querySelectorAll('.listen').forEach(b=>{
    b.setAttribute('aria-label','Escuchar toma');
    b.querySelector('use').setAttribute('href','#play');
    if(b.querySelector('span'))b.querySelector('span').textContent='Oír';
  });
  progress(0);
}
function notice(msg=''){$('status').textContent=msg;$('status').hidden=!msg}
function play(){
  if(sound){stop();return}
  notice();
  url=URL.createObjectURL(wav(16000,unpack(sample())));
  const track=sound=new Audio(url);
  track.onended=()=>{if(track===sound)stop()};
  track.play().catch(()=>{if(track===sound){stop();notice('No se pudo iniciar la reproducción.')}});
  document.querySelectorAll('.listen').forEach(b=>{
    b.setAttribute('aria-label','Detener audio');b.querySelector('use').setAttribute('href','#pause');
    if(b.querySelector('span'))b.querySelector('span').textContent='Parar';
  });
  function tick(){if(sound===track){progress(track.currentTime);frame=requestAnimationFrame(tick)}}
  tick();
}
function draw(m){
  const ctx=$('signal').getContext('2d');
  ctx.clearRect(0,0,680,180);
  const levels=Array.from({length:136},(_,i)=>Math.max(...m.bins.slice(Math.floor(i*800/136),Math.floor((i+1)*800/136))));
  const highest=Math.max(1,...levels);
  ctx.strokeStyle='#ffffff33';ctx.setLineDash([3,6]);
  for(const y of [35,96,158]){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(680,y);ctx.stroke()}
  levels.forEach((v,i)=>{
    const h=Math.max(1,v/highest*58);
    ctx.fillStyle=v===highest?'#ceff19':'#eef3eda6';ctx.fillRect(i*5,96-h,3,2*h);
  });
  $('peak').textContent=m.peak;
  $('freq').textContent=m.tone?.hz??'—';$('gain').textContent=m.tone?fmt(m.tone.db):'—';
  $('rms').textContent=m.rms===null?'—':fmt(m.rms);
  $('hits').textContent=m.count;
  $('meter').style.setProperty('--rms',Math.max(0,100+(m.rms??-60)*100/60)+'%');
  $('bars').replaceChildren();
  for(let j=0;j<16;j++){
    const elt=document.createElement('i'),v=Math.max(...m.bins.slice(50*j,50*j+50));
    elt.style.setProperty('--h',Math.max(10,100*v/highest)+'%');
    elt.classList.toggle('hot',v===highest);$('bars').append(elt);
  }
}
function cards(){
  const library=view==='library',pred=activeShot().pred;
  $('library').setAttribute('aria-pressed',library);
  $('predictions').setAttribute('aria-pressed',!library);
  $('predictions').disabled=!pred?.rank.length;
  $('cards').replaceChildren();
  const items=library?shots.slice(0,3):pred.rank;
  items.forEach((item,i)=>{
    const c=document.createElement('button');
    c.className='card';
    const data=library?metrics(item,0):null;
    const pct=library?data.peak:100*item.votes/3;
    const title=library?name(i):parts[item.key][0];
    const subtitle=library?'Grabación real · 4 s':'Referencia 0'+(i+1);
    const tags=library?[(data.tone?.hz??'—')+' Hz',fmt(data.rms)+' dBFS','Mono']:['Distancia '+item.distance.toFixed(2),'Solo audio'];
    const label=library?(item.pred?'Análisis listo':'Elegir toma'):(parts[item.key][1]?'Explorar en 3D':'Ver referencia');
    c.setAttribute('aria-pressed',library?index===i:item.key===activeShot().selected&&!revealed);
    c.innerHTML='<span class="name">'+icon(library?'wave':'layers')+'<span><strong>'+title+'</strong><small>'+subtitle+'</small></span></span><span class="tags">'+tags.map(t=>'<span>'+t+'</span>').join('')+'</span><span class="caption">'+label+' ↗</span><span class="ring" style="--pct:'+pct+'%"><b>'+(library?data.peak+'%':item.votes+'/3')+'</b><small>'+(library?'Pico':'Ventanas')+'</small></span>';
    c.onclick=()=>{if(library)choose(i);else{activeShot().selected=item.key;revealed=false;readout();cards()}
      showCar();};
    $('cards').append(c);
  });
  $('legend').textContent=library?'Los anillos indican el pico digital, no la probabilidad de falla.':'Los anillos cuentan las ventanas que eligieron esa categoría. Menor distancia indica más similitud.';
}
function showCar(){
  if(view==='predictions'&&$('location').hidden)$('readout').focus();
  else (car?$('model'):$('signal')).scrollIntoView({block:'center'});
}
$('location').onclick=()=>$('readout').focus();
function readout(){
  const entry=activeShot(),pred=entry.pred;
  $('readout').hidden=!pred;
  if(!pred){mark();return}
  const part=parts[entry.selected||pred.pick];
  const ref=cases[index];
  $('report').hidden=!ref;$('credit').hidden=!revealed;
  $('report').textContent=revealed?'Volver a la predicción':'Ver qué repararon ↗';
  if(revealed){
    $('kind').textContent='REPORTE DE LA FUENTE · '+ref.title;
    $('piece').textContent=ref.part;$('why').textContent=ref.info;
    $('check').textContent='Ubicación del reporte. La predicción original se conserva.';
    $('credit').textContent=ref.source+' ↗';$('credit').href=ref.link;mark(ref.zone,true);
  }else{
    $('kind').textContent=entry.selected?'REFERENCIA EXPLORADA · SIN DIAGNÓSTICO':'PREDICCIÓN REGISTRADA · SOLO ANTES';
    $('piece').textContent=part?part[0]:'Sin coincidencia suficiente';
    $('why').textContent=!pred.rank.length?'Señal débil o saturada. Prueba otra toma.':entry.selected?'Elegiste una referencia para verla en el coche.':pred.pick?'Las tres ventanas coinciden. Es una hipótesis experimental.':'Las referencias no se separan lo suficiente. Puedes explorarlas en el coche.';
    $('check').textContent=part?part[2]:'No se puede localizar una pieza. El catálogo aún no incluye rodamientos de rueda ni taqués.';
    mark(part?.[1]);
  }
}
function refresh(){
  const entry=activeShot();
  $('pick').value=index;$('position').textContent=index===3?'—':'0'+(index+1);
  $('source').textContent=side?'Después de reparar':'Toma original';
  $('before').setAttribute('aria-pressed',side===0);
  $('after').setAttribute('aria-pressed',side===1);
  $('after').disabled=!entry.pred||!entry.pair[1];
  $('after').innerHTML=($('after').disabled?icon('lock'):'')+'Después';
  $('run').innerHTML=(entry.pred?'Ver predicción original':'Analizar solo el antes')+icon('arrow');
  draw(metrics(entry,side));readout();cards();
}
function choose(i){
  stop();notice();index=i;side=0;view='library';revealed=false;activeShot().selected=null;refresh();
}
$('run').onclick=()=>{
  const entry=activeShot();
  entry.pred??=predict(entry.pair[0]);
  entry.selected=null;revealed=false;view=entry.pred.rank.length?'predictions':'library';
  refresh();
  $('readout').scrollIntoView({block:'nearest'});
};
$('before').onclick=()=>{stop();side=0;refresh()};
$('after').onclick=()=>{stop();side=1;refresh();play()};
$('report').onclick=()=>{revealed=!revealed;activeShot().selected=null;readout();cards();showCar()};
$('library').onclick=()=>{view='library';cards()};
$('predictions').onclick=()=>{view='predictions';cards()};
$('prev').onclick=()=>choose((index+2)%3);
$('next').onclick=()=>choose(index===3?0:(index+1)%3);
function options(){$('pick').replaceChildren(...shots.map((_,i)=>new Option(name(i),i)))}
$('pick').onchange=()=>choose(+$('pick').value);
document.querySelectorAll('.listen').forEach(b=>b.onclick=play);
$('upload').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';
  if(!file||loading)return;
  loading=true;$('upload').disabled=true;stop();
  try{
    if(file.size>12000000)throw Error('Elige un archivo de hasta 12 MB.');
    const data=await new OfflineAudioContext(1,1,16000).decodeAudioData(await file.arrayBuffer());
    if(data.length<64000)throw Error('Se necesitan al menos cuatro segundos.');
    const mono=new Float32Array(64000);
    for(let i=0;i<data.numberOfChannels;i++){
      const channel=data.getChannelData(i);
      for(let j=0;j<mono.length;j++)mono[j]+=channel[j]/data.numberOfChannels;
    }
    const x=Int16Array.from(mono,s=>Math.max(-32768,Math.min(32767,Math.round(s*32768))));
    const bytes=new Uint8Array(x.buffer);let raw='';
    for(let k=0;k<bytes.length;k+=4096)raw+=String.fromCharCode(...bytes.subarray(k,k+4096));
    shots[3]={pair:[btoa(raw)]};options();choose(3);
  }catch(err){notice(err.name==='Error'?err.message:'No se pudo decodificar el audio. Prueba un WAV.');$('status').scrollIntoView({block:'nearest'})}
  finally{loading=false;$('upload').disabled=false}
};
function explain(template){
  $('copy').replaceChildren($(template).content.cloneNode(true));$('modal').showModal();
}
$('results').onclick=()=>explain('evaluation');
for(const id of ['help','info','sources'])$(id).onclick=()=>explain('method');
window.addEventListener('pagehide',stop);
try{car=window.createCar($('model'))}catch{$('fallback').hidden=true}
if(!car){$('tools').hidden=true;$('model').hidden=true;$('fallback').hidden=false}
$('home').onclick=()=>{car.reset();$('zoom').textContent='Acercar'};
$('shell').onclick=()=>{const active=car.shell();$('shell').setAttribute('aria-pressed',!active);$('shell').setAttribute('aria-label',active?'Quitar carrocería':'Mostrar carrocería')};
$('zoom').onclick=()=>{car.zoom();$('zoom').textContent=$('zoom').textContent==='Acercar'?'Alejar':'Acercar'};
options();choose(0);
