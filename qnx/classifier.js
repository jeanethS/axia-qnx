// 1.5 s mono at 16 kHz. The trainer calls the same extractor through Node.
const bins = [2,3,4,5,6,7,8,9,10,12,14,16,18,20,23,26,30,34,39,44,50,57,65,74,84,96,109,124,141,160,182,207,235,267,304,345,390];
const hann = Float64Array.from({length:800}, (_,i)=>0.5-0.5*Math.cos(2*Math.PI*i/799));

function features(x){
  if(x.length!==24000) return null;
  let energy=0, clipped=0;
  for(const v of x){
    energy+=v*v;
    if(Math.abs(v)>=0.999) clipped++;
  }
  if(!Number.isFinite(energy)||energy<0.024||clipped>240) return null;
  const frames=Float64Array.from(x,(v,i)=>v*hann[i%800]);
  const out=[];
  for(const bin of bins){
    const c=2*Math.cos(2*Math.PI*bin/800);
    let sum=0, squares=0;
    for(let i=0;i<24000;i+=800){
      let a=0,b=0;
      for(let j=i;j<i+800;j++){
        const next=frames[j]+c*a-b;
        b=a; a=next;
      }
      const log=Math.log(1e-8+(a*a+b*b-c*a*b)/energy);
      sum+=log; squares+=log*log;
    }
    out.push(sum/30,Math.sqrt(Math.max(0,squares/30-(sum/30)**2)));
  }
  return out;
}

function rankWindow(model,x){
  const z=x.map((v,i)=>(v-model.mean[i])/model.scale[i]);
  const scores=model.classes.map(row=>{
    const score=row.w.reduce((s,w,i)=>s+w*z[i],row.b);
    const distance=row.center.reduce((s,v,i)=>s+(z[i]-v)**2,0);
    return {row,score,distance};
  }).sort((a,b)=>b.score-a.score);
  const {row,score,distance}=scores[0];
  return {row,accepted:distance<=row.radius2 && score-scores[1].score>=Math.log(4)};
}

function classify(model,pcm){
  const windows=[];
  for(let i=0;i+24000<=Math.min(pcm.length,96000);i+=24000){
    const x=features(pcm.subarray(i,i+24000));
    windows.push(x);
  }
  return classifyWindows(model,windows);
}

function classifyWindows(model,windows){
  if(windows.some(x=>!x)) return null;
  const results=windows.map(x=>rankWindow(model,x));
  return results.length && results.every(r=>r.accepted && r.row===results[0].row)
    ? results[0].row : null;
}

function describeMatch(row,phase){
  if(!row) return 'Sin coincidencia estable. Se necesitan al menos 1,5 s de audio claro.';
  if(!phase) return 'Indica si grabaste al arrancar, al ralentí o al frenar.';
  if(phase!==row.phase) return 'Sin coincidencia para esta situación.';
  return 'Sonido parecido a la categoría «'+row.name+'». No confirma una avería ni descarta daños.';
}

if(typeof module!=='undefined') module.exports={features,rankWindow,classify,classifyWindows,describeMatch};
