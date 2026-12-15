const $ = id => document.getElementById(id);
const money = n => new Intl.NumberFormat('es-MX', {style:'currency', currency:'MXN',maximumFractionDigits:0}).format(n);
const labels = {'Dent':'Abolladura','Cracked':'Grieta','Scratch':'Rayón','Flaking':'Desprendimiento','Broken part':'Pieza rota','Paint chip':'Pintura dañada','Missing part':'Pieza faltante','Corrosion':'Corrosión','Headlight':'Faro','Tail-light':'Calavera','Front-bumper':'Defensa delantera','Back-bumper':'Defensa trasera','Hood':'Cofre','Front-door':'Puerta delantera','Back-door':'Puerta trasera','Front-window':'Ventana delantera','Back-window':'Ventana trasera','Front-wheel':'Rueda delantera','Back-wheel':'Rueda trasera','Back-windshield':'Medallón','Windshield':'Parabrisas','Fender':'Salpicadera','Mirror':'Espejo','Trunk':'Cajuela','Roof':'Techo','Grille':'Parrilla','License-plate':'Placa','Rocker-panel':'Estribo','Quarter-panel':'Panel lateral'};
const translate = value => labels[value] || value;
function element(tag, text, className) { const node=document.createElement(tag); if(text!==undefined)node.textContent=text;if(className)node.className=className;return node; }
function status(message, error=false) { $('status').textContent=message;$('status').className=error?'error':''; }
let photo=null, previewUrl=null, processing=false, busy=false, currentResult=null;
let photos=[];
let currentAngle=0;
const angles=[
  {name:'Frente',hint:'Encuadra todo el frente, a la altura de los faros.'},
  {name:'Izquierdo',hint:'Toma el costado izquierdo completo, de rueda a rueda.'},
  {name:'Derecho',hint:'Toma el costado derecho completo, de rueda a rueda.'},
  {name:'Atrás',hint:'Encuadra la parte trasera. Agrega acercamientos si ves un daño.'}
];
function setAngle(index){
  currentAngle=index;
  document.querySelectorAll('[data-angle]').forEach(button=>{
    const selected=Number(button.dataset.angle)===index;button.classList.toggle('selected',selected);button.setAttribute('aria-pressed',String(selected));
    button.classList.toggle('captured',photos.some(photo=>photo.angle===Number(button.dataset.angle)));
  });
  $('capture-guide').replaceChildren(element('span','i','hint-icon'),element('span',angles[index].hint));
  if(!photos.length)$('stage-step').textContent=String(index+1).padStart(2,'0')+' / '+angles[index].name.toUpperCase();
}
for(const button of document.querySelectorAll('[data-angle]'))button.addEventListener('click',()=>{if(!busy)setAngle(Number(button.dataset.angle));});
function journey(step){document.querySelectorAll('.journey-steps>span').forEach((item,index)=>{item.classList.toggle('current',index===step);item.classList.toggle('completed',index<step);});}

let learnedExperiment=null, learningGeneration=0;
function renderQueue() {
  $('photo-queue').replaceChildren();
  photos.forEach((entry,index)=>{
    const card=element('div',undefined,'photo-thumb'),image=element('img');image.src=entry.url;image.alt='Foto '+(index+1)+' · '+angles[entry.angle].name;
    const open=element('button',undefined,'photo-preview-button');open.setAttribute('aria-label','Ver foto '+(index+1));open.disabled=busy;open.append(image);
    open.addEventListener('click',()=>{$('preview').src=entry.url;$('stage-step').textContent='FOTO '+String(index+1).padStart(2,'0')+' / '+angles[entry.angle].name.toUpperCase();});
    const remove=element('button','×');remove.setAttribute('aria-label','Quitar foto '+(index+1));remove.disabled=busy;
    remove.addEventListener('click',()=>{if(busy)return;URL.revokeObjectURL(entry.url);photos.splice(index,1);photo=photos.length?photos[photos.length-1].blob:null;renderQueue();
      $('inspect').disabled=!photo;$('filename').textContent=photos.length+' de 6 fotos seleccionadas';currentResult=null;
      if(!photo){$('preview').hidden=true;$('upload-copy').hidden=false;setAngle(0);}else{$('preview').src=photos[photos.length-1].url;}
      $('result').replaceChildren(element('h3','Fotos actualizadas.'),element('p','Vuelve a analizar para obtener el dictamen de las fotos seleccionadas.'));
    });card.append(open,element('span',angles[entry.angle].name,'photo-angle'),remove);$('photo-queue').append(card);
  });
  $('capture-count').replaceChildren(document.createTextNode(String(photos.length)+' '),element('em','/ 6'));
  document.body.classList.toggle('has-photos',photos.length>0);
  setAngle(currentAngle);
}

function view(name, fromAddress) {
  if(!['home','inspect','learning','about'].includes(name))return;
  document.body.dataset.view=name;
  document.querySelectorAll('button[data-view]').forEach(button=>{
    const active=button.dataset.view===name;button.classList.toggle('active',active);button.setAttribute('aria-current', active?'page':'false');
  });
  if(name==='learning'&&learnedExperiment!==$('experiment').value)loadLearning();
  window.scrollTo({top:0,behavior:'instant'});
  const hash=name==='home'?'#inicio':name==='inspect'?'#evaluar':name==='learning'?'#evidencia':'#guia';
  // Cada cambio de pantalla hecho por el usuario deja una entrada en el historial, para que Atrás regrese de pantalla.
  if(location.hash!==hash){if(fromAddress||!location.hash)history.replaceState(null,'',hash);else history.pushState(null,'',hash);}
}
function route() {
  view(location.hash==='#evaluar'?'inspect':location.hash==='#evidencia'?'learning':location.hash==='#guia'?'about':'home',true);
}
window.addEventListener('popstate',route);
for(const button of document.querySelectorAll('button[data-view]'))button.addEventListener('click',()=>view(button.dataset.view));
for(const button of document.querySelectorAll('[data-scroll]'))button.addEventListener('click',()=>{view('home');document.getElementById(button.dataset.scroll).scrollIntoView({behavior:'smooth',block:'start'});});
for(const logo of document.querySelectorAll('a.logo'))logo.addEventListener('click',event=>{event.preventDefault();view('home');});
async function request(path, options={}) {
  let response;
  try { response=await fetch(path,options); } catch { throw Error(options.signal?.aborted?'El análisis tardó demasiado. Vuelve a intentar con menos fotos.':'No hay conexión con AXIA. Revisa tu internet y vuelve a intentar.'); }
  const type=response.headers.get('content-type')||'';
  if(!type.includes('application/json'))throw Error(response.status===413?'La foto supera el límite del servidor. Intenta con una más pequeña.':'El servidor no respondió correctamente. Revisa el despliegue y vuelve a intentar.');
  const data=await response.json();
  if(data.code==='MODEL_NOT_CONFIGURED')throw Error('El servicio de evaluación aún no está disponible. Tus fotos siguen seleccionadas para que puedas volver a intentar.');
  if(!response.ok)throw Error(typeof data.error==='string'?data.error:'No se pudo completar la solicitud.');
  return data;
}
async function health() {
  try { const data=await request('/api/health'); const config=data.inspector;
    $('audio-link').hidden=!data.audio;
    $('server-status').textContent=config.ready?'El servicio está preparado para recibir tus fotos.':'El servicio de evaluación aún no está disponible. Puedes preparar tus fotos y volver a intentar más tarde.';
    $('server-status').className='server-status '+(config.ready?'ready':'warning');
    $('connection-title').textContent=config.ready?'Servicio de evaluación disponible':'Evaluación no disponible por ahora';
    $('connection-details').classList.toggle('connected',config.ready);
  } catch(error) { $('server-status').textContent=error.message;$('server-status').className='server-status warning';$('connection-title').textContent='Sin conexión con el servidor'; }
}
function setLocked(locked) { busy=locked;for(const id of ['take-photo','gallery','camera','file','version','quote'])$(id).disabled=locked;$('inspect').disabled=locked||!photo;document.querySelectorAll('.photo-thumb button').forEach(button=>button.disabled=locked); }
async function optimize(file) {
  if(!file.type.startsWith('image/'))throw Error('Selecciona una foto o toma una con la cámara.');
  if(file.size>35*1024*1024)throw Error('La foto es demasiado grande. Toma una nueva foto.');
  const objectUrl=URL.createObjectURL(file);
  try { const image=new Image();image.src=objectUrl;
    try { await image.decode(); } catch { throw Error('No pudimos abrir ese formato. Toma la foto con la cámara o selecciona un JPG.'); }
    const scale=Math.min(1,1600/Math.max(image.naturalWidth,image.naturalHeight));
    const canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(image.naturalWidth*scale));canvas.height=Math.max(1,Math.round(image.naturalHeight*scale));
    const context=canvas.getContext('2d');context.fillStyle='#fff';context.fillRect(0,0,canvas.width,canvas.height);context.drawImage(image,0,0,canvas.width,canvas.height);
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.85));
    if(!blob||blob.size>4_000_000)throw Error('No se pudo optimizar la foto. Prueba con otra imagen.');
    return blob;
  } finally { URL.revokeObjectURL(objectUrl); }
}
async function choose(file) {
  if(!file||busy||processing)return;if(photos.length>=6){status('Puedes agregar hasta 6 fotos por evaluación.',true);return;}processing=true;setLocked(true);status('Preparando tu foto…');
  try { const prepared=await optimize(file);photo=prepared;photos.push({blob:prepared,url:URL.createObjectURL(prepared),angle:currentAngle});renderQueue();currentResult=null;
    if(previewUrl)URL.revokeObjectURL(previewUrl);previewUrl=URL.createObjectURL(photo);$('preview').src=previewUrl;$('preview').hidden=false;$('upload-copy').hidden=true;
    $('filename').textContent=photos.length+' de 6 fotos · '+Math.round(photo.size/1024)+' KB · Foto optimizada';
    $('result').replaceChildren(element('span','EL SIGUIENTE PASO','pill'),element('h3','Una mirada.<br>Más información.'.replace('<br>',' ')),element('p','Agrega otros ángulos o inicia el análisis. Recibirás un dictamen consolidado de todas tus fotos.')); $('result').dataset.state='prepared';
    $('stage-step').textContent='FOTO '+String(photos.length).padStart(2,'0')+' / '+angles[currentAngle].name.toUpperCase();
    setAngle((currentAngle+1)%4);journey(0);
    $('inspect').textContent='Analizar '+photos.length+(photos.length===1?' foto':' fotos')+' →';status('');
  } catch(error) { status(error.message,true); }
  finally { processing=false;setLocked(false); }
}
let cameraStream=null;
function stopCamera(){
  if(cameraStream){cameraStream.getTracks().forEach(track=>track.stop());cameraStream=null;}
  $('camera-video').srcObject=null;$('shutter').disabled=true;
}
$('close-camera').addEventListener('click',()=>$('camera-dialog').close());
$('camera-dialog').addEventListener('close',stopCamera);
$('take-photo').addEventListener('click',async()=>{
  if(busy)return;
  if(navigator.maxTouchPoints>0&&matchMedia('(pointer:coarse)').matches){$('camera').click();return;}
  if(!navigator.mediaDevices?.getUserMedia){status('Este navegador no permite abrir la cámara. Puedes elegir tus fotos de la galería.',true);return;}
  $('camera-dialog').showModal();$('camera-message').textContent='Permite el acceso a la cámara para continuar.';$('shutter').disabled=true;
  try{
    const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1600}},audio:false});
    if(!$('camera-dialog').open){stream.getTracks().forEach(track=>track.stop());return;}
    cameraStream=stream;$('camera-video').srcObject=stream;await $('camera-video').play();
    $('camera-message').textContent=angles[currentAngle].hint;$('shutter').disabled=false;
  }catch(error){stopCamera();$('camera-message').textContent=error.name==='NotAllowedError'?'No se autorizó la cámara. Cierra esta ventana y elige una foto de tu galería.':'No encontramos una cámara disponible. Puedes elegir fotos de tu galería.';}
});
$('shutter').addEventListener('click',async()=>{
  const video=$('camera-video');if(!video.videoWidth||!video.videoHeight)return;
  $('shutter').disabled=true;const canvas=document.createElement('canvas');canvas.width=video.videoWidth;canvas.height=video.videoHeight;canvas.getContext('2d').drawImage(video,0,0);
  const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.9));$('camera-dialog').close();
  if(blob)await choose(new File([blob],'axia-camara.jpg',{type:'image/jpeg'}));else status('No se pudo capturar la foto. Intenta de nuevo.',true);
});
$('gallery').addEventListener('click',()=>$('file').click());
for(const id of ['camera','file'])$(id).addEventListener('change',event=>{const files=Array.from(event.target.files);event.target.value='';(async()=>{for(const file of files)await choose(file);})();});
for(const type of ['dragenter','dragover'])$('drop').addEventListener(type,event=>{event.preventDefault();$('drop').classList.add('drag');});
for(const type of ['dragleave','drop'])$('drop').addEventListener(type,event=>{event.preventDefault();$('drop').classList.remove('drag');if(type==='drop')choose(event.dataTransfer.files[0]);});
$('version').addEventListener('change',()=>{$('version-label').textContent=$('version').value==='v2'?'v2 · Con lecciones':'v1 · Original';health();if(currentResult)status('La versión cambió. Vuelve a analizar para obtener el resultado de '+$('version').value+'.');});
function renderResult(data) {
  const panel=$('result');panel.dataset.state='complete';journey(2);panel.replaceChildren(element('span','EVALUACIÓN COMPLETADA','pill'),element('div',money(data.discount_mxn),'total'),element('small','MXN · Descuento estimado por reparación'));
  if(data.offer_range_mxn){const range=element('div',undefined,'offer-range');range.append(element('span','RANGO ESTIMADO DESPUÉS DE DAÑOS'),element('strong',money(data.offer_range_mxn[0])+' – '+money(data.offer_range_mxn[1])),element('small','Sobre tu cotización de '+money(data.quote_mxn)+'. Es un estimado, no una oferta de Kavak.'));panel.append(range);}
  const metadata=element('div',undefined,'result-meta');if(data.photos)metadata.append(element('span',data.photos+' fotos','pill'));metadata.append(element('span',data.findings.length+' hallazgos','pill'),element('span','Inspección visual','pill'));panel.append(metadata);
  for(const finding of data.findings) { const row=element('div',undefined,'finding'), info=element('div');info.append(element('span',translate(finding.part),'finding-name'),element('span',translate(finding.damage),'finding-damage'));
    info.append(element('small',Math.round(finding.confidence*100)+'% confianza · '+(finding.price_source==='tabla'?'Precio de tabla':'Propuesto por el modelo')));const track=element('span',undefined,'confidence-track'),fill=element('i');fill.style.width=Math.round(finding.confidence*100)+'%';track.append(fill);info.append(track);row.append(info,element('strong',money(finding.price_mxn)));panel.append(row);
  }
  if(!data.findings.length)panel.append(element('p','No se detectaron daños visibles en esta foto. Esto no descarta daños fuera del encuadre.'));
  if(data.depth_requests?.length){panel.append(element('p','Algunas abolladuras tienen baja confianza. Un especialista debe confirmar su profundidad de forma presencial.'));}
  if(data.limitations)panel.append(element('small',data.limitations));
  const download=element('button','Guardar evaluación ↓','download-button');download.addEventListener('click',()=>{
    const url=URL.createObjectURL(new Blob([['AXIA — Tu evaluación visual','', 'Fotos revisadas: '+data.photos,'Reparación estimada: '+money(data.discount_mxn)+' MXN',...(data.offer_range_mxn?['Rango estimado: '+money(data.offer_range_mxn[0])+' a '+money(data.offer_range_mxn[1])+' MXN']:[]),'',...data.findings.map(f=>translate(f.part)+' · '+translate(f.damage)+' · '+money(f.price_mxn)+' MXN · Confianza '+Math.round(f.confidence*100)+'%'),'','Evaluación visual preliminar. Es un estimado, no una oferta. Requiere validación humana; no evalúa mecánica ni riesgo crediticio.'].join('\n')],{type:'text/plain;charset=utf-8'}));const link=element('a');link.href=url;link.download='AXIA-evaluacion.txt';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  });panel.append(download,element('small','Estimación visual, sujeta a validación humana. No evalúa mecánica ni riesgo crediticio.'));
}
$('inspect').addEventListener('click',async()=>{
  if(!photo||busy)return;if(!$('quote').checkValidity()){status('Revisa la cotización: debe ser un monto válido en MXN.',true);return;}setLocked(true);renderQueue();journey(1);document.body.dataset.phase='analyzing';$('result').dataset.state='analyzing';$('inspect').textContent='Analizando tu foto…';$('result').setAttribute('aria-busy','true');
  $('result').replaceChildren(element('div',undefined,'loading-dots'),element('h3','Mirando más de cerca.'),element('p','Identificamos las piezas y los daños visibles para estimar su reparación.'));
  status('La evaluación puede tardar unos minutos. Mantén esta pantalla abierta.');
  const controller=new AbortController();let timeout;
  try { const results=[];for(let i=0;i<photos.length;i++){
      status('Analizando foto '+(i+1)+' de '+photos.length+'. Mantén esta pantalla abierta.');
      timeout=setTimeout(()=>controller.abort(),170_000);
      const result=await request('/api/inspect?version='+$('version').value,{method:'POST',headers:{'Content-Type':'image/jpeg'},body:photos[i].blob,signal:controller.signal});
      clearTimeout(timeout);results.push(result);
    }
    const quote=$('quote').value.trim();
    const consolidated=await request('/api/estimate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({results,quote_mxn:quote===''?null:Number(quote)})});
    const data={...consolidated,version:$('version').value,model:results[0].model};
    if(!Array.isArray(data.findings)||!Number.isFinite(data.discount_mxn))throw Error('El resultado del inspector no es válido.');
    currentResult=data;renderResult(data);status('Análisis completado. Revisa el desglose de tu foto.');$('result').scrollIntoView({behavior:'smooth',block:'start'});
  } catch(error) { journey(0);$('result').dataset.state='error';status(error.message,true);$('result').replaceChildren(element('h3','El análisis no se completó.'),element('p',error.message),element('small','Tu foto sigue seleccionada. Puedes volver a intentar.'));health(); }
  finally {clearTimeout(timeout);document.body.dataset.phase='idle';setLocked(false);$('inspect').textContent='Volver a analizar →';$('result').removeAttribute('aria-busy');renderQueue();}
});
function percent(value) {return (value*100).toFixed(1)+'%';}
async function loadLearning() {
  const experiment=$('experiment').value;const generation=++learningGeneration;
  $('learning-status').hidden=false;$('learning-status').textContent='Cargando lecciones y evaluaciones…';$('learning-content').hidden=true;
  try {const data=await request('/api/learning?experiment='+experiment);if(generation!==learningGeneration)return;
    learnedExperiment=experiment;$('metrics').replaceChildren();
    for(const version of data.versions) { const card=element('article',undefined,'metric');card.append(element('span',version.version==='v1'?'V1 / ORIGINAL':'V2 / SUCESOR'),element('b',percent(version.macro_f1.mean)),element('small','Macro-F1 del lote · '+version.images+' fotos · '+version.seeds+' seeds'),element('small','Rango entre seeds: '+percent(version.macro_f1.min)+' – '+percent(version.macro_f1.max)),element('small',percent(version.success_rate.mean)+' con F1 ≥ 0.6'));const bar=element('div',undefined,'metric-bar'),fill=element('i');fill.style.width=percent(version.macro_f1.mean);bar.append(fill);card.insertBefore(bar,card.querySelector('small'));$('metrics').append(card); }
    $('learning-notice').textContent=data.notice;$('lesson-count').textContent=data.lessons.length+' LECCIONES';$('lessons').replaceChildren();
    for(const lesson of data.lessons) {const card=element('details',undefined,'lesson'),summary=element('summary',lesson.id+' · '+(lesson.kind==='price'?'Precio':'Detección')+' · Ronda '+lesson.round),body=element('div',undefined,'lesson-body');
      for(const [title,text] of [['CUÁNDO',lesson.when],['QUÉ CAMBIA',lesson.then]]) {const paragraph=element('p');paragraph.append(element('strong',title),document.createTextNode(text));body.append(paragraph);}
      body.append(element('strong','EVIDENCIA · CASOS DEV','eyebrow'),element('p',lesson.evidence.join(' · '),'evidence-ids'));card.append(summary,body);$('lessons').append(card);
    }
    $('learning-source').textContent='Lecciones: '+data.source+' · Métricas: demo/report.py y runs/'+data.run_tag+'-v1/v2-test.jsonl. Los casos dev generan las lecciones; los casos test solo evalúan.';
    $('learning-status').hidden=true;$('learning-content').hidden=false;
  } catch(error) {if(generation!==learningGeneration)return;$('learning-status').textContent=error.message+' Cambia de experimento para volver a intentar.';}
}
$('experiment').addEventListener('change',loadLearning);
health();
route();
