// Only the first four seconds of the waveform can enter this path.
function segments(samples,extract=features){
  const n=Math.min(samples.length,64000);
  if(n<24000) return [];
  const positions=n===24000?[0]:[0,Math.floor((n-24000)/2),n-24000];
  return positions.map(i=>extract(samples.subarray(i,i+24000)));
}

function matchSound(bank,windows){
  if(!windows.length||windows.some(x=>!x)) return {rank:[],pick:null};
  const totals=new Map();
  for(const row of windows){
    const nearest=new Map();
    for(const ref of bank.refs){
      let d=0;
      for(let i=0;i<row.length;i++) d+=((row[i]-ref.x[i])/bank.scale[i])**2;
      const key=ref.label;
      nearest.set(key,Math.min(nearest.get(key)??Infinity,Math.sqrt(d/row.length)));
    }
    const best=Math.min(...nearest.values());
    for(const [key,d] of nearest){
      const item=totals.get(key)||{key,votes:0,distance:0};
      item.distance+=d/windows.length;
      if(d===best)item.votes++;
      totals.set(key,item);
    }
  }
  const rank=[...totals.values()].sort((a,b)=>a.distance-b.distance);
  const [first,second]=rank;
  const strong=first.votes===windows.length && first.distance<1.2 && first.distance<.9*second.distance;
  return {rank:rank.slice(0,3),pick:strong?first.key:null};
}

if(typeof module!=='undefined') module.exports={matchSound,segments};
