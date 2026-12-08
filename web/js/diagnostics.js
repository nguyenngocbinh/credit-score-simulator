/* Lightweight portfolio diagnostics and CSV utilities. */
(function (global) {
  "use strict";
  const quantile = (sorted, p) => {
    if (!sorted.length) return NaN;
    const index = (sorted.length - 1) * p, lo = Math.floor(index), hi = Math.ceil(index);
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (index - lo);
  };
  function summary(values) {
    const s = values.filter(Number.isFinite).slice().sort((a,b)=>a-b);
    const mean = s.reduce((a,b)=>a+b,0) / Math.max(s.length,1);
    const variance = s.reduce((a,b)=>a+(b-mean)**2,0) / Math.max(s.length,1);
    return {count:s.length,mean,median:quantile(s,.5),std:Math.sqrt(variance),p05:quantile(s,.05),p95:quantile(s,.95),min:s[0],max:s[s.length-1]};
  }
  function histogram(values, bins) {
    const valid=values.filter(Number.isFinite);
    if (!valid.length) return {labels:[],counts:[]};
    let min=Infinity,max=-Infinity;
    valid.forEach(v=>{if(v<min)min=v;if(v>max)max=v;});
    const width=(max-min || 1)/bins, counts=Array(bins).fill(0);
    valid.forEach(v=>counts[Math.min(bins-1,Math.floor((v-min)/width))]++);
    return {labels:counts.map((_,i)=>min+width*(i+.5)),counts};
  }
  function bandSummary(rows, edges, hasBad) {
    const bounds=[-Infinity,...edges,Infinity], out=[];
    for(let i=0;i<bounds.length-1;i++){
      const subset=rows.filter(r=>r.score>=bounds[i] && (i===bounds.length-2 ? r.score<=bounds[i+1] : r.score<bounds[i+1]));
      const bad=hasBad?subset.filter(r=>r.bad===1).length:0;
      let min=null,max=null;
      subset.forEach(r=>{if(min===null||r.score<min)min=r.score;if(max===null||r.score>max)max=r.score;});
      out.push({band:(Number.isFinite(bounds[i])?bounds[i]:"−∞")+" to "+(Number.isFinite(bounds[i+1])?bounds[i+1]:"+∞"),count:subset.length,pct:subset.length/Math.max(rows.length,1)*100,min,max,badCount:bad,badRate:hasBad&&subset.length?bad/subset.length*100:null});
    }
    return out;
  }
  global.CreditDiagnostics={summary,histogram,bandSummary};
})(window);
