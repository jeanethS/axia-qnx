const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path'),os=require('os');
const exec=require('child_process').execFileSync;
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'axia-'));
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM,args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--mute-audio']});
 try{
 const page=await b.newPage({viewport:{width:390,height:844},hasTouch:true,isMobile:true});
 const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
 page.on('dialog',d=>d.accept());page.setDefaultTimeout(16000);
 const click=id=>page.click('#'+id);
 const load=async()=>{
  await page.goto('file://'+path.resolve('dist/iphone.html'));
  await page.waitForFunction(()=>!document.querySelector('#record').disabled);
 };
 const save=async id=>{
  const d=page.waitForEvent('download');await click(id);const out=path.join(dir,id);await(await d).saveAs(out);return out;
 };
 const files=process.argv.slice(2);
 await load();
 await page.screenshot({path:path.join(dir,'initial.png'),fullPage:true});
 const upload=async f=>{await page.setInputFiles('#audioFile',f);await page.waitForFunction(()=>!document.querySelector('#readings').hidden&&!document.querySelector('#controls').disabled)};
 const fill=async()=>{await page.selectOption('#mode',{index:1});await page.selectOption('#zone',{index:2});await page.fill('#rpm','900');await page.fill('#distance','40');await page.locator('#distance').blur()};
 for(const name of ['132344','149984','72044','144044']){
  const clip=(process.env.SAMPLES||'research')+'/'+name+'.wav';if(!fs.existsSync(clip))continue;
  await upload(clip);assert.equal(await page.isVisible('#trace'),false);
  await page.selectOption('#mode',{index:6});
  await page.waitForFunction(()=>!document.querySelector('#match').textContent.includes('Comparando'));
  assert.doesNotMatch(await page.innerText('#match'),/No se pudo/);
  if(name==='132344')assert.match(await page.innerText('#match'),/frenado de referencia/);
  assert.match(await page.innerText('#result'),/Clip corto/);
  assert.equal(await page.innerText('#hits'),'Sin datos');console.log(clip,await page.innerText('#seconds'),await page.innerText('#tone'));
 }
 for(const f of files){
  await upload(f);
  const raw=fs.readFileSync(await save('trace'));
  const native=JSON.parse(exec('./dist/axia',[],{input:raw}));
  assert.equal(raw.length,2408);assert.equal(await page.innerText('#hits'),String(native.count));
  assert.equal(await page.innerText('#hz'),native.hz?native.hz.toFixed(2).replace('.',',')+' Hz':'Sin patrón');
  console.log(path.basename(f),native.finding,native.count);
 }
 if(files.length){
  await fill();await page.setInputFiles('#photoFile',path.join(dir,'initial.png'));await page.waitForSelector('#photo');
  const file=await save('save');const json=JSON.parse(fs.readFileSync(file));assert.ok(json.shots[0].photo.startsWith('data:image/jpeg;'));
  assert.equal(json.shots[0].distance,'40');assert.equal(json.shots[0].rpm,'900');
  assert.ok(fs.readFileSync(await save('wav')).subarray(0,4).toString()==='RIFF');
  await click('reset');await page.setInputFiles('#caseFile',file);
  await page.waitForFunction(()=>document.querySelector('#after').getAttribute('aria-pressed')==='true');
  await upload(files.at(-1));await fill();assert.match(await page.innerText('#delta'),/misma grabación/);
  if(files.length>1){await upload(files[0]);console.log(await page.innerText('#delta'))}
  await page.setInputFiles('#caseFile',{name:'bad.json',mimeType:'application/json',buffer:Buffer.from('{"schema":"axia-phone-1"}')});
  await page.waitForFunction(()=>document.querySelector('#state').textContent.includes('inválido'));
  assert.equal(await page.innerText('#caseid'),json.id);
  await page.screenshot({path:path.join(dir,'pair.png'),fullPage:true});await click('reset');
 }
 await page.evaluate(()=>Object.defineProperty(window,'DeviceMotionEvent',{configurable:true,value:{requestPermission:async()=>'denied'}}));
 await click('record');await click('record');await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('cancelada'));
 await click('record');await page.waitForSelector('#readings');assert.equal(await page.innerText('#acc'),'Sin datos');
 await click('after');
 await page.evaluate(()=>{
  window.DeviceMotionEvent.requestPermission=async()=>'granted';
  window.sim=setInterval(()=>{const ev=new Event('devicemotion');Object.assign(ev,{acceleration:{x:1,y:0,z:0},rotationRate:{alpha:0,beta:2,gamma:0}});window.dispatchEvent(ev)},17);
 });
 await click('record');await page.waitForSelector('#readings');await page.evaluate(()=>clearInterval(window.sim));
 assert.equal(await page.innerText('#acc'),'1,000 m/s²');assert.equal(await page.innerText('#gyro'),'2,00 °/s');
 const session=JSON.parse(fs.readFileSync(await save('save')));
 assert.equal(session.shots[0].clip.motion.length,0);assert.ok(session.shots[1].clip.motion.length>100);
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 assert.deepEqual(errors,[]);console.log('OK sensores simulados, cancelación y red');
 }finally{await b.close();fs.rmSync(dir,{recursive:true,force:true})}
})().catch(e=>{console.error(String(e).slice(0,600));process.exitCode=1});
