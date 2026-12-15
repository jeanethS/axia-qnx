const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM,args:['--mute-audio','--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
    p.setDefaultTimeout(15000);
    const errors=[];
    p.on('pageerror',e=>{errors.push(e.message);console.error(e.message.slice(0,120))});
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.isNavigationRequest())errors.push(r.url())});
    p.on('popup',()=>errors.push('popup'));
    const shot=async name=>{if(process.env.SHOTS)await p.screenshot({path:path.join(process.env.SHOTS,name+'.png'),fullPage:true})};
    await p.goto(process.env.SITE||pathToFileURL(path.resolve('dist/demo/casos.html')).href);
    await p.waitForSelector('#model');
    await shot('start');
    const listen=async selector=>{
      await p.locator(selector).first().click();
      await p.waitForFunction(()=>sound?.currentTime>.1);
      assert.deepEqual(await p.evaluate(()=>[sound.duration,sound.src.startsWith('blob:')]),[4,true]);
      if(process.env.FULL)await p.waitForFunction(()=>sound===null);
      else await p.locator('.listen').first().click();
    };
    for(let i=0;i<3;i++){
      await p.selectOption('#pick',String(i));
      assert.ok(await p.isDisabled('#after')&&await p.isHidden('#report'));
      await listen('.listen');
      const expected=await p.evaluate(()=>{
        const entry=activeShot(),value=predict(entry.pair[0]);
        window.saved=[entry.pair[1],cases[index]];
        entry.pair[1]='bad audio!';
        cases[index]={part:'Otra pieza',zone:'belt'};
        return value;
      });
      await p.click('#run');
      assert.deepEqual(await p.evaluate(()=>activeShot().pred),expected);
      await p.evaluate(()=>{[activeShot().pair[1],cases[index]]=window.saved});
      assert.match(await p.innerText('#piece'),/Sin coincidencia/);
      await listen('#after');
      await p.click('#before');
      await p.locator('.card').first().click();
      assert.match(await p.innerText('#kind'),/EXPLORADA/);
      await p.click('#report');
      assert.match(await p.innerText('#piece'),[/Distribución/,/trasero/,/delantero derecho/][i]);
      assert.match(await p.innerText('#location'),/Reporte/);
      await shot('repair'+i);
      if(i===0)await p.click('#zoom');
      await p.click('#shell');await p.press('#model','ArrowRight');await p.click('#home');await p.click('#shell');
      await p.click('#report');
      assert.deepEqual(await p.evaluate(()=>activeShot().pred),expected);
      console.log('Caso',i+1,'antes y después, prueba ciega y 3D OK');
    }
    const data=await p.evaluate(async()=>{
      const file=wav(16000,unpack(shots[0].pair[0]));
      return new Promise(resolve=>{
        const reader=new FileReader();
        reader.onload=()=>resolve(reader.result.split(',')[1]);
        reader.readAsDataURL(file);
      });
    });
    await p.setInputFiles('#file',{name:'inyector.wav',mimeType:'audio/wav',buffer:Buffer.from(data,'base64')});
    await p.waitForFunction(()=>index===3);
    await p.click('#run');
    assert.ok(await p.isDisabled('#after')&&await p.isHidden('#report'));
    const [upload,original]=await p.evaluate(()=>[shots[3].pred,shots[0].pred]);
    assert.equal(upload.pick,original.pick);
    assert.equal(upload.rank.length,original.rank.length);
    upload.rank.forEach(({key,votes,distance},i)=>{
      const ref=original.rank[i];
      assert.equal(key,ref.key);assert.equal(votes,ref.votes);
      assert.ok(Math.abs(distance-ref.distance)<1e-4);
    });
    await p.click('#results');
    assert.match(await p.innerText('#modal'),/0 de 14/);
    await p.click('#modal button');
    for(const width of [320,390,820,1150,1440]){
      await p.setViewportSize({width,height:880});
      assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+width);
    }
    await p.selectOption('#pick','0');await shot('desktop');
    assert.deepEqual(errors,[]);
    console.log('PASS');
  }finally{await browser.close()}
})().catch(e=>{console.error(String(e).slice(0,500));process.exitCode=1});
