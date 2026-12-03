// Lab tool (v4.17.1), never run by the daily job. Floor chances the way the app computes them: engine.js NB with the model's own dispersion.
// Run from pipeline/: node floor_calib.js, then python3 floor_calib.py. Reads out/data.json and out/audit.json, writes out/floors.json.
const E=require('./engine.js'), fs=require('fs');
const D=JSON.parse(fs.readFileSync('/home/claude/props/out/data.json')), A=JSON.parse(fs.readFileSync('/home/claude/props/out/audit.json'));
const disp=D.NBA.model.disp;
const FL={pts:[10,12,15,18,20,25],reb:[4,6,8,10,12],ast:[4,6,8],pra:[20,25,30,35],ra:[6,8,10],pr:[15,20,25,30]};
const sf=(mu,mk,f)=>{const d=E.pmf(mu,E.nbK(mu,disp[mk][0],disp[mk][1])); let s=0; for(let i=f;i<d.length;i++) s+=d[i]; return s;};
const out=[];
for(const k in A){ const r=A[k]; if(r.lg!=='NBA'||r.side!=='Over'||!FL[r.mkt]) continue;
  const m1=(r.cen||1)*r.mu, m2=r.muf!=null?r.muf:null;
  out.push({k,date:r.date,mkt:r.mkt,line:r.line,res:r.result,mu:r.mu,cen:r.cen||1,muf:m2,p:r.p,p0:r.p0,win:r.win,ver:r.ver||null,
    fl:FL[r.mkt].filter(f=>f<r.line).map(f=>[f,sf(r.mu,r.mkt,f),sf(m1,r.mkt,f),m2!=null?sf(m2,r.mkt,f):null])}); }
fs.writeFileSync("/home/claude/props/out/floors.json",JSON.stringify(out)); console.log('rows',out.length);
