'use strict';
// Mismas bandas y ventanas que tonality() del prototipo de sensores.
const tonalCache=new WeakMap();
function median(values){
 const sorted=values.slice().sort((a,b)=>a-b);
 return (sorted[(sorted.length-1)>>1]+sorted[sorted.length>>1])/2;
}
function tone(clip,pcm){
 if(tonalCache.has(clip))return tonalCache.get(clip);
 const length=Math.floor(clip.rate/2);
 const frames=Math.min(8,Math.floor(pcm.length/length));
 const bands=Array.from({length:181},()=>[]);
 const window=Float64Array.from({length},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/(length-1)));
 let energy=0;
 for(let t=0;t<frames;t++){
   const x=pcm.subarray(t*length,(t+1)*length);
   const mean=x.reduce((s,v)=>s+v,0)/length;
   const samples=window.map((w,i)=>(x[i]-mean)*w/32768);
   energy+=samples.reduce((s,v)=>s+v*v,0);
   const db=[];
   for(let k=10;k<=210;k++){
     const f=2*Math.cos(2*Math.PI*k/length);
     let prev=0,prev2=0;
     for(let i=0;i<length;i++){
       const next=samples[i]+f*prev-prev2;
       prev2=prev;prev=next;
     }
     const power=prev*prev+prev2*prev2-f*prev*prev2;
     db.push(10*Math.log10(Math.max(0,power)+1e-16));
   }
   bands.forEach((band,i)=>band.push(db[i+10]-median(db.slice(i,i+21))));
 }
 const score=bands.map(median), peak=Math.max(...score);
 const result=energy/(length*frames)>1e-9&&peak>=3?{hz:40+2*score.indexOf(peak),db:peak}:null;
 tonalCache.set(clip,result);
 return result;
}

if(typeof module!=='undefined') module.exports={tone};
