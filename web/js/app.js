(function () {
  "use strict";
  const $ = id => document.getElementById(id);
  const state = { sourceRows: [], rows: [], columns: [], pdColumn: "pd", badColumn: "", hasBad: false, charts: {} };
  const fmt = (v,d=0) => Number.isFinite(v) ? v.toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d}) : "—";
  const pct = (v,d=2) => Number.isFinite(v) ? (v*100).toFixed(d)+"%" : "—";
  const esc = s => String(s ?? "").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  function makeDemo(n=10000) {
    let seed=42; const rand=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296;};
    const gamma=(shape,scale)=>{let sum=0;for(let i=0;i<shape;i++)sum-=Math.log(Math.max(rand(),1e-12));return sum*scale;};
    return Array.from({length:n},(_,i)=>{
      const u=rand();let pd;
      if(u<.70)pd=gamma(2,1/90);else if(u<.95)pd=gamma(2,1/35);else pd=gamma(2.2,1/15);
      return {customer_id:"C"+String(i+1).padStart(6,"0"),pd:Math.min(.35,Math.max(.0001,pd))};
    });
  }
  function currentConfig(){return {baseScore:+$("baseScore").value,baseOdds:+$("baseOdds").value,pdo:+$("pdo").value};}
  function parseEdges(){const raw=$("bandEdges").value.trim();const values=raw?raw.split(",").map(x=>Number(x.trim())):[];if(values.some(x=>!Number.isFinite(x)))throw new Error("Band edges must contain valid numbers.");if(values.some((x,i)=>i&&x<=values[i-1]))throw new Error("Band edges must be unique and ascending.");return values;}
  function loadRows(raw,columns,fileName){
    if(!raw.length)throw new Error("The selected CSV contains no data rows.");
    state.sourceRows=raw;state.columns=columns;state.pdColumn=columns.includes("pd")?"pd":columns[0];state.badColumn="";
    $("pdColumn").innerHTML=columns.map(c=>'<option value="'+esc(c)+'">'+esc(c)+'</option>').join("");
    $("pdColumn").value=state.pdColumn;$("pdColumn").disabled=false;
    $("badColumn").innerHTML='<option value="">— None —</option>'+columns.map(c=>'<option value="'+esc(c)+'">'+esc(c)+'</option>').join("");
    $("badColumn").disabled=false;$("fileName").textContent=fileName;$("rowCount").textContent=fmt(raw.length)+" rows loaded";
    update();
  }
  function prepareRows(){
    const pdCol=$("pdColumn").value, badCol=$("badColumn").value, isPercent=document.querySelector('input[name="pdFormat"]:checked').value==="percent";
    const rows=state.sourceRows.map((r,i)=>{
      const rawText=String(r[pdCol]??"").trim();
      if(!rawText)throw new Error("Missing PD at data row "+(i+1)+".");
      const raw=Number(rawText.replace(/,/g,""));
      const pd=isPercent?raw/100:raw;
      if(!Number.isFinite(pd)||pd<0||pd>1)throw new Error("Invalid PD at data row "+(i+1)+". Check the PD column and input format.");
      let bad=null;
      if(badCol){const badText=String(r[badCol]??"").trim();if(!badText)throw new Error("Missing bad/default label at data row "+(i+1)+".");bad=Number(badText);if(![0,1].includes(bad))throw new Error("Bad/default label must contain only 0 or 1. Invalid value at data row "+(i+1)+".");}
      return {...r,pd,bad};
    });
    state.hasBad=Boolean(badCol);state.badColumn=badCol;return rows;
  }
  function makeTable(id,headers,rows){
    $(id).querySelector("thead").innerHTML="<tr>"+headers.map(h=>"<th>"+esc(h)+"</th>").join("")+"</tr>";
    $(id).querySelector("tbody").innerHTML=rows.map(row=>"<tr>"+row.map(v=>"<td>"+esc(v)+"</td>").join("")+"</tr>").join("");
  }
  function chart(id,type,labels,datasets,options={}){
    const ctx=$(id).getContext("2d");if(state.charts[id])state.charts[id].destroy();
    state.charts[id]=new Chart(ctx,{type,data:{labels,datasets},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{labels:{color:"#aab8cc",boxWidth:10,font:{size:10}}}},scales:{x:{ticks:{color:"#91a0b5",maxTicksLimit:8,font:{size:9}},grid:{color:"#26364a"}},y:{beginAtZero:true,ticks:{color:"#91a0b5",font:{size:9}},grid:{color:"#26364a"}}},...options}});
  }
  function update(){
    try{
      $("errorMessage").textContent="";
      const config=currentConfig(), edges=parseEdges(), rows=prepareRows();
      rows.forEach(r=>r.score=CreditScoring.scoreFromPd(r.pd,config));state.rows=rows;
      $("baseScoreValue").textContent=fmt(config.baseScore);$("baseOddsValue").textContent=fmt(config.baseOdds)+" : 1";$("pdoValue").textContent=fmt(config.pdo);
      $("referencePd").textContent=pct(CreditScoring.referencePd(config.baseOdds),2);
      const s=CreditDiagnostics.summary(rows.map(r=>r.score));
      $("meanScore").textContent=fmt(s.mean,1);$("medianScore").textContent=fmt(s.median,1);$("stdScore").textContent=fmt(s.std,1);
      const pdHist=CreditDiagnostics.histogram(rows.map(r=>r.pd*100),35), scoreHist=CreditDiagnostics.histogram(rows.map(r=>r.score),35);
      chart("pdChart","bar",pdHist.labels.map(v=>v.toFixed(1)+"%"),[{label:"Accounts",data:pdHist.counts,backgroundColor:"#56bfd0",borderRadius:3}],{plugins:{legend:{display:false}}});
      chart("scoreChart","bar",scoreHist.labels.map(v=>fmt(v,0)),[{label:"Accounts",data:scoreHist.counts,backgroundColor:"#8b7cff",borderRadius:3}],{plugins:{legend:{display:false}}});
      const bands=CreditDiagnostics.bandSummary(rows,edges,state.hasBad);
      makeTable("bandsTable",["Score band","Accounts","Population %","Min score","Max score",...(state.hasBad?["Bad count","Bad rate %"]:[])],bands.map(b=>[b.band,fmt(b.count),fmt(b.pct,2)+"%",fmt(b.min,1),fmt(b.max,1),...(state.hasBad?[fmt(b.badCount),b.badRate===null?"—":fmt(b.badRate,2)+"%"]:[])]));
      const scenarios=[{name:"Current",odds:config.baseOdds,pdo:config.pdo},{name:"Odds 49 / PDO 20",odds:49,pdo:20},{name:"Odds 32.33 / PDO 20",odds:32.33,pdo:20},{name:"Odds 120 / PDO 20",odds:120,pdo:20},{name:"Odds 49 / PDO 30",odds:49,pdo:30}];
      const scenarioValues=scenarios.map(sc=>rows.map(r=>CreditScoring.scoreFromPd(r.pd,{...config,baseOdds:sc.odds,pdo:sc.pdo})));
      const allScores=scenarioValues.flat(), minScore=Math.min(...allScores), maxScore=Math.max(...allScores), binCount=30, binWidth=(maxScore-minScore||1)/binCount;
      const labels=Array.from({length:binCount},(_,i)=>fmt(minScore+binWidth*(i+.5),0));
      const datasets=scenarioValues.map((vals,i)=>{const counts=Array(binCount).fill(0);vals.forEach(v=>counts[Math.min(binCount-1,Math.floor((v-minScore)/binWidth))]++);return {label:scenarios[i].name,data:counts,borderColor:["#b6a9ff","#55c6d8","#e6a85b","#e47f9d","#83c995"][i],backgroundColor:"transparent",borderWidth:2,tension:.2,pointRadius:0};});
      chart("compareChart","line",labels,datasets,{scales:{x:{title:{display:true,text:"Credit score (shared bins)",color:"#91a0b5"},ticks:{color:"#91a0b5",maxTicksLimit:8},grid:{color:"#26364a"}},y:{title:{display:true,text:"Accounts",color:"#91a0b5"},beginAtZero:true,ticks:{color:"#91a0b5"},grid:{color:"#26364a"}}}});
      makeTable("scenarioTable",["Scenario","Base Odds","PDO","Reference PD"],scenarios.map(sc=>[sc.name,fmt(sc.odds,2)+":1",fmt(sc.pdo),pct(1/(1+sc.odds),2)]));
      const preview=rows.slice(0,100), keys=Object.keys(state.sourceRows[0]||{});
      makeTable("dataTable",[...keys,"score"],preview.map(r=>[...keys.map(k=>r[k]),fmt(r.score,+$("precision").value)]));
      $("rowCount").textContent=fmt(rows.length)+" rows · "+(state.hasBad?"bad labels included":"no bad labels");
    }catch(err){$("errorMessage").textContent=err.message;}
  }
  function download(name,content){const blob=new Blob(["\ufeff"+content],{type:"text/csv;charset=utf-8;"});const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);}
  function csv(rows){return rows.map(r=>r.map(v=>'"'+String(v??"").replace(/"/g,'""')+'"').join(",")).join("\r\n");}
  $("csvFile").addEventListener("change",e=>{
    const file=e.target.files[0];if(!file)return;
    Papa.parse(file,{header:true,skipEmptyLines:true,dynamicTyping:false,complete:r=>{try{if(r.errors.length)throw new Error(r.errors[0].message);const cols=r.meta.fields||[];if(!cols.length)throw new Error("Could not read CSV headers.");loadRows(r.data,cols,file.name);}catch(err){$("errorMessage").textContent=err.message;}},error:err=>$("errorMessage").textContent=err.message});
  });
  ["baseScore","baseOdds","pdo","precision","bandEdges","pdColumn","badColumn"].forEach(id=>$(id).addEventListener("input",update));
  document.querySelectorAll('input[name="pdFormat"]').forEach(el=>el.addEventListener("change",update));
  $("demoButton").addEventListener("click",()=>{const rows=makeDemo();loadRows(rows,Object.keys(rows[0]),"Synthetic demo · 10,000 rows");$("badColumn").value="";});
  $("downloadData").addEventListener("click",()=>{if(!state.rows.length)return;const keys=Object.keys(state.sourceRows[0]||{});download("scored_portfolio.csv",csv([ [...keys,"score"],...state.rows.map(r=>[...keys.map(k=>r[k]),r.score]) ]));});
  $("downloadBands").addEventListener("click",()=>{try{const bands=CreditDiagnostics.bandSummary(state.rows,parseEdges(),state.hasBad);const headers=["score_band","account_count","population_pct","min_score","max_score",...(state.hasBad?["bad_count","bad_rate_pct"]:[])];download("score_band_summary.csv",csv([headers,...bands.map(b=>[b.band,b.count,b.pct,b.min,b.max,...(state.hasBad?[b.badCount,b.badRate]:[])])]));}catch(e){$("errorMessage").textContent=e.message;}});
  const demo=makeDemo();loadRows(demo,Object.keys(demo),"Synthetic demo · 10,000 rows");
})();