'use strict';
const $=id=>document.getElementById(id);
const say=(id,text)=>$(id).textContent=text;
const fmt=(x,n=1)=>x.toFixed(n).replace('.',',');
const empty=()=>({zone:0,mode:0,rpm:'',distance:'',photo:'',clip:null});
const fresh=()=>({schema:'axia-phone-1',id:Array.from(crypto.getRandomValues(new Uint8Array(6)),v=>v.toString(16).padStart(2,'0')).join(''),part:'',proof:0,scope:0,shots:[empty(),empty()]});
let project=fresh(), side=0, active=null, changed=false, engine;
const here=()=>project.shots[side];
const ctx=$('wave').getContext('2d');
const channels=['ms','ax_m_s2','ay_m_s2','az_m_s2','alpha_deg_s','beta_deg_s','gamma_deg_s'];
const general=['part','proof','scope'], conditions=['zone','mode','rpm','distance'];
const readings=['Clip corto · Solo espectro','Señal muy baja','Audio saturado','Sin patrón estable','Golpes periódicos','Ritmo compatible con las RPM','Ritmo en giro','Volumen periódico'];
let urls=[];
function makeURL(blob){const url=URL.createObjectURL(blob);urls.push(url);return url}
function b64(bytes){
 let s='';
 for(let i=0;i<bytes.length;i+=16384)s+=String.fromCharCode(...bytes.subarray(i,i+16384));
 return btoa(s);
}
function unpack(base){return Uint8Array.from(atob(base),c=>c.charCodeAt(0))}
function encode({samples,rate,motion,motionStatus},source){
 const tenths=Math.min(60,Math.floor(10*samples.length/rate));
 if(tenths<10||!Number.isInteger(rate)||rate<8000||rate>96000)throw Error('Usa audio de 1 s o más, entre 8 y 96 kHz.');
 const pcm=new Int16Array(Math.round(tenths*rate/10));
 for(let i=0;i<pcm.length;i++)pcm[i]=Math.min(32767,Math.max(-32768,Math.round(samples[i]*32768)));
 return {source,rate,tenths,pcm16le:b64(new Uint8Array(pcm.buffer)),motion,channels,motionStatus};
}
function wav(rate,bytes){
 const h=new DataView(new ArrayBuffer(44));
 function tag(at,s){for(let i=0;i<s.length;i++)h.setUint8(at+i,s.charCodeAt(i))}
 tag(0,'RIFF');tag(8,'WAVEfmt ');tag(36,'data');
 for(const [i,v] of [[4,36+bytes.length],[16,16],[24,rate],[28,2*rate],[40,bytes.length]])h.setUint32(i,v,true);
 for(const [i,v] of [[20,1],[22,1],[32,2],[34,16]])h.setUint16(i,v,true);
 return new Blob([h,bytes],{type:'audio/wav'});
}
function analyze(shot){
 const {clip}=shot;
 const {rate,tenths,motion}=clip, bytes=unpack(clip.pcm16le);
 const pcm=new Int16Array(bytes.buffer);
 const trace=new Uint8Array(engine.memory.buffer,engine.buffer(),2408);
 trace.fill(0);trace.fill(255,1208);trace.set([65,88,48,49]);
 new DataView(trace.buffer,trace.byteOffset).setUint16(4,Number(shot.rpm),true);
 trace[6]=[1,3].includes(shot.mode)?1:0;trace[7]=tenths;
 let sum=0;
 for(let i=0;i<pcm.length;i++){
   const x=pcm[i]/32768,k=8+Math.floor(i*200/rate);
   trace[k]=Math.max(trace[k],Math.min(255,Math.round(Math.abs(x)*255)));
   sum+=x*x;
 }
 const acc=[],gyro=[];
 for(const [ms,x,y,z,a,b,c] of motion){
   if([x,y,z].every(Number.isFinite)){
     const magnitude=Math.hypot(x,y,z);
     acc.push(magnitude);
     trace[1208+Math.floor(ms/5)]=Math.min(254,Math.round(100*magnitude));
   }
   if([a,b,c].every(Number.isFinite))gyro.push(Math.hypot(a,b,c));
 }
 const [code,count,mhz,,overlap]=tenths<40?[0,0,0,0,-1]:new Int32Array(engine.memory.buffer,engine.inspect(),5);
 const rms=values=>values.length?Math.sqrt(values.reduce((s,v)=>s+v*v,0)/values.length):null;
 return {code,count,mhz,overlap,tone:code===1||code===2?null:tone(clip,pcm),acc:rms(acc),gyro:rms(gyro),motionCount:motion.length,
         db:sum?10*Math.log10(sum/pcm.length):null,trace:trace.slice(),bytes};
}
function draw(peaks=[],cursor=0){
 ctx.fillStyle='#0b242d';ctx.fillRect(0,0,960,200);
 ctx.fillStyle='#21434b';
 for(let i=0;i<960;i+=80)ctx.fillRect(i,0,2,200);
 ctx.fillRect(0,99,960,2);
 ctx.fillStyle='#63e2cc';
 for(let i=0;i<240;i++){
   const h=Math.max(0,...peaks.slice(i*5,i*5+5))*.37;
   ctx.fillRect(i*4,100-h,3,2*h);
 }
 if(cursor){ctx.fillStyle='#fff';ctx.fillRect(cursor*956,0,4,200)}
}
function pairing(){
 const [a,b]=project.shots;
 $('pair').hidden=!a.clip||!b.clip;
 if($('pair').hidden)return;
 const x=analyze(a), y=analyze(b);
 let reason='';
 if(!a.zone||!a.mode||!b.zone||!b.mode)reason='Indica posición y estado en ambas tomas.';
 else if(a.zone!==b.zone||a.mode!==b.mode)reason='La posición o el estado cambió.';
 else if(!a.distance||a.distance!==b.distance)reason='Falta igualar la distancia.';
 else if(a.mode!==4&&(!a.rpm||!b.rpm||Math.abs(a.rpm-b.rpm)>.05*a.rpm))reason='Faltan RPM comparables (margen del 5 %).';
 else if(a.clip.source!==b.clip.source||a.clip.rate!==b.clip.rate||a.clip.tenths!==b.clip.tenths)reason='Cambia el origen, la frecuencia o la duración.';
 else if(a.clip.pcm16le===b.clip.pcm16le)reason='Es la misma grabación.';
 else if(!x.code||!y.code)reason='Se necesitan 4 s por toma para comparar ritmos.';
 else if(x.code<3||y.code<3)reason='Hay señal débil o saturación.';
 say('delta',reason||'Cambio de nivel digital tras la reparación: '+fmt(y.db-x.db)+' dB. Picos: '+x.count+' → '+y.count+'.');
 say('note',reason?'Comparación pendiente. Se conservan las dos tomas.':'La ganancia del teléfono puede variar. El cambio no confirma la reparación.');
}
const matches=new WeakMap();
async function showMatch(clip,bytes){
 const phase=['','idle','startup','steady','off','other','braking'];
 say('match','Comparando el sonido…');
 try{
   if(!matches.has(clip)){
     const decode=new OfflineAudioContext(1,1,16000);
     const pending=wav(clip.rate,bytes).arrayBuffer()
       .then(buffer=>decode.decodeAudioData(buffer))
       .then(audio=>classify(model,audio.getChannelData(0)));
     matches.set(clip,pending);
   }
   const row=await matches.get(clip);
   if(here().clip===clip) say('match',describeMatch(row,phase[here().mode]));
 }catch{
   matches.delete(clip);
   if(here().clip===clip) say('match','No se pudo comparar este audio.');
 }
}
function render(){
 const s=here(),c=s.clip;
 $('listen').pause();$('listen').removeAttribute('src');
 for(const url of urls)URL.revokeObjectURL(url);
 urls=[];
 for(const [i,id] of ['before','after'].entries()){
   $(id).setAttribute('aria-pressed',i===side);
   say(id,(i?'2 · Después':'1 · Antes')+(project.shots[i].clip?' ✓':''));
 }
 for(const id of general.concat(conditions)){
   const value=(general.includes(id)?project:s)[id];
   if($(id).tagName==='SELECT')$(id).selectedIndex=value;else $(id).value=value;
 }
 $('photo').hidden=$('remove').hidden=!s.photo;
 if(s.photo)$('photo').src=s.photo;else $('photo').removeAttribute('src');
 $('save').disabled=!project.shots.some(t=>t.clip);
 say('caseid',project.id);
 $('readings').hidden=$('listen').hidden=!c;
 say('seconds',c?fmt(c.tenths/10)+' s':'0,0 / 6 s');
 say('source',!c?'Micrófono':c.source==='file'?'Archivo':'Toma del teléfono');
 say('status',c?c.motionStatus:'Permite el micrófono y, si quieres, el movimiento.');
 say('record',c?'● Repetir':'● Grabar 6 s');
 pairing();
 if(!c){draw();return}
 const v=analyze(s),name='AXIA-'+project.id+(side?'-despues':'-antes');
 showMatch(c,v.bytes);
 draw(v.trace.slice(8,1208));say('result',readings[v.code]);
 say('tone',v.tone?v.tone.hz+' Hz':'Sin tono claro');
 say('prom',v.tone?fmt(v.tone.db)+' dB':'Sin datos');
 $('trace').hidden=!v.code;
 say('hz',!v.code?'Faltan datos':v.mhz?fmt(v.mhz/1000,2)+' Hz':'Sin patrón');
 say('hits',v.code<3?'Sin datos':v.count);
 say('acc',v.acc===null?'Sin datos':fmt(v.acc,3)+' m/s²');
 say('gyro',v.gyro===null?'Sin datos':fmt(v.gyro,2)+' °/s');
 say('level',v.db===null?'Silencio':fmt(v.db)+' dBFS');
 say('coincide',v.overlap<0?'Sin datos':v.overlap+' %');
 say('quality',!v.code?'Menos de 4 s. Se mide el espectro sin estimar el ritmo ni generar una traza.':v.motionCount?v.motionCount+' lecturas de movimiento. Tiempos aproximados. El giro mide el teléfono, no la rueda.':'Sin medición inercial. El sonido solo no identifica la pieza.');
 $('listen').src=$('wav').href=makeURL(wav(c.rate,v.bytes));
 $('trace').href=makeURL(new Blob([v.trace],{type:'application/octet-stream'}));
 $('wav').download=name+'.wav';$('trace').download=name+'.ax01';
}
function valid(){
 for(const id of ['rpm','distance'])if(!$(id).reportValidity())return false;
 return true;
}
function dirty(){changed=true;say('state','Cambios en memoria. Guarda para conservarlos.')}
function edit(id){
 const e=$(id);
 if(!e.validity.valid){$('pair').hidden=true;return}
 (general.includes(id)?project:here())[id]=e.tagName==='SELECT'?e.selectedIndex:e.value;
 dirty();
 if(conditions.includes(id)&&valid())render();
}
for(const id of general.concat(conditions))$(id).addEventListener('change',()=>edit(id));
for(const [i,id] of ['before','after'].entries())$(id).onclick=()=>{if(valid()){side=i;render()}};
function busy(flag){
 $('controls').disabled=$('before').disabled=$('after').disabled=$('openAudio').disabled=flag;
 $('record').classList.toggle('live',flag);
 $('listen').pause();$('listen').hidden=flag||!here().clip;
 if(flag)$('readings').hidden=$('pair').hidden=true;
}
async function take(file){
 if(active){active.cancel();return}
 if(!valid()||(here().clip&&!confirm('¿Sustituir esta toma cuando se complete la nueva?')))return;
 busy(true);
 let message='';
 try{
   if(file){
     $('record').disabled=true;say('status','Leyendo los primeros 6 segundos…');
     if(file.size>12*1024*1024)throw Error('El archivo supera los 12 MB.');
     const audio=await new OfflineAudioContext(1,1,16000).decodeAudioData(await file.arrayBuffer());
     const samples=new Float32Array(Math.min(audio.length,96000));
     for(let ch=0;ch<audio.numberOfChannels;ch++){
       const channel=audio.getChannelData(ch);
       for(let i=0;i<samples.length;i++)samples[i]+=channel[i]/audio.numberOfChannels;
     }
     here().clip=encode({samples,rate:16000,motion:[],motionStatus:'Archivo importado · Solo audio'},'file');
   }else{
     const peaks=new Uint8Array(1200);let start=0;
     say('record','Cancelar');say('status','Esperando permisos…');draw();
     active=startAxiaCapture((progress,peak)=>{
       const end=Math.round(progress*1200);peaks.fill(Math.round(255*peak),start,end);start=end;
       draw(peaks,progress);say('seconds',fmt(progress*6)+' / 6 s');say('status','Grabando · Mantén quieto el teléfono.');
     });
     here().clip=encode(await active.done,'mic');
   }
   dirty();
 }catch(e){
   message=e.name==='NotAllowedError'?'No hubo acceso al micrófono. Puedes abrir un audio.':e.name==='AbortError'?'Toma cancelada.':e.name==='Error'?e.message:'No se pudo obtener audio. Prueba un WAV mono.';
 }finally{
   active=null;busy(false);$('record').disabled=false;render();if(message)say('status',message);
 }
}
function check(ok){if(!ok)throw Error('Caso incompatible o incompleto. Se conservan las tomas actuales.')}
function validate(p){
 check(p.schema==='axia-phone-1'&&typeof p.id==='string'&&/^[a-f0-9]{12}$/.test(p.id));
 check(typeof p.part==='string'&&p.part.length<=90&&Array.isArray(p.shots)&&p.shots.length===2);
 for(const id of ['scope','proof'])check(Number.isInteger(p[id])&&p[id]>=0&&p[id]<$(id).options.length);
 for(const s of p.shots){
   for(const id of ['zone','mode'])check(Number.isInteger(s[id])&&s[id]>=0&&s[id]<$(id).options.length);
   for(const id of ['distance','rpm'])check(typeof s[id]==='string'&&(s[id]===''||(/^\d{1,5}$/.test(s[id])&&+s[id]>=+$(id).min&&+s[id]<=+$(id).max)));
   check(typeof s.photo==='string'&&(!s.photo||(s.photo.length<1800000&&/^data:image\/jpeg;base64,[A-Za-z0-9+/]+=*$/.test(s.photo))));
   const c=s.clip;if(c===null)continue;
   check(['file','mic'].includes(c.source)&&Number.isInteger(c.rate)&&c.rate>=8000&&c.rate<=96000);
   check(Number.isInteger(c.tenths)&&c.tenths>=(c.source==='mic'?60:10)&&c.tenths<=60);
   check(typeof c.pcm16le==='string'&&c.pcm16le.length<=1600000&&unpack(c.pcm16le).length===2*Math.round(c.rate*c.tenths/10));
   check(Array.isArray(c.motion)&&c.motion.length<=6000&&typeof c.motionStatus==='string'&&c.motionStatus.length<120);
   check(JSON.stringify(c.channels)===JSON.stringify(channels));
   let prev=-1;
   for(const row of c.motion){
     check(Array.isArray(row)&&row.length===7&&Number.isFinite(row[0])&&row[0]>=0&&row[0]>=prev&&row[0]<100*c.tenths);
     check(row.slice(1).every(v=>v===null||(Number.isFinite(v)&&Math.abs(v)<100000)));
     prev=row[0];
   }
   if(c.source==='file')check(!c.motion.length);
 }
 return p;
}
function replaceOK(){return !changed||confirm('¿Reemplazar el caso en memoria? Guarda primero si necesitas conservarlo.')}
$('save').onclick=()=>{
 if(!valid())return;
 try{
   validate(project);
   const link=document.createElement('a');
   link.download='AXIA-'+project.id+'.json';
   link.href=URL.createObjectURL(new Blob([JSON.stringify(project)],{type:'application/json'}));
   document.body.append(link);link.click();link.remove();
   setTimeout(()=>URL.revokeObjectURL(link.href),60000);
   say('state','Comprueba el JSON en Descargas antes de cerrar o reemplazar este caso.');
 }catch{say('state','Revisa las tomas y los datos antes de guardar.')}
};
$('reset').onclick=()=>{if(replaceOK()){project=fresh();side=0;changed=false;render();say('state','Caso nuevo.')}};
$('record').onclick=()=>take();
$('openAudio').onclick=()=>$('audioFile').click();
$('camera').onclick=()=>$('photoFile').click();
$('restore').onclick=()=>$('caseFile').click();
$('remove').onclick=()=>{if(confirm('¿Quitar la foto de esta toma?')){here().photo='';dirty();render()}};
$('audioFile').onchange=e=>{const file=e.target.files[0];e.target.value='';if(file)take(file)};
$('caseFile').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';
 if(!file||!replaceOK())return;
 busy(true);$('record').disabled=true;
 try{
   check(file.size<=10*1024*1024);
   const restored=validate(JSON.parse(await file.text()));
   project=restored;side=project.shots[0].clip&&!project.shots[1].clip?1:0;
   changed=false;say('state','Caso recuperado. Comprueba el lado y las condiciones.');
 }catch{say('state','Archivo inválido. Se mantiene el caso actual.')}
 finally{busy(false);$('record').disabled=false;render()}
};
$('photoFile').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';
 if(!file||!valid()||(here().photo&&!confirm('¿Cambiar la foto de esta toma?')))return;
 busy(true);$('record').disabled=true;let error=false;
 const url=URL.createObjectURL(file);
 try{
   check(file.size<=15000000&&/^image\/(jpeg|png|webp|heic|heif)$/.test(file.type));
   const image=new Image();image.src=url;await image.decode();
   const scale=Math.min(1,960/Math.max(image.naturalWidth,image.naturalHeight));
   const canvas=document.createElement('canvas');
   canvas.width=Math.max(1,Math.round(scale*image.naturalWidth));canvas.height=Math.max(1,Math.round(scale*image.naturalHeight));
   canvas.getContext('2d').drawImage(image,0,0,canvas.width,canvas.height);
   const encoded=canvas.toDataURL('image/jpeg',.8);
   check(encoded.startsWith('data:image/jpeg;')&&encoded.length<1800000);
   here().photo=encoded;dirty();
 }catch{error=true}
 finally{URL.revokeObjectURL(url);busy(false);$('record').disabled=false;render();if(error)say('status','Prueba una foto JPEG o PNG menor a 15 MB.')}
};
if(!window.isSecureContext||!navigator.mediaDevices?.getUserMedia||location.protocol==='file:'){
 $('warning').hidden=false;say('warning','Para grabar en iPhone, abre la página por HTTPS en Safari. En un navegador compatible también puedes importar audio.');
}
$('record').disabled=$('openAudio').disabled=$('controls').disabled=true;
WebAssembly.instantiate(unpack('WASM_BASE64')).then(({instance})=>{
 engine=instance.exports;
 $('record').disabled=$('openAudio').disabled=$('controls').disabled=false;render();
}).catch(()=>say('status','No se pudo activar el analizador. Abre el HTML en un navegador con WebAssembly.'));
