let car,clue;
const report=document.querySelector('details');
if(clips) el('method').textContent='Seis fragmentos reales de 4 s. El motor acústico y el clasificador procesan los fragmentos aquí. La pista combina el síntoma descrito con esos cambios. No es un diagnóstico.';
try{car=window.createCar?.(el('model'))}catch{car=null}
if(!car){
  for(const id of ['model','gesture','controls']) el(id).hidden=true;
}
function showMap(){
  const c=cases[current],revealed=report.open;
  const key=revealed?c.reported:clue?.zone||'';
  el('hint').dataset.report=revealed;
  el('kind').textContent=revealed?'Reparación según la fuente':clue?'Pista de AXIA · por verificar':'Mapa de inspección';
  el('piece').textContent=revealed?c.part:clue?.title||'¿Qué conviene revisar?';
  el('why').textContent=revealed?'La ubicación viene del reporte. Cierra el reporte para volver al análisis.':clue?.reason||'Analiza el par para comparar el sonido con el síntoma descrito.';
  el('check').textContent=revealed?'':clue?.check||'';
  el('model').setAttribute('aria-label','Coche 3D · '+el('piece').textContent);
  el('zoom').hidden=!['guide','frontRight'].includes(key);
  el('zoom').textContent='Acercar';
  car?.mark(key,revealed);
}
el('home').onclick=()=>{car.reset();el('zoom').textContent='Acercar'};
el('shell').onclick=()=>{el('shell').textContent=car.shell()?'Quitar carrocería':'Mostrar carrocería'};
el('zoom').onclick=()=>{car.zoom();el('zoom').textContent=el('zoom').textContent==='Acercar'?'Alejar':'Acercar'};
report.ontoggle=showMap;
let engine;
function readClip(pcm16le){
  engine??=new WebAssembly.Instance(new WebAssembly.Module(unpack('WASM_BASE64'))).exports;
  const clip={rate:16000,tenths:40,motion:[],pcm16le};
  const signal=analyze({clip,rpm:0,mode:0},engine);
  const samples=Float32Array.from(new Int16Array(signal.bytes.buffer),v=>v/32768);
  return {label:classify(model,samples)?.name,count:signal.count,pulseHz:signal.mhz/1000,
    db:signal.tone?.db,hz:signal.tone?.hz,rmsDb:signal.db};
}
function playClip(i){
  const track=audio=new Audio(URL.createObjectURL(wav(16000,unpack(clips[current][i]))));
  el('status').textContent='Reproduciendo '+(i?'después':'antes')+' · 4 s';
  track.ontimeupdate=()=>{if(audio===track) cards[i].style.setProperty('--played',25*track.currentTime+'%')};
  track.onended=()=>{if(audio===track) stop()};
  track.play().catch(()=>{if(audio===track){stop();el('status').textContent='No se pudo iniciar el audio. Vuelve a pulsar Escuchar.'}});
}
