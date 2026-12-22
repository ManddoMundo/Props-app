const E=require('./engine.js'); const fs=require('fs'); const O='/home/claude/props/out/';
const D=JSON.parse(fs.readFileSync(O+'data.json'));
let worst=0,n=0; const W={}, miss={NFL:0,NBA:0};      // v4.33.0: players the app projects and the model file lacks, counted, printed last
const rel=(d,c)=>Number.isFinite(d)?d/Math.max(1,c):99;      // v4.33.0: a value that is not a number is the worst case, not a pass
      // v4.14.2: W remembers the row behind each league's worst number
{ const L=D.NFL, chk=JSON.parse(fs.readFileSync(O+'nfl_check.json'));
  for(const s of L.sides){ const r=E.nflSide(L.model,s,L.players.filter(p=>p.team===s.team),p=>p.active);
    for(const id in r){ const c=chk[id]; if(!c){miss.NFL++;continue;} for(const k in c){ const jv = k==='f_pass'?r[id].parts.att : k==='f_rush'?r[id].parts.car : r[id].mu[k]; const d=Math.abs(jv-c[k]); const rd=rel(d,c[k]); if(rd>worst){worst=rd; W.NFL=[id,k,s.team,jv,c[k]];} n++; } } }
  console.log('NFL checked',n,'worst rel diff',worst.toExponential(2), 'py rows',Object.keys(chk).length); }
worst=0;n=0;
{ const L=D.NBA, chk=JSON.parse(fs.readFileSync(O+'nba_check.json'));
  for(const s of L.sides){ const r=E.nbaSide(L.model,s,L.players.filter(p=>p.team===s.team),p=>p.active);
    for(const id in r){ const c=chk[s.game+'|'+id]; if(!c){miss.NBA++;continue;} for(const k in c){ const v=k==='mn'?r[id].parts.mn:r[id].mu[k]; const d=Math.abs(v-c[k]); const rd=rel(d,c[k]); if(rd>worst){worst=rd; W.NBA=[id,k,s.team,v,c[k],s.game];} n++; } } }
  console.log('NBA checked',n,'worst rel diff',worst.toExponential(2),'py rows',Object.keys(chk).length); }
// distribution sanity vs known values: Poisson-like and NB
const d=E.pmf(24.3,E.nbK(24.3,-2.73,1.69)); const s=E.split(d,24.5); console.log('pmf sum',d.reduce((a,b)=>a+b,0).toFixed(6),'mean',d.reduce((a,b,i)=>a+b*i,0).toFixed(3),s, 'fair',E.fairLine(d), 'ev -110 @55%',E.ev(.55,.45,-110).toFixed(4),'amer .6',E.amer(.6),'dec +150',E.dec(150));
// v4.14.2: name the row behind each worst number, so a failed check says who and where. Printed last: the job reads the first two lines.
for(const lg of ['NFL','NBA']){ const w=W[lg]; if(!w) continue; const L=D[lg], p=(L.players||[]).find(x=>String(x.id)===String(w[0])), g=w[5]&&(L.games||[]).find(x=>x.id===w[5]);
  console.log(lg,'worst row:',p?p.name:w[0],w[2],g?g.day+' '+g.away+'@'+g.home:'',w[1],'app',Number(w[3]).toFixed(3),'model',w[4]); }
for(const lg of ['NFL','NBA']) if(miss[lg]) console.log('not checked',lg,miss[lg],'players the app projects have no row in the model file');
