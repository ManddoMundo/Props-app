/* ==========================================================================
   Fair Line: college basketball (v4.11.0; a league on the switch since v4.12.0). Men's college basketball: a tracked picker and a paper test. DISPLAY ONLY.
   Nothing here is staked, and nothing here reads or changes the desk, the pick policy or history.json.
   The numbers come from research/cbb.json (cbb.py, built in the daily job), fetched when the page first opens.
   Poured into the page by build.py at the CBB placeholder, inside the page's own script, so it uses the page's helpers
   (esc, lineTxt, odds, vcrHtml, placeSeg, segPress, RM, jbRun, teamLogoUrl, lum).
   ========================================================================== */
const CBB = { st: 'idle', d: null, T: {} };
function cbLoad() {
  if (CBB.st !== 'idle') return;      // an error stays an error until Try again is pressed (v4.12.1: it used to refetch without end)
  CBB.st = 'loading';
  fetch('research/cbb.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); }).then(d => {
    CBB.d = d; CBB.T = Object.fromEntries((d.teams || []).map(t => [t.id, t])); CBB.st = 'ready';
  }).catch(() => { CBB.st = 'error'; }).then(() => { if (S.lg === 'CBB') render(); });
}
const cbT = id => CBB.T[id] || { id, n: 'Team ' + id, ab: '?', c: '#566559', c2: '#e6eddb', rk: 999, O: 0, D: 0, T: 0, H: 0, net: 0, o: 0, d: 0, tp: 0, sos: null, mm: 0, mt: 0, xm: 0, xv: 0, gp: 0, w: 0, l: 0, out: [] };      // v4.17.0: net, o, d, tp added, so a team missing from the file draws as zeros and no page stops
const cbHex = (c, d) => /^#[0-9a-f]{6}$/i.test(c || '') ? c : d;      // colours come from a data file: only a plain hex colour is ever written into a style
const cbTc = t0 => { const t = { c: cbHex(t0.c, '#566559'), c2: cbHex(t0.c2, '#e6eddb') }, tn = lum(t.c) < .3 ? '#ffffff' : '#111111';
  return `--t1:${t.c};--t2:${t.c2};--tn:${tn};--to:${Math.abs(lum(t.c2) - lum(tn)) < .25 ? 'transparent' : t.c2}`; };
/* the team badge: the same piece the pro pages use (logo by ESPN team id when logos are on, the colour crest with the school's
   short name when a logo cannot load) */
const cbBadge = (t, k) => { const n = String(t.ab || '').slice(0, 4), fs = n.length > 3 ? 9.5 : n.length > 2 ? 12.5 : 15.5, url = teamLogoUrl('CBB', String(t.id));
  const img = url ? `<img src="${url}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onload="flLogoOk()" onerror="flLogoErr(this)">` : '';
  return `<span class="bdg nba${k ? ' z-' + k : ''}${url ? ' has-img' : ''}" style="${cbTc(t)}" aria-hidden="true">${img}<svg viewBox="0 0 40 40"><circle class="bo" cx="20" cy="20" r="19"/><circle class="bi" cx="20" cy="20" r="15.6"/><path class="bs" d="M6.5 13.5Q20 19 33.5 13.5M6.5 26.5Q20 21 33.5 26.5" opacity=".55"/><text x="20" y="${n.length > 3 ? 23.6 : 25.4}" font-size="${fs}"${n.length > 3 ? ' textLength="26" lengthAdjust="spacingAndGlyphs"' : ''}>${esc(n)}</text></svg></span>`; };
const cbPc = x => Math.round(x * 100) + '%';
const cbPcA = wp => (100 - Math.round(wp * 100)) + '%', cbPcF = wp => wp >= .5 ? cbPc(wp) : cbPcA(wp);      // the two sides always add to 100
const cbPhi = x => { const t = 1 / (1 + .3275911 * Math.abs(x) / Math.SQRT2), y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - .284496736) * t + .254829592) * t * Math.exp(-x * x / 2); return x >= 0 ? .5 + y / 2 : .5 - y / 2; };
const cbToday = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());      // the slate runs on Eastern time, wherever the phone is
const cbMD = (x, o) => x ? new Date(x + 'T12:00:00').toLocaleDateString('en-US', o || { month: 'short', day: 'numeric' }) : '';
const cbDay = d => { const t = new Date(d + 'T12:00:00'), n = new Date(cbToday() + 'T12:00:00'); const k = Math.round((t - n) / 864e5);
  return k === 0 ? 'Today' : k === 1 ? 'Tomorrow' : k === -1 ? 'Yesterday' : t.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }); };
const cbTime = s => { if (!s) return ''; const [h, m] = s.slice(11).split(':').map(Number); return `${(h + 11) % 12 + 1}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'} ET`; };
const cbSp = (g, side, line) => `${esc(cbT(side === 'h' ? g.h : g.a).n)} ${lineTxt(side === 'h' ? line : -line)}`;      // the spread as that side takes it
const cbRule = g => !g.nu && g.day.slice(5, 7) !== '11';      // the paper rule covers home-court games from December on
/* any two teams: the same sums cbb.py does, with today's ratings. site: 1 = b at home, 0 = neutral floor, -1 = a at home */
function cbCalc(a, b, site) {
  const k = CBB.d.k; let H = b, A = a, s = site; if (site < 0) { H = a; A = b; s = 1; }
  const eh = k.mu + H.O + A.D + (k.h + H.H) * s, ea = k.mu + A.O + H.D - (k.h + H.H) * s, pp = k.muT + H.T + A.T, rm = (eh - ea) * pp / 100, rt = (eh + ea) * pp / 100;
  const p0 = k.mc[0] + k.mc[1] * rm + k.mc[2] * rm / (1 + Math.min(H.gp, A.gp) / 4) + k.mc[3] * (H.xm - A.xm) + k.mc[4] * (H.xv - A.xv) + k.mc[5] * (H.mm - A.mm);
  /* v4.28.0 the favourite-size curve, the same one cbb.py applies (fav_curve). A file from before it has no k.fc and is read as it was. */
  const fc = k.fc, ab = Math.abs(p0), cl = (v, lo, hi) => Math.min(Math.max(v, lo), hi);
  const p = !fc ? p0 : fc.c[0] + fc.c[1] * s + Math.sign(p0) * (fc.c[2] * Math.min(ab, fc.k[0]) + fc.c[3] * cl(ab - fc.k[0], 0, fc.k[1] - fc.k[0]) + fc.c[4] * cl(ab - fc.k[1], 0, fc.k[2] - fc.k[1]) + fc.c[5] * Math.max(ab - fc.k[2], 0));
  const pt = k.tc[0] + k.tc[1] * rt + k.tc[2] * (H.mt + A.mt), wpH = cbPhi(p / k.sd);
  const r = { ph: (pt + p) / 2, pa: (pt - p) / 2, p, pt, wpH };
  return site < 0 ? { sa: r.ph, sb: r.pa, mb: -p, pt, wb: 1 - wpH } : { sa: r.pa, sb: r.ph, mb: p, pt, wb: wpH };      // from b's side: margin and chance to win
}

/* v4.15.0: the cheer squad on the baseline, drawn flat like the desk anchors, in the home team's colours. Two poses, swapped on a beat. */
function cbCheer(t) {
  const c = cbHex(t.c, '#566559'), c2 = cbHex(t.c2, '#e6eddb'), ol = 'stroke="rgba(255,255,255,.55)" stroke-width=".9" stroke-linejoin="round"';
  const fig = (x, skin, hair, k) => { const pom = (px, py) => `<circle cx="${px}" cy="${py}" r="8.5" fill="${c2}" stroke="${c}" stroke-width="2.4" stroke-dasharray="2.6 2.2"/><circle cx="${px}" cy="${py}" r="3" fill="${c}"/>`;
    return `<g class="ch-b ch${k}"><path d="M${x - 6} 74L${x - 7} 100M${x + 6} 74L${x + 7} 100" stroke="${skin}" stroke-width="5" stroke-linecap="round"/><path d="M${x - 12} 100h9v5h-10zM${x + 3} 100h9l1 5h-10z" fill="#f3f1ea"/>
      <path d="M${x - 8} 96h4v5h-4zM${x + 4.5} 96h4v5h-4z" fill="#f3f1ea"/><path d="M${x - 8} 97.5h4M${x + 4.5} 97.5h4" stroke="${c}" stroke-width="1"/>
      <path d="M${x - 12} 60h24l6 18h-36z" fill="${c}" ${ol}/><path d="M${x - 6} 61l-4 12M${x} 61v12M${x + 6} 61l4 12" stroke="rgba(0,0,0,.28)" stroke-width="1"/><path d="M${x - 16.8} 73h33.6l1.2 5h-36z" fill="${c2}"/>
      <path d="M${x - 10} 38h20l2 23h-24z" fill="${c}" ${ol}/><path d="M${x - 8} 44l8 7 8-7" stroke="${c2}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
      <g class="ch-al" style="transform-origin:${x - 9}px 41px"><path d="M${x - 9} 41L${x - 23} 23" stroke="${skin}" stroke-width="5" stroke-linecap="round"/>${pom(x - 27, 17)}</g>
      <g class="ch-ar" style="transform-origin:${x + 9}px 41px"><path d="M${x + 9} 41L${x + 23} 23" stroke="${skin}" stroke-width="5" stroke-linecap="round"/>${pom(x + 27, 17)}</g>
      <rect x="${x - 3}" y="31" width="6" height="8" fill="${skin}"/><circle cx="${x}" cy="23" r="11" fill="${skin}"/>
      <path d="M${x - 11} 22Q${x - 10} 9 ${x} 9Q${x + 11} 9 ${x + 11} 22Q${x + 6} 15 ${x} 15Q${x - 6} 15 ${x - 11} 22Z" fill="${hair}"/><path d="M${x + 8} 12Q${x + 21} 9 ${x + 19} 28Q${x + 15} 21 ${x + 10} 19Z" fill="${hair}"/><path d="M${x + 9} 13l-4-4v7zM${x + 9} 13l5-4v7z" fill="${c2}" stroke="rgba(0,0,0,.3)" stroke-width=".5"/>
      <circle cx="${x - 7}" cy="27.5" r="2" fill="#e0685a" opacity=".5"/><circle cx="${x + 7}" cy="27.5" r="2" fill="#e0685a" opacity=".5"/><circle cx="${x - 4}" cy="24" r="1.5" fill="#1a1410"/><circle cx="${x + 4}" cy="24" r="1.5" fill="#1a1410"/><path d="M${x - 4} 28.5Q${x} 33 ${x + 4} 28.5" stroke="#5a2a1d" stroke-width="1.6" fill="none" stroke-linecap="round"/></g>`; };
  return `<div class="cb-cheer"><svg viewBox="0 0 150 108" aria-hidden="true">${fig(42, '#c98e62', '#2b1d14', 1)}${fig(108, '#8a5a3c', '#1a1410', 2)}<g transform="translate(75 96)"><path d="M-9 0l15-6v16l-15-5z" fill="${c}" ${ol}/><path d="M6-6l3-1v18l-3-1z" fill="${c2}"/><path d="M-9 0h-3v5h3z" fill="#f3f1ea"/><path d="M-3 1l6-2" stroke="${c2}" stroke-width="1.6" stroke-linecap="round"/></g></svg></div>`;
}
function cbMast(d, sub) {
  const g = (d.games || []).find(x => x.gotd) || (d.games || []).find(x => !x.done) || (d.games || [])[0];
  let cheer = '', art = '<i class="gm-beam b1"></i><i class="gm-beam b2"></i><div class="gm-scene cb-scene"><div class="jb"><div class="jb-hd"><span>COLLEGE</span></div></div></div>';
  if (g) { const a = cbT(g.a), h = cbT(g.h), sc = g.done && g.fs ? g.fs : [g.sa, g.sh], fa = sc[0] > sc[1], n = v => S.enter && !RM() ? '00' : String(Math.round(v)).padStart(2, '0');
    const tk = [g.bs != null ? `BOOK ${g.bs <= 0 ? h.ab : a.ab} ${lineTxt(-Math.abs(g.bs))}` : '', `MODEL ${g.p >= 0 ? h.ab : a.ab} -${Math.abs(g.p).toFixed(1)}`, `TOTAL ${g.pt.toFixed(1)}`, `${g.wp >= .5 ? h.ab : a.ab} ${cbPcF(g.wp)} TO WIN`, 'TRACKED, NO STAKE'].filter(Boolean).join('  ·  ');
    const row = (t, v, k) => `<div class="jb-t${(k === 0) === fa ? ' fav' : ''}" style="${cbTc(t)};--j:${k}">${cbBadge(t, 'sb')}<b>${esc(t.ab)}${t.rk <= 25 ? `<small>#${t.rk}</small>` : ''}</b><span class="jb-n" data-to="${Math.round(v)}">${n(v)}</span></div>`;
    art = `<i class="gm-beam b1"></i><i class="gm-beam b2"></i><div class="gm-scene cb-scene"><div class="jb"><div class="jb-hd"><span>${g.gotd ? 'GAME OF THE DAY' : new Date(g.day + 'T12:00:00').toLocaleDateString('en-US', { weekday: 'short' }).toUpperCase()}</span><span class="jb-clk">${g.done ? 'FINAL' : 'PROJ. FINAL'}</span></div>
      ${row(a, sc[0], 0)}${row(h, sc[1], 1)}<div class="jb-tk"><span>${esc(tk)}  ·  ${esc(tk)}</span></div></div></div>`; cheer = cbCheer(h); }
  return `<header class="mast m-games lg-nba m-cbb${S.enter ? ' in' : ''}"><div class="mast-art" aria-hidden="true">${art}</div>${cheer}<div class="mast-t"><span class="mast-k">College basketball</span><h1>${({ desk: "The college desk", props: "College props", slate: "College hoops", rank: "Power rankings", mu: "Matchup", paper: "Paper test" })[cbView()]}</h1><p>${sub}</p></div></header>`;
}
const cbTick = (n, lbl, sub, cls) => `<div class="cb-sc${cls ? ' ' + cls : ''}"><small>${lbl}</small><b>${n}</b><em>${sub}</em></div>`;
/* v4.15.0: the college stat board. A lit gym board with four cells, in place of the pro side's TV. */
const cbBoard = cells => `<div class="cb-sb" role="group" aria-label="College record"><div class="cb-sb-hd"><span>Season board</span><span>Tracked · no stake</span></div><div class="cb-sb-g">${cells}</div></div>`;
const cbNote = (txt, go, lab) => `<aside class="cb-note"><small>On this page</small><p>${txt}</p>${go ? `<button class="cb-note-go" data-go="${go}">${lab}</button>` : ''}</aside>`;
const cbSeg = (key, lab, opts, cur) => `<div class="hrk-r"><small>${lab}</small><div class="hrk-sc"><div class="seg so" data-seg="cb-${key}" role="group" aria-label="${lab}"><span class="seg-ink" aria-hidden="true"></span>${opts.map(([v, n]) => `<button data-cb="${key}:${v}" aria-pressed="${String(cur) === String(v)}">${esc(n)}</button>`).join('')}</div></div></div>`;

/* v4.12.0: college is a league on the switch. The five sections stay; each one opens the college page that belongs there. */
const CB_SECS = { today: [['desk', 'The desk']], props: [['board', 'Props']], games: [['games', 'Games']], research: [['research', 'Rankings'], ['sim', 'Matchup']], record: [['grec', 'Paper test']] };
const CB_SUB = { today: "Today's prop picks", props: 'Player props', games: 'College slate', research: 'Rankings · Matchup', record: 'Paper test' };
const CB_FIRST = 4;      // v4.22.0: the college Desk shows the first four picks; one key shows the rest (a Saturday made the page 15,000 pixels long). v4.27.0: the picks are player props
const cbTab = t => ({ parlay: 'board', stress: 'research', ledger: 'grec', book: 'grec', model: 'grec' })[t] || t;
const cbView = () => ({ desk: 'desk', board: 'props', games: 'slate', research: 'rank', sim: 'mu', grec: 'paper' })[S.tab] || 'slate';
function cbRender() {
  S.tab = cbTab(S.tab); S.memo = null; $('#main').dataset.tab = S.tab; cbLoad();
  const d = CBB.d, sg = (k, v) => `<span class="sc"><small>${k}</small><b>${esc(v)}</b></span>`, md = x => new Date(x + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  if (d) { const days = [...new Set(d.games.filter(g => !g.done).map(g => g.day))].sort(), today = String(d.built).slice(0, 10) === cbToday();
    const slate = !days.length ? 'No games' : days.length > 1 ? `${md(days[0])} to ${md(days[days.length - 1]).replace(/^\D+ /, m => days[0].slice(5, 7) === days[days.length - 1].slice(5, 7) ? '' : m)}` : md(days[0]);
    const tm = (today ? 'Today ' : md(String(d.built).slice(0, 10)) + ', ') + cbTime(String(d.built).replace(' ', 'T'));
    const oldH = (Date.now() - new Date(DATA.built.replace(' UTC', 'Z').replace(' ', 'T'))) / 36e5, old = oldH > 40 ? Math.floor(oldH / 24) + ' day' + (oldH >= 48 ? 's' : '') : '';      // v4.33.0: college says it is stale, like the NBA and NFL
    $('#stamp').innerHTML = (old ? `<span class="sc bad"><small>Stale</small><b>${old}</b></span>` : '') + sg('Slate', slate) + sg('Stats through', cbMD(d.through, { weekday: 'short', month: 'short', day: 'numeric' }) || 'No games yet') + sg('Updated', tm);
    $('#stamp').setAttribute('aria-label', `College slate ${slate}, stats through ${d.through}, updated ${tm}`);
  } else { $('#stamp').innerHTML = sg('Slate', 'College') + sg('Updated', CBB.st === 'error' ? 'Not loaded' : 'Loading'); }
  const sc = secOf(S.tab); SLAST[sc] = S.tab; document.querySelectorAll('#tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.sec === sc));
  const sn = $('#subnav'), P = CB_SECS[sc]; sn.hidden = P.length < 2; sn.innerHTML = P.length < 2 ? '' : P.map(([t, n]) => `<button data-go="${t}" aria-pressed="${t === S.tab}">${n}</button>`).join('');
  document.documentElement.style.setProperty('--top-h', topH() + 'px'); if (!srF) srF = requestAnimationFrame(scrollVars);
  placeInk(); requestAnimationFrame(edgeFade);
  refreshMain(); showMemo(); simStop();
  { const t = $('#tray'); if (t) { t.hidden = true; document.body.classList.remove('has-tray'); } }      // the watch list belongs to the pro props
  S.fresh = false; S.enter = false;
  requestAnimationFrame(() => cbbAfter(false));
}
function cbbHtml() {
  if (CBB.st !== 'ready') { cbLoad();
    return `<header class="mast m-games lg-nba m-cbb${S.enter ? ' in' : ''}"><div class="mast-art" aria-hidden="true"><i class="gm-beam b1"></i><i class="gm-beam b2"></i></div><div class="mast-t"><span class="mast-k">College basketball</span><h1>College hoops</h1><p>${CBB.st === 'error' ? 'The college file did not load.' : 'Loading the college slate'}</p></div></header>
      <p class="prose">${CBB.st === 'error' ? 'The college numbers come with the next daily build.' : 'One moment.'}</p>${CBB.st === 'error' ? '<button class="pv-link" data-cb="retry:1"><b>Try again</b><span>Reload</span></button>' : ''}`; }
  const d = CBB.d, H = S.cb = S.cb || {}, R = d.rec || {}, P = d.paper || {}, am = P.am || {}, G = d.games || [], view = cbView();
  H.only = H.only === 'pick' ? 'all' : H.only || 'all'; H.sort = H.sort || 'time'; cbpLoad(); const K = cbPkOf();
  const days = [...new Set(G.map(g => g.day))].sort(), today = cbToday();
  const live = days.includes(today) ? today : (days.find(x => G.some(g => g.day === x && !g.done)) || days[days.length - 1]);
  if (!days.includes(H.day)) H.day = live;
  const nUp = G.filter(g => !g.done).length;
  const tv = side => `<section class="wr gpw fr2 cb-top" aria-label="College picker record">${view === 'slate' ? '' : cbBoard(cbTick(R.win != null ? R.win.toFixed(1) + '%' : 'New', 'Winners, this season', R.fav != null ? `the favourite ${R.fav}% · ${R.n} games` : `${R.n || 0} games`)
    + cbTick(R.miss_l != null ? R.miss_l.toFixed(2) : R.miss != null ? R.miss.toFixed(2) : 'New', 'Avg miss, points', R.miss_c != null ? `the closing line ${R.miss_c.toFixed(2)}` : 'on the final margin')
    + cbTick(cbWL(K.pk), 'Prop picks, on paper', K.pk && K.pk.w + K.pk.l ? `${cbUn(K.pk.units)} · ${K.pk.open || 0} open` : K.has ? `${(K.pk && K.pk.open) || 0} open · graded each morning` : 'counted from the next run', 'show')
    + cbTick(K.sh.n ? `${K.sh.w}-${K.sh.l}` : 'New', 'Every prop line', K.sh.n ? `the model\u2019s side · ${cbUn(K.sh.units)}` : 'logged once, graded each morning'))}${view === 'slate' ? `<div class="hrk" role="group" aria-label="Slate filters">${cbSeg('day', 'Day', days.map(x => [x, cbDay(x) + (G.some(g => g.day === x && !g.done) ? '' : ' finals')]), H.day)
    + cbSeg('only', 'Show', [['all', 'All'], ['off', '2+ off'], ['top', 'Top 25']], H.only) + cbSeg('sort', 'Order', [['time', 'Tip-off'], ['gap', 'Biggest gap'], ['best', 'Best teams']], H.sort)}</div>` : `<div class="cb-side">${side || ''}</div>`}</section>`;
  const how = `<details class="prose scr cb-how"><summary>The full method, and how far to trust it</summary>
      <p class="mut">A <b>tracked picker</b> for men's college basketball. It rates every Division I team from this season's games (offense, defense and pace, adjusted for opponent and site), starts each team from last season and its roster, takes shooting luck out, and reads who sat out a team's last game. It projects every game and is graded on every game. <b>Nothing here is staked</b> and none of it reaches the pro desk.</p>
      <p class="mut"><b>How it tested.</b> On ten seasons of closing lines it lands within about a tenth of a point of the line on the final margin and picks winners about as often as the favourite. It did <b>not</b> beat the closing spread by enough to bet: ${esc(d.test.clean)} (${d.test.clean_pct}%) on the one season held back for a clean test, where a bet at -110 needs 52.4%. Totals showed nothing, so totals here are projections only.</p>
      <p class="mut"><b>Why spread picks are off the page.</b> The game model is being reworked (Dec 19). This season its side is level with a coin flip against the closing spread, and the live paper test of its ${d.k.gap}-point rule lost at the late morning line. The test keeps logging every day so nothing is lost, and spread picks return only if a new version passes a test written down first. Until then the picks on the college Desk are player props.</p></details>`;
  if (view === 'props') return cbProps(d, H);
  if (view === 'desk') { const T = G.filter(g => g.day === live), gd = T.find(g => g.gotd), X = cbPkDesk(d, live, T);
    return `${cbMast(d, `${cbDay(live)} · ${T.length} games · ${X.n} prop pick${X.n === 1 ? '' : 's'} · tracked, no stake`)}${tv(X.chips)}
      ${X.body}
      <button class="pv-link" data-go="board"><b>Every prop line the books posted</b><span>Props</span></button>
      ${gd && !gd.done ? `<div class="gpl cb-gdl">${cbCard(gd, 0)}</div>` : ''}
      <button class="pv-link" data-go="games"><b>All ${T.length} games on the slate</b><span>Games</span></button>
      ${siteRowHtml()}
      ${cbNote(`Prop picks are player prop lines where the model rates its side ${K.pk ? Math.round(K.pk.gap * 100) : 10}% or more above the books. Each is logged once at the first line seen and never changed. The grade is the size of that gap: A from 10%, AA from 15%, AAA from 20%, staked at half a unit, three quarters and one unit on paper. Spread picks are off the page while the game model is reworked. College is still in testing and no money is staked.`, 'grec', 'The record and the method')}`; }
  if (view === 'rank') return `${cbMast(d, `${d.teams.length} teams · ratings through ${esc(cbMD(d.through))}`)}${cbRank(d, H)}`;
  if (view === 'mu') return `${cbMast(d, 'Any two teams, on either floor')}${cbMatch(d, H)}`;
  if (view === 'paper') return `${cbMast(d, 'Player prop picks on paper, graded A to AAA and staked by grade')}${tv(cbPkRule())}${cbPropsRec()}${cbSeason(d)}
    <details class="prose scr cb-how cb-spt"><summary>The spread test, off the page while the model is reworked</summary>${cbRuleTxt(d)}${cbPaper(d)}</details>${how}`;
  return `${cbMast(d, `${nUp} games to come · tracked, no stake`)}${tv()}${cbSlate(d, H)}
    ${cbNote(`Every Division I game on the slate with the model\u2019s projected score, spread, total and chance to win. A game tagged \u201coff\u201d sits ${d.k.gap} or more points from the book\u2019s spread. Spreads and totals here are projections only: no game is picked while the game model is reworked.`, 'sim', 'Compare any two teams')}`;
}
/* ---------- v4.14.0 college player props: every line the books post, priced by the player model. Tracked on paper only. ---------- */
const CBP = { st: 'idle', d: null };
function cbpLoad() { if (CBP.st !== 'idle') return; CBP.st = 'loading';
  fetch('research/cbb_props.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); }).then(d => { CBP.d = d; CBP.st = 'ready'; }).catch(() => { CBP.st = 'error'; })
    .then(() => { if (S.lg === 'CBB' && (S.tab === 'board' || S.tab === 'grec' || S.tab === 'desk' || S.tab === 'games')) cbPaint(S.tab === 'board'); }); }
/* v4.27.0 college prop picks. While the spread model is reworked the college Desk shows player prop picks in place of spread picks
   (Armanddo, Dec 19). A pick is a line the shadow book logged where the player model rates its own side CB_PK or more above the books'
   no-vig chance (cbb_pl.py PICK_GAP). Paper only: logged once at the first line seen, one unit, never changed, nothing staked. */
const cbPkOf = () => { const D = CBP.st === 'ready' ? CBP.d : null, sh = (D && D.shadow) || {}; return { D, sh, pk: sh.pk || null, P: (D && D.picks) || [], has: !!(D && D.picks) }; };
const cbUn = u => `${u >= 0 ? '+' : ''}${(+u).toFixed(2)} units`;
const cbWL = r => r && r.w + r.l ? `${r.w}-${r.l}` : 'New';
const cbPkRes = p => p.st === 'open' ? '' : p.st === 'void' ? '<span class="gp-tg">Void</span>' : p.st === 'push' ? '<span class="gp-tg">Push</span>' : `<span class="gp-tg ${p.won ? 'hit' : 'miss'}">${p.won ? 'Hit' : 'Miss'}</span>`;
const cbPkGame = (p, t) => { const [a, h] = String(p.tm || '').split(' @ '); return !h ? `${t.ab}${p.tm ? ' · ' + p.tm : ''}` : t.ab === h ? `${h} vs ${a}` : t.ab === a ? `${a} at ${h}` : `${t.ab} · ${p.tm}`; };
/* v4.30.0 the pick card as a ticket, with a grade and a paper stake (asked for by Armanddo, Dec 19: a grading system for unit betting, and a
   card that says plainly what the bet is). Top to bottom: who and when; THE BET in large type with its price and book; the grade and the
   stake; three labelled numbers (the model's chance, the books' chance with the house cut out, the gap between them); the projection
   against the line. The grade and stake come with the pick from cbb_pl.py (PICK_GRADES) and never change after it is logged. A pick
   logged before grades existed shows the grade its gap gives and the one flat unit it was tracked at. Display only. */
const CB_STK = { 1: 'One unit', 0.75: 'Three quarters of a unit', 0.5: 'Half a unit', 0.25: 'A quarter of a unit' };
const cbUnit = () => { const K = cbPkOf(); return (K.pk && K.pk.unit) || 25; };
const cbUs = u => `${u >= 0 ? '+' : '\u2212'}${Math.abs(u).toFixed(2)}u`;
function cbPkCard(p, i, pls) {
  const t = cbT(p.t), M = CB_MK[p.mk] || [p.mk, String(p.mk).toUpperCase()], mine = p.sd === 'o' ? p.po : 1 - p.po, bks = p.sd === 'o' ? p.nv : 1 - p.nv;
  const g = (CBB.d.games || []).find(x => x.id === p.g), pl = pls[p.pid] || { num: p.num != null ? p.num : '', pos: p.pos || '' };
  const when = p.st === 'open' ? (g && g.tip ? ` · ${cbTime(g.tip)}` : '') : '';
  const su = p.su || 0, stake = su ? (CB_STK[su] || `${su} units`) : 'One unit', usd = su ? `${money(su * cbUnit())} on paper` : 'flat, logged before grades';
  const res = p.st === 'open' ? '' : `<span class="cpk-res">${cbPkRes(p)}${p.y != null ? `<em>finished with ${p.y}</em>` : ''}${p.st === 'done' && p.u != null ? `<b class="${p.u >= 0 ? 'pos' : 'neg'}">${cbUs(su ? su * p.u : p.u)}</b>` : ''}</span>`;
  const cell = (l, v, c) => `<span class="cell"><small>${l}</small><span${c ? ` class="${c}"` : ''}>${v}</span></span>`;
  return `<article class="cbp cb-pk cpk${p.st === 'open' ? '' : ' fin'}${S.fresh && i < 12 ? ' in' : ''}" style="${cbTc(t)};--i:${i}"><header class="cbp-h">${cbJersey(t, pl)}<span class="cbp-n"><b>${esc(p.nm)}</b><em>${esc(cbPkGame(p, t))}${when}</em></span></header>
    <div class="cpk-bet"><span class="cpk-k"><small>The bet</small><b>${p.sd === 'o' ? 'Over' : 'Under'} ${p.l}</b><em>${M[0].toLowerCase()}</em></span><span class="cbp-x"><b>${odds(p.px)}</b><small>${esc(cbBk(p.bk))}</small></span></div>
    <div class="cpk-stk">${p.gr ? `<span class="seal sm g" aria-label="Grade ${esc(p.gr)}">${esc(p.gr)}</span>` : ''}<span class="cpk-u"><small>Stake</small><b>${stake}</b><em>${usd}</em></span>${res}</div>
    <div class="tk-cells k3 cpk-c">${cell("Model's chance", cbPc(mine))}${cell("Books' chance", cbPc(bks))}${cell('Gap', '+' + Math.floor(p.gap * 100 + 1e-6), 'pos')}</div>
    <p class="cpk-f">Model projects ${(+p.mu).toFixed(1)} against a line of ${p.l}</p></article>`;
}
function cbPkFold(L, key, word, pls) {
  return `<div class="dk-fold${S.unf[key] ? ' all' : ''}" data-fold="${key}"><div class="cbp-l cb-pkl">${L.map((p, i) => cbPkCard(p, i, pls).replace('<article class="', i >= CB_FIRST ? '<article class="xr ' : '<article class="')).join('')}</div>${L.length > CB_FIRST ? `<button type="button" class="more dk-unf" data-act="unfold" data-k="${key}" aria-expanded="${!!S.unf[key]}">${S.unf[key] ? 'Show fewer' : `Show all ${L.length} ${word}`}</button>` : ''}</div>`;
}
function cbPkDesk(d, live, T) {
  const K = cbPkOf(), gap = K.pk ? Math.round(K.pk.gap * 100) : 10, today = K.P.filter(p => p.d === live), prevDay = K.P.map(p => p.d).filter(x => x < live).sort().pop(), prev = prevDay ? K.P.filter(p => p.d === prevDay) : [];
  const pls = {}; if (K.D) for (const g of K.D.games || []) for (const pl of (g.hp || []).concat(g.ap || [])) pls[pl.pid] = pl;
  const nProp = K.D ? (K.D.games || []).filter(g => g.lined && g.day === live).length : 0, gr = prev.filter(p => p.st === 'done'), w = gr.filter(p => p.won).length;
  const chips = `<div class="gp-slate cb-sl"><span><small>Games</small><b>${T.length}</b></span><span><small>With props</small><b>${nProp}</b></span><span><small>Prop picks</small><b class="g">${today.length}</b></span>${K.pk && K.pk.w + K.pk.l ? `<span><small>Pick record</small><b>${K.pk.w}-${K.pk.l}</b></span>` : ''}${K.pk && K.pk.stk && K.pk.stk.w + K.pk.stk.l ? `<span><small>Staked</small><b class="${K.pk.stk.units >= 0 ? 'g' : ''}">${cbUs(K.pk.stk.units)}</b></span>` : ''}</div>
      <div class="wr-head cb-dh"><b>${!today.length ? 'No prop picks yet' : live < cbToday() ? 'The latest prop picks' : "Today's prop picks"}</b><span>first line seen · graded A to AAA · paper stakes</span></div>
      <p class="wr-src">${CBP.st === 'error' ? 'The props file did not load. It comes back with the next build.' : !K.D ? 'Loading the prop picks.' : !K.has ? 'Prop picks start with the next run of the day.' : today.length ? `Player prop lines where the model rates its side ${gap}% or more above the books. Biggest gaps first.` : nProp ? `No line today has the model ${gap}% or more above the books on its side.` : 'Books post college props on game day, for the bigger games. Picks are logged with the late morning and evening pulls, once, and never changed.'}</p>`;
  const last = prev.length ? `<div class="wr-head cb-dh"><b>Last time out</b><span>${esc(cbMD(prevDay, { weekday: 'short', month: 'short', day: 'numeric' }))}${gr.length ? ` · ${w}-${gr.length - w}` : ''}</span></div>${cbPkFold(prev, 'cb2', 'results', pls)}` : '';
  return { n: today.length, chips, body: `${today.length ? cbPkFold(today, 'cb', 'prop picks', pls) : ''}${last}` };
}
const CB_MK = { pts: ['Points', 'PTS'], reb: ['Rebounds', 'REB'], ast: ['Assists', 'AST'], fg3: ['Threes', '3PM'] };
const cbBk = b => ({ hardrockbet: 'Hard Rock', draftkings: 'DK', fanduel: 'FanDuel', betmgm: 'MGM', williamhill_us: 'Caesars', betrivers: 'BetRivers', fanatics: 'Fanatics', pinnacle: 'Pinnacle', novig: 'Novig', kalshi: 'Kalshi' })[b] || b;
const cbFair = p => { p = Math.min(.985, Math.max(.015, p)); return odds(p >= .5 ? Math.round(-100 * p / (1 - p)) : Math.round(100 * (1 - p) / p)); };
const cbJersey = (t, pl) => { const url = teamLogoUrl('CBB', String(t.id)), has = pl.num != null && pl.num !== '';
  return `<span class="jy${url ? ' jy-l' : ''}" style="${cbTc(t)}" aria-hidden="true"><svg viewBox="0 0 80 84">${JART.NBA}</svg><b${has ? '' : ' class="s"'}>${esc(has ? pl.num : pl.pos)}</b>${url ? `<span class="bdg has-img z-jy z-rm"><img src="${url}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onload="flLogoOk()" onerror="flLogoErr(this)"></span>` : ''}</span>`; };
/* one line's best read: Hard Rock's row if it has one, else the row with the most common line; the model's side there, and the best price for that side at that line */
function cbLineRead(rows) {
  const ok = rows.filter(r => !/^(pinnacle|novig|kalshi|polymarket)$/.test(r.b)); if (!ok.length) return null;
  const hr = ok.find(r => r.b === 'hardrockbet'), cnt = l => ok.filter(r => r.l === l).length, base = hr || ok.slice().sort((x, y) => cnt(y.l) - cnt(x.l) || (y.b === 'williamhill_us') - (x.b === 'williamhill_us'))[0];      // v4.29.1: the same tie-break as the logged pick (cbb_pl.py)
  const side = base.po >= .5 ? 'o' : 'u', same = ok.filter(r => r.l === base.l), px = r => { const v = side === 'o' ? r.o : r.u; return v == null ? -1e9 : v; }, best = same.slice().sort((x, y) => px(y) - px(x))[0];      // v4.17.0: a book with no price on this side counted as 0 and sorted ahead of -110; it now sorts last
  // v4.29.1: the books' chance is the middle one across every book on this line, as the logged pick uses, not one book's
  const nvs = same.map(r => +r.nv).filter(v => isFinite(v)).sort((x, y) => x - y), nvm = !nvs.length ? base.nv : nvs.length % 2 ? nvs[(nvs.length - 1) / 2] : (nvs[nvs.length / 2 - 1] + nvs[nvs.length / 2]) / 2;
  const p = side === 'o' ? base.po : 1 - base.po, nv = side === 'o' ? nvm : 1 - nvm, e = side === 'o' ? best.eo : best.eu;
  return { base, side, best, p, nv, e, gap: p - nv, hr: !!hr };
}
/* v4.22.1 the same gloss as the pro Board, for the rare college card that reads wrong: the side shown disagrees with the projection
   as printed against the line, by half a point or more. The chance on the card comes from a count model whose average is that
   projection (cbb_pl.py p_over), with pushes left out; on a half-point line there is no push, so it is the true share of outcomes.
   A whole-number line gets no gloss: the push share is not in the page. Display only; no number changes. */
function cbGloss(R, mu) {
  const L = +R.base.l, P = +(+mu).toFixed(1), under = R.side === 'u', pc = cbPc(R.p);
  if (!isFinite(L) || !isFinite(P) || Number.isInteger(L) || !(under ? P > L : P < L) || Math.abs(P - L) < .5 || parseInt(pc, 10) <= 50) return '';
  return `Average ${P.toFixed(1)}, but ${under ? 'a few big games lift it' : 'a few short games pull it down'}: he lands ${under ? 'under' : 'over'} ${L} in ${pc} of outcomes.`;
}
function cbPropCard(g, t, pl, H, i) {
  const mks = Object.keys(CB_MK).filter(k => H.pmk === 'all' || H.pmk === k), lined = mks.filter(k => pl.ln && pl.ln[k]);
  const row = k => { const R = pl.ln && pl.ln[k] ? cbLineRead(pl.ln[k]) : null, M = CB_MK[k];
    if (!R) return `<div class="cbp-r nl"><small>${M[1]}</small><span class="cbp-m"><b>${pl.pr[k].toFixed(1)}</b><em>season ${pl.avg[k].toFixed(1)} · last five ${pl.l5[k].toFixed(1)}</em></span><span class="cbp-x"><small>no line</small></span></div>`;
    const px = R.side === 'o' ? R.best.o : R.best.u, tag = R.gap >= .05 ? `<span class="gp-tg t-lean">${Math.round(R.gap * 100)}% apart</span>` : '';
    const bks = pl.ln[k].map(r => `<span class="cbp-b${r.b === 'hardrockbet' ? ' hr' : ''}"><i>${esc(cbBk(r.b))}</i>${r.l} <b>${odds(r.o)}</b>/<b>${odds(r.u)}</b></span>`).join('');
    const gl = cbGloss(R, pl.pr[k]);
    return `<div class="cbp-r"><small>${M[1]}</small><span class="cbp-m"><b>${R.side === 'o' ? 'Over' : 'Under'} ${R.base.l}${tag}</b><em>Model ${pl.pr[k].toFixed(1)} · ${cbPc(R.p)} · fair ${cbFair(R.p)} · books ${cbPc(R.nv)}</em>${gl ? `<span class="cbp-why">${esc(gl)}</span>` : ''}<span class="cbp-bs">${bks}</span></span>
      <span class="cbp-x"><b>${odds(px)}</b><small>${esc(cbBk(R.best.b))}</small></span></div>`; };
  const few = pl.n < 5 ? ` · ${pl.n} game${pl.n === 1 ? '' : 's'} so far` : '';
  // v4.30.1: the game he is playing in, under his name (asked for by Armanddo: the card said who he was and not what game it was)
  const home = g.h === t.id, opp = cbT(home ? g.a : g.h), gday = g.day ? cbDay(g.day) : 'Today';
  const game = `${t.ab} ${g.nu || home ? 'vs' : 'at'} ${opp.ab}${gday !== 'Today' ? ' · ' + gday : ''}${g.tip ? ' · ' + cbTime(g.tip) : ''}${g.nu ? ' · Neutral site' : ''}`;
  return `<article class="cbp${lined.length ? '' : ' nl'}${S.fresh && i < 14 ? ' in' : ''}" style="${cbTc(t)};--i:${i}"><header class="cbp-h">${cbJersey(t, pl)}<span class="cbp-n"><b>${esc(pl.name)}</b><em class="cbp-g">${esc(game)}</em><em>${esc(t.ab)} · ${pl.pos} · ${pl.mn.toFixed(0)} min projected${few}${pl.sat ? ' · sat last game' : ''}</em></span></header>
    ${mks.filter(k => lined.includes(k) || H.pshow === 'all').map(row).join('')}</article>`;
}
function cbProps(d, H) {
  if (CBP.st !== 'ready') { cbpLoad();
    return `${cbMast(d, CBP.st === 'error' ? 'The props file did not load' : 'Loading college props')}<p class="prose">${CBP.st === 'error' ? 'College props come with the next daily build.' : 'One moment.'}</p>`; }
  const D = CBP.d, sh = D.shadow || {}, T = D.test || {}, t26 = (T['2026'] || {}).pts || {}, t25 = (T['2025'] || {}).pts || {};
  H.pmk = H.pmk || 'all'; H.psort = H.psort || 'gap'; H.pshow = H.pshow || 'lines'; H.pg = H.pg || 'all';
  const G = D.games || [], anyLine = G.some(g => g.lined); if (!anyLine) H.pshow = 'all';
  const gsel = G.filter(g => H.pg === 'all' || String(g.id) === String(H.pg));
  let items = [];
  for (const g of gsel) for (const [side, L] of [['a', g.ap], ['h', g.hp]]) for (const pl of L) {
    const t = cbT(side === 'h' ? g.h : g.a), mks = Object.keys(CB_MK).filter(k => H.pmk === 'all' || H.pmk === k), has = mks.some(k => pl.ln && pl.ln[k]);
    if (H.pshow === 'lines' && !has) continue;
    const gap = Math.max(0, ...mks.map(k => { const R = pl.ln && pl.ln[k] ? cbLineRead(pl.ln[k]) : null; return R ? R.gap : 0; }));
    items.push({ g, t, pl, has, gap }); }
  items.sort(H.psort === 'gap' ? (x, y) => (y.has - x.has) || y.gap - x.gap || y.pl.mn - x.pl.mn : H.psort === 'min' ? (x, y) => y.pl.mn - x.pl.mn : (x, y) => String(x.g.tip || '').localeCompare(String(y.g.tip || '')) || x.g.id - y.g.id || (x.t.id - y.t.id) || y.pl.mn - x.pl.mn);
  const lim = H.plim ? 1e9 : 30, shown = items.slice(0, lim), gname = g => `${cbT(g.a).ab} @ ${cbT(g.h).ab}`;
  return `${cbMast(d, `${D.n_lines || 0} lines priced · ${G.filter(g => g.lined).length} games with props · tracked, no stake`)}
    <div class="hrk" role="group" aria-label="Props filters">${cbSeg('pg', 'Game', [['all', 'All games']].concat(G.filter(g => g.lined || !anyLine).map(g => [g.id, gname(g)])), H.pg)}${cbSeg('pmk', 'Stat', [['all', 'All']].concat(Object.entries(CB_MK).map(([k, v]) => [k, v[0]])), H.pmk)}
      ${cbSeg('psort', 'Order', [['gap', 'Biggest gap'], ['game', 'By game'], ['min', 'Minutes']], H.psort)}${anyLine ? cbSeg('pshow', 'Show', [['lines', 'With a line'], ['all', 'Everyone']], H.pshow) : ''}</div>
    ${anyLine ? '' : `<p class="prose">No college props are on file for today yet. Books post them on game day, for the bigger games. Until the next pull, these are the model's own numbers for today's ranked games.</p>`}
    <div class="cbp-l">${shown.map((x, i) => cbPropCard(x.g, x.t, x.pl, H, i)).join('') || '<p class="prose">No player matches.</p>'}</div>
    ${items.length > shown.length ? `<button class="pv-link" data-cb="plim:1"><b>Show all ${items.length} players</b><span>More</span></button>` : ''}
    ${cbNote('Each card shows the side the player model leans at the books\u2019 line, its chance, a fair price and every book\u2019s number. A tag marks lines where the model and the books are 5% or more apart. College props are still in testing and nothing here is staked.', 'grec', 'Where the testing stands')}
    <details class="prose scr cb-how"><summary>How the player model works</summary>
      <p class="mut"><b>The model.</b> Each player's minutes and his points, rebounds, assists and threes per minute, weighted to recent games and pulled toward last season early on, then scaled by how many points the team model expects his team to score tonight. The over and under chances come from a count curve fitted on six past seasons.</p>
      <p class="mut"><b>How it tested.</b> On two seasons held back, its points number missed by ${t25.model != null ? t25.model.toFixed(2) : ''} and ${t26.model != null ? t26.model.toFixed(2) : ''} a game, against ${t25.avg != null ? t25.avg.toFixed(2) : ''} and ${t26.avg != null ? t26.avg.toFixed(2) : ''} for a player's plain season average. That is better, by about one part in seventy. Its over chances for points were off by up to ${Math.round(100 * Math.max(t25.gap || 0, t26.gap || 0))} points in a hundred at the extremes, even after one correction, so treat a big gap on points with care. Rebounds and assists were closer.</p>
      <p class="mut"><b>What is not known.</b> Whether it beats the books. That is still being tested, and nothing here is staked or reaches the desk.</p>
      ${D.unmatched && D.unmatched.length ? `<p class="mut">Book names not matched to a player today: ${D.unmatched.slice(0, 12).map(esc).join(', ')}.</p>` : ''}</details>`;
}
const cbPkRule = () => { const K = cbPkOf(), gap = K.pk ? Math.round(K.pk.gap * 100) : 10; return `<div class="wr-head cb-dh"><b>How it is scored</b><span>rule written down Dec 1</span></div><p class="wr-src">Every college prop line the books post is logged once, at the first line seen, with the model's side and the price. A line is a pick when the model rates its side ${gap}% or more above the books' chance with the house cut taken out. Each pick gets a grade from the size of that gap and a paper stake from the grade: A from 10% is half a unit, AA from 15% is three quarters, AAA from 20% is one unit. A pick keeps the grade and stake it was logged with. Results come from the box score the next morning. A player who does not play is void. Paper only: no money is staked.</p>`; };
function cbPropsRec() {
  if (CBP.st !== 'ready') { cbpLoad(); return CBP.st === 'error' ? '<p class="prose">The props record did not load. It comes back with the next build.</p>' : ''; }
  const K = cbPkOf(), sh = K.sh, pk = K.pk || {}, T = K.D.test || {}, t26 = (T['2026'] || {}).pts || {}, tile = cbPt, pct = r => r && r.w + r.l ? (100 * r.w / (r.w + r.l)).toFixed(1) + '%' : '';
  const un = r => r && r.w + r.l ? `${pct(r)} · ${cbUn(r.units)}` : 'none graded yet';
  const day = x => new Date(x + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  const rows = K.P.filter(p => p.st !== 'open').slice(0, 40).map(p => { const M = CB_MK[p.mk] || [p.mk, p.mk];
    return `<div class="cb-pr"><span class="cb-pd">${day(p.d)}</span><span class="cb-pb"><b>${esc(p.nm)}</b><em class="cb-pbk">${p.sd === 'o' ? 'Over' : 'Under'} ${p.l} ${M[0]} · ${odds(p.px)} · ${esc(cbBk(p.bk))}</em><em>${esc(cbPkGame(p, cbT(p.t)))}${p.y != null ? ` · finished with ${p.y}` : ''} · ${Math.round(p.gap * 100)}% apart</em></span>${cbPkRes(p)}</div>`; }).join('');
  const band = (lo, hi) => lo < 0 ? 'Books higher than the model' : hi > 1 ? `${Math.round(lo * 100)}% or more apart` : `${Math.round(lo * 100)}% to ${Math.round(hi * 100)}% apart`;
  const read = sh.read && sh.read.gap ? `<div class="wr-head cb-dh"><b>Every line, by how far apart</b><span>the model's side at the price logged</span></div><div class="cb-pl cb-rd">${sh.read.gap.filter(x => x[2] + x[3]).map(x => `<div class="cb-pr"><span class="cb-pb"><b>${band(x[0], x[1])}</b><em>${(100 * x[2] / (x[2] + x[3])).toFixed(1)}% · ${cbUn(x[4])}</em></span><span class="cb-rn">${x[2]}-${x[3]}</span></div>`).join('')}</div>` : '';
  const gband = x => x.lo >= .2 ? `${Math.round(x.lo * 100)}% or more apart` : `${Math.round(x.lo * 100)}% to ${Math.round(x.lo * 100) + 5}% apart`, since = pk.stk && pk.stk.since ? day(pk.stk.since) : '';
  const grades = pk.grades ? `<div class="wr-head cb-dh"><b>Grades</b><span>${since ? 'staked since ' + since : 'stakes start with the next picks logged'}</span></div><div class="cb-pl cb-rd cb-gr">${pk.grades.map(x => `<div class="cb-pr"><span class="seal sm g">${esc(x.g)}</span><span class="cb-pb"><b>${gband(x)} · ${(CB_STK[x.su] || x.su + ' units').toLowerCase()}</b><em>${x.flat.w + x.flat.l ? `${x.flat.w}-${x.flat.l} at one unit each · ${cbUn(x.flat.units)}` : 'none graded yet'}</em><em>${x.stk.w + x.stk.l ? `At its stake: ${x.stk.w}-${x.stk.l} · ${cbUn(x.stk.units)}` : 'At its stake: none graded yet'}</em></span></div>`).join('')}</div><p class="wr-src">The grades were set on Dec 19 from the record at one unit each, so the first line under each grade is how they were chosen, not a test of them. The test is the second line: picks logged with a grade, at its stake.</p>` : '';
  return `<section class="wr cb-pp" aria-label="College prop picks record"><div class="wr-head"><b>Prop picks</b><span>tracking only${sh.since ? ', since ' + day(sh.since) : ''}</span></div>
      <div class="cb-pts">${tile('Prop picks', cbWL(pk), pk.w + pk.l ? `${pct(pk)} · ${cbUn(pk.units)} at the prices logged` : K.has ? `${pk.open || 0} open · graded each morning` : 'counted from the next run', 'k')}
        ${tile('At Hard Rock\u2019s price', cbWL(pk.hr), pk.hr && pk.hr.w + pk.hr.l ? un(pk.hr) : 'picks where Hard Rock posted the line')}
        ${tile('Unders', cbWL(pk.u), un(pk.u))}
        ${tile('Overs', cbWL(pk.o), un(pk.o))}</div>
      <div class="cb-pts">${tile('Every line logged', sh.n ? `${sh.w}-${sh.l}` : 'New', sh.n ? `the model\u2019s side · ${cbUn(sh.units)}` : `${sh.open || 0} open`)}
        ${tile('Average miss', sh.n ? sh.miss.toFixed(2) : 'New', sh.n ? `the book's line missed by ${sh.miss_line.toFixed(2)} · lower is better` : 'model against the book line, once graded')}
        ${tile('Tested, points', t26.model != null ? t26.model.toFixed(2) : '', t26.model != null ? `average miss in 2025-26 · his season average ${t26.avg.toFixed(2)}` : '')}
        ${tile('Open picks', String(pk.open || 0), 'graded from the box score each morning')}</div>
      <p class="wr-src">No past college prop lines existed to test against, so every line the books post has been logged on paper since Dec 1 and graded. The read planned at ${sh.need || 500} graded lines was done on Dec 19. The picks are ahead, and nearly all of them are unders, because the books' lines have run a little high. The model's own chances are too sure of themselves at the extremes, and the Hard Rock sample is still small, so this stays a paper record.</p>
      ${grades}${rows ? `<div class="wr-head cb-dh"><b>Latest results</b><span>most recent first</span></div><div class="cb-pl">${rows}</div>` : ''}${read}</section>`;
}
const cbPt = (lab, big, sub) => `<div class="cb-pt"><small>${lab}</small><b>${big}</b><em>${sub}</em></div>`;

function cbCard(g, i) {
  const a = cbT(g.a), h = cbT(g.h), hiH = g.p >= 0, has = g.bs != null, gap = has ? g.p + g.bs : null, pp = g.pp || {}, rule = cbRule(g);
  const tm = (t, lo) => `<span class="gp-tm${lo ? ' lo' : ''}" style="${cbTc(t)}">${cbBadge(t, 'm')}${t.rk <= 25 ? `<small>#${t.rk}</small>` : ''}<b>${esc(t.n)}</b><span class="cb-rec">${t.w}-${t.l}</span></span>`;
  const top = `<div class="gp-top"><div class="gp-tms">${tm(a, hiH)}${tm(h, !hiH)}</div>
      <div class="gp-sc"><small>Projected</small><b class="${hiH ? 'lo' : ''}">${Math.round(g.sa)}</b><b class="${hiH ? '' : 'lo'}">${Math.round(g.sh)}</b></div>
      <div class="gp-meta"><span>${esc(cbDay(g.day))}${g.tip ? ' · ' + cbTime(g.tip) : ''}${g.nu ? ' · Neutral site' : ''}</span><span>Total <b>${g.pt.toFixed(1)}</b></span></div></div>`;
  const wb = `<div class="gp-wb"><div class="gp-wl"><span>${esc(a.ab)} ${g.wp < .5 ? '<b>' + cbPcA(g.wp) + ' to win</b>' : cbPcA(g.wp)}</span><span>${esc(h.ab)} ${g.wp >= .5 ? '<b>' + cbPc(g.wp) + ' to win</b>' : cbPc(g.wp)}</span></div>
      <div class="gp-bar" aria-hidden="true"><span class="${g.wp < .5 ? '' : 'lo'}" style="flex:${(1 - g.wp).toFixed(3)} 1 0;${cbTc(a)}"></span><span class="${g.wp >= .5 ? '' : 'lo'}" style="flex:${g.wp.toFixed(3)} 1 0;${cbTc(h)}"></span></div></div>`;
  const mfav = `${esc((hiH ? h : a).n)} -${Math.abs(g.p).toFixed(1)}`;
  let rows = '';
  if (has) { const sd = gap >= 0 ? 'h' : 'a', off = Math.abs(gap) >= CBB.d.k.gap, px = sd === 'h' ? g.sph : g.spa;
    const tag = off ? `<span class="gp-tg">${Math.abs(gap).toFixed(1)} off</span>` : '';      // v4.27.0: no spread pick stamp while the game model is reworked
    const note = `Model ${mfav} · ${Math.abs(gap).toFixed(1)} apart · projection only`;
    rows += `<div class="gp-r"><small>Spread</small><span class="gp-pk"><b>${cbBadge(sd === 'h' ? h : a, 's')}${cbSp(g, sd, g.bs)}${tag}</b><em>${note}</em></span>${px ? `<span class="gp-px"><b>${odds(px)}</b><small>Hard Rock</small></span>` : `<span class="gp-px"><small>${g.bk === 'hr' ? 'Hard Rock' : (g.nb || '') + ' books'}</small></span>`}</div>`;
  } else rows += `<div class="gp-r"><small>Spread</small><span class="gp-pk"><b>${mfav}</b><em>The model's number · the book's spread comes with the late morning pull</em></span><span class="gp-px"><small>no line yet</small></span></div>`;
  rows += `<div class="gp-r"><small>Total</small><span class="gp-pk"><b>${g.pt.toFixed(1)}</b><em>${g.bt != null ? `Book ${g.bt} · ${Math.abs(g.pt - g.bt).toFixed(1)} ${g.pt >= g.bt ? 'higher' : 'lower'} · ` : ''}projection only, no totals picks</em></span><span></span></div>`;
  const ml = g.wp >= .5 ? g.mlh : g.mla;
  rows += `<div class="gp-r"><small>To win</small><span class="gp-pk"><b>${cbBadge(g.wp >= .5 ? h : a, 's')}${esc((g.wp >= .5 ? h : a).n)}</b><em>Model ${cbPcF(g.wp)}</em></span>${ml ? `<span class="gp-px"><b>${odds(ml)}</b><small>Hard Rock</small></span>` : '<span></span>'}</div>`;
  const outs = [[a, a.out || []], [h, h.out || []]].filter(x => x[1].length);
  if (outs.length) rows += `<div class="gp-r"><small>Sat last game</small><span class="gp-pk"><span class="gp-ijl">${outs.map(([t, L]) => `<span class="gp-ij"><b>${esc(t.ab)}</b><span>${L.map(esc).join(', ')}</span></span>`).join('')}</span><em>Regulars who did not play in the team's last game · the model counts them as doubtful</em></span><span></span></div>`;
  return `<article class="gp cb${g.gotd ? ' cb-gotd' : ''}${S.fresh && i < 12 ? ' in' : ''}" style="--i:${i}">${g.gotd ? '<div class="cb-gd">Game of the day</div>' : ''}${top}${wb}
      <div class="gp-hd"><span>Model against the book</span><span>${has ? (g.bk === 'hr' ? 'Hard Rock' : 'book consensus') : 'ratings only'}</span></div>${rows}
      <button class="pv-link cb-mu" data-cb="mu:${g.a}-${g.h}-${g.nu ? 0 : 1}"><b>Compare the two teams</b><span>Matchup</span></button></article>`;
}
function cbFinal(g, i) {
  const a = cbT(g.a), h = cbT(g.h), m = g.fs[1] - g.fs[0], hiH = m > 0, chip = ok => ok == null ? '<span class="gp-tg">Push</span>' : `<span class="gp-tg ${ok ? 'hit' : 'miss'}">${ok ? 'Hit' : 'Miss'}</span>`;
  const tm = (t, lo) => `<span class="gp-tm${lo ? ' lo' : ''}" style="${cbTc(t)}">${cbBadge(t, 'm')}${t.rk <= 25 ? `<small>#${t.rk}</small>` : ''}<b>${esc(t.n)}</b></span>`;
  const by = (side, line) => { const r = side === 'h' ? m + line : -(m + line); return r === 0 ? 'Push' : r > 0 ? `Covered by ${Math.abs(r)}` : `Missed by ${Math.abs(r)}`; };
  const win = g.p >= 0 ? h : a, su = (g.p >= 0) === (m > 0);
  let sp = '<div class="gp-r"><small>Spread</small><span class="gp-pk"><b><span class="gp-nl">no closing line on file</span></b></span><span></span></div>';      // v4.27.0: the paper pick row is gone from finals
  if (g.cl != null) { const gap = g.p + g.cl, sd = gap >= 0 ? 'h' : 'a', r = sd === 'h' ? m + g.cl : -(m + g.cl);
    sp = `<div class="gp-r"><small>Spread</small><span class="gp-pk"><b>${cbSp(g, sd, g.cl)}${gap === 0 ? '' : chip(r === 0 ? null : r > 0)}</b><em>The model's side at the closing line · ${by(sd, g.cl)}</em></span><span></span></div>`; }
  return `<article class="gp cb gp-fin${S.fresh && i < 12 ? ' in' : ''}" style="--i:${i}"><div class="gp-top"><div class="gp-tms">${tm(a, hiH)}${tm(h, !hiH)}</div>
      <div class="gp-sc"><small>Final</small><b class="${hiH ? 'lo' : ''}">${g.fs[0]}</b><b class="${hiH ? '' : 'lo'}">${g.fs[1]}</b></div>
      <div class="gp-meta"><span>${esc(cbDay(g.day))}${g.nu ? ' · Neutral site' : ''}</span><span>Total <b>${g.fs[0] + g.fs[1]}</b></span></div></div>
      <div class="gp-r"><small>Winner</small><span class="gp-pk"><b>${cbBadge(win, 's')}${esc(win.n)}${chip(su)}</b><em>Model had ${esc(win.n)} by ${Math.abs(g.p).toFixed(1)}</em></span><span></span></div>${sp}
      <div class="gp-r"><small>Total</small><span class="gp-pk"><b>${g.pt.toFixed(1)}</b><em>Model · final ${g.fs[0] + g.fs[1]}${g.clt != null ? ' · closing ' + g.clt : ''}</em></span><span></span></div></article>`;
}
function cbSlate(d, H) {
  let games = d.games.filter(g => g.day === H.day); const all = games, gapOf = g => g.bs != null ? Math.abs(g.p + g.bs) : 0;
  if (H.only === 'off') games = games.filter(g => !g.done && gapOf(g) >= d.k.gap); else if (H.only === 'top') games = games.filter(g => cbT(g.a).rk <= 25 || cbT(g.h).rk <= 25); else if (H.only === 'pick') games = games.filter(g => g.pp && g.pp.pick);
  games = games.slice().sort(H.sort === 'gap' ? (x, y) => gapOf(y) - gapOf(x) : H.sort === 'best' ? (x, y) => (cbT(x.a).rk + cbT(x.h).rk) - (cbT(y.a).rk + cbT(y.h).rk) : (x, y) => (y.gotd ? 1 : 0) - (x.gotd ? 1 : 0) || String(x.tip || '').localeCompare(String(y.tip || '')) || x.id - y.id);
  const lim = H.lim === H.day ? 1e9 : 24, shown = games.slice(0, lim), nl = all.filter(g => g.bs != null).length, fin = all.filter(g => g.done && g.fs), w = fin.filter(g => (g.p >= 0) === (g.fs[1] > g.fs[0])).length;
  return `<div class="gp-slate cb-sl"><span><small>Games</small><b>${all.length}</b></span><span><small>With a line</small><b>${nl}</b></span>${fin.length ? `<span><small>Winners</small><b>${w}-${fin.length - w}</b></span>` : ''}${d.lines_at && all.some(g => !g.done) ? `<span><small>Lines pulled</small><b>${esc(cbTime(d.lines_at.replace(' ', 'T')))}</b></span>` : ''}</div>
    <div class="gpl">${shown.map((g, i) => g.done && g.fs ? cbFinal(g, i) : cbCard(g, i)).join('') || '<p class="prose">No games match.</p>'}</div>
    ${games.length > shown.length ? `<button class="pv-link" data-cb="lim:${H.day}"><b>Show all ${games.length} games</b><span>More</span></button>` : ''}`;
}
function cbRank(d, H) {
  const q = (H.q || '').trim().toLowerCase(), L = d.teams.filter(t => !q || t.n.toLowerCase().includes(q) || t.ab.toLowerCase().includes(q)), top = q || H.all ? L.slice(0, 400) : L.slice(0, 25);
  const mv = t => { if (!t.was) return '<i class="cb-mv"></i>'; const k = t.was - t.rk; return k === 0 ? '<i class="cb-mv">·</i>' : `<i class="cb-mv ${k > 0 ? 'up' : 'dn'}">${k > 0 ? '▲' : '▼'}${Math.abs(k)}</i>`; };
  return `<section class="wr cb-rk" aria-label="Power rankings"><div class="wr-head"><b>Power rankings</b><span>${d.teams.length} teams${d.teams.some(t => t.was) ? ' · move is against a week ago' : ''}</span></div>
    <label class="cb-find"><span>Find a team</span><input type="search" id="cbFind" name="team" data-cbq placeholder="Duke, Gonzaga, UConn" value="${esc(H.q || '')}" autocomplete="off" enterkeyhint="search"></label>
    <div class="cb-tw"><table class="cb-t"><thead><tr><th>#</th><th>Team</th><th title="Offense minus defense, points per 100 possessions">Net</th><th title="Points scored per 100 possessions against an average team">Off</th><th title="Points allowed per 100 possessions against an average team">Def</th><th title="Possessions per 40 minutes">Pace</th><th title="Average rating of the opponents played">Sched</th></tr></thead>
    <tbody>${top.map(t => `<tr data-cb="mu1:${t.id}"><td><b>${t.rk}</b>${mv(t)}</td><td><span class="cb-tn">${cbBadge(t, 's')}<b>${esc(t.n)}</b><small>${t.w}-${t.l}</small></span></td><td class="n">${t.net > 0 ? '+' : ''}${t.net.toFixed(1)}</td><td>${t.o.toFixed(1)}</td><td>${t.d.toFixed(1)}</td><td>${t.tp.toFixed(1)}</td><td>${t.sos == null ? '' : (t.sos > 0 ? '+' : '') + t.sos.toFixed(1)}</td></tr>`).join('') || '<tr><td colspan="7">No team by that name.</td></tr>'}</tbody></table></div>
    ${!q && !H.all ? `<button class="pv-link" data-cb="all:1"><b>Show all ${d.teams.length} teams</b><span>More</span></button>` : ''}
    <p class="wr-src">Net is offense minus defense, in points per 100 possessions against an average team on a neutral floor. Ratings start from last season and the roster, and this season's games take over as they are played. Tap a team to load it into the matchup page.</p></section>`;
}
function cbMatch(d, H) {
  const byName = d.teams.slice().sort((x, y) => x.n.localeCompare(y.n)), top = d.teams[0], sec = d.teams[1];
  if (!CBB.T[H.a]) H.a = (d.games.find(g => g.gotd) || {}).a || (sec || top).id; if (!CBB.T[H.b]) H.b = (d.games.find(g => g.gotd) || {}).h || top.id; if (+H.a === +H.b && sec) H.a = +H.b === top.id ? sec.id : top.id; if (H.site == null) H.site = 1;
  const a = cbT(+H.a), b = cbT(+H.b), site = +H.site; let r = cbCalc(a, b, site);
  { const g = d.games.find(x => !x.done && ((x.a === a.id && x.h === b.id && site === (x.nu ? 0 : 1)) || (x.a === b.id && x.h === a.id && site === (x.nu ? 0 : -1))));      // a game on the slate shows the slate's own numbers
    if (g) r = g.h === b.id ? { sa: g.sa, sb: g.sh, mb: g.p, pt: g.pt, wb: g.wp } : { sa: g.sh, sb: g.sa, mb: -g.p, pt: g.pt, wb: 1 - g.wp }; }
  const fb = r.mb >= 0, fav = fb ? b : a;
  const opt = sel => byName.map(t => `<option value="${t.id}"${t.id === sel ? ' selected' : ''}>${esc(t.n)} · #${t.rk}</option>`).join('');
  const row = (lab, va, vb, better) => `<div class="cb-vr"><b class="${better === 'a' ? 'w' : ''}">${va}</b><small>${lab}</small><b class="${better === 'b' ? 'w' : ''}">${vb}</b></div>`;
  const sg = n => (n > 0 ? '+' : '') + n.toFixed(1), hi = (x, y) => x === y ? '' : x > y ? 'a' : 'b', lo = (x, y) => x === y ? '' : x < y ? 'a' : 'b';
  const outs = t => (t.out || []).length ? t.out.map(esc).join(', ') : 'none';
  return `<section class="wr cb-mu-w" aria-label="Matchup"><div class="wr-head"><b>Any two teams</b><span>today's ratings</span></div>
    <div class="cb-pick"><div><select id="cbSelA" data-cbs="a" aria-label="Team">${opt(a.id)}</select></div><div><select id="cbSelB" data-cbs="b" aria-label="Against">${opt(b.id)}</select></div></div>
    <div class="hrk cb-site" role="group" aria-label="Where it is played">${cbSeg('site', 'Where', [[-1, `${a.ab} home`], [0, 'Neutral'], [1, `${b.ab} home`]], site)}</div>
    <div class="cb-sim"><div class="cb-sim-t" style="${cbTc(a)}">${cbBadge(a, 'm')}<b>${esc(a.n)}</b><small>#${a.rk} · ${a.w}-${a.l}</small><strong class="${fb ? 'lo' : ''}">${Math.round(r.sa)}</strong><em>${cbPcA(r.wb)} to win</em></div>
      <div class="cb-sim-m"><small>Model line</small><b>${esc(fav.ab)} -${Math.abs(r.mb).toFixed(1)}</b><small>Total</small><b>${r.pt.toFixed(1)}</b></div>
      <div class="cb-sim-t" style="${cbTc(b)}">${cbBadge(b, 'm')}<b>${esc(b.n)}</b><small>#${b.rk} · ${b.w}-${b.l}</small><strong class="${fb ? '' : 'lo'}">${Math.round(r.sb)}</strong><em>${cbPc(r.wb)} to win</em></div></div>
    <div class="gp-bar cb-simbar" aria-hidden="true"><span class="${fb ? 'lo' : ''}" style="flex:${(1 - r.wb).toFixed(3)} 1 0;${cbTc(a)}"></span><span class="${fb ? '' : 'lo'}" style="flex:${r.wb.toFixed(3)} 1 0;${cbTc(b)}"></span></div>
    <div class="cb-vs">${row('Rank', '#' + a.rk, '#' + b.rk, lo(a.rk, b.rk))}${row('Net rating', sg(a.net), sg(b.net), hi(a.net, b.net))}${row('Offense per 100', a.o.toFixed(1), b.o.toFixed(1), hi(a.o, b.o))}${row('Defense per 100', a.d.toFixed(1), b.d.toFixed(1), lo(a.d, b.d))}${row('Pace', a.tp.toFixed(1), b.tp.toFixed(1), '')}
      ${row('Record', `${a.w}-${a.l}`, `${b.w}-${b.l}`, '')}${row('Schedule so far', a.sos == null ? '' : sg(a.sos), b.sos == null ? '' : sg(b.sos), a.sos == null || b.sos == null ? '' : hi(a.sos, b.sos))}${row('Own home edge', sg(a.H * 2 * d.k.muT / 100), sg(b.H * 2 * d.k.muT / 100), '')}${row('Market memory', sg(a.mm), sg(b.mm), '')}</div>
    <div class="cb-out"><span><b>${esc(a.ab)}</b> sat last game: ${outs(a)}</span><span><b>${esc(b.ab)}</b> sat last game: ${outs(b)}</span></div>
    <p class="wr-src">Own home edge is how many points a team's own floor is worth beyond the league's usual home edge. Market memory is how far earlier closing lines this season have sat from the model for that team, in points. The projection is the same sum the slate uses.</p></section>`;
}
const cbRuleTxt = d => { const T = d.test; return `<div class="wr-head cb-dh"><b>How it is scored</b><span>fixed before it started</span></div><p class="wr-src">Home-court games, December on, the model ${d.k.gap} or more points off Hard Rock's spread, one unit on the model's side at the first line seen that day. Neutral floors and games with no Hard Rock line are never picked. A pick is logged once and never changed. The clean record starts from the 2024-25 season (${esc(T.clean)}) and adds live games read at the last line seen before tip.</p>`; };
function cbPaper(d) {
  const P = d.paper || {}, am = P.am || {}, cl = P.close || {}, T = d.test, R = d.rec || {};
  const [w0, l0] = String(T.clean).split('-').map(Number), cw = (cl.w || 0) + w0, cll = (cl.l || 0) + l0, cn = cw + cll, pctOf = (w, l) => w + l ? (100 * w / (w + l)).toFixed(1) + '%' : 'New';
  const tile = (lab, big, sub, cls) => `<div class="cb-pt${cls ? ' ' + cls : ''}"><small>${lab}</small><b>${big}</b><em>${sub}</em></div>`;
  const res = e => e.st !== 'done' ? '<span class="gp-tg">Open</span>' : e.pick ? (e.won == null ? '<span class="gp-tg">Push</span>' : `<span class="gp-tg ${e.won ? 'hit' : 'miss'}">${e.won ? 'Hit' : 'Miss'}</span>`) : '';
  const lineOf = (e, side, line) => `${esc(side === 'h' ? e.hn : e.an)} ${lineTxt(side === 'h' ? line : -line)}`;
  const by = e => { if (!e.fs || !e.pick) return ''; const m = e.fs[1] - e.fs[0], r = e.pick === 'h' ? m + e.line : -(m + e.line); return r === 0 ? 'push' : r > 0 ? `covered by ${Math.abs(r)}` : `missed by ${Math.abs(r)}`; };
  const rows = (d.picks || []).filter(e => e.pick).map(e => `<div class="cb-pr"><span class="cb-pd">${new Date(e.d + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}</span>
      <span class="cb-pb"><b>${lineOf(e, e.pick, e.line)}${e.price ? ` <small>${odds(e.price)}</small>` : ''}</b><em>${esc(e.an)} at ${esc(e.hn)}${e.fs ? ` · ${e.fs[0]}-${e.fs[1]} · ${by(e)}` : ''}${e.last !== e.line ? ` · ${e.st === 'done' ? 'closed' : 'now'} ${lineOf(e, e.pick, e.last)}` : ''}</em></span>${res(e)}</div>`).join('');
  return `<section class="wr cb-pp" aria-label="Paper test"><div class="wr-head"><b>The paper test</b><span>tracking only, since ${P.since ? new Date(P.since + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : 'today'}</span></div>
    <div class="cb-pts">${tile('First line of the day', am.w + am.l ? `${am.w}-${am.l}${am.p ? '-' + am.p : ''}` : 'New', am.w + am.l ? `${pctOf(am.w, am.l)} · ${am.units >= 0 ? '+' : ''}${am.units.toFixed(2)} units at the prices logged` : `${P.open || 0} open pick${P.open === 1 ? '' : 's'} · graded each morning`, 'k')}
      ${tile('Line moved our way', am.moved ? `${am.toward} of ${am.moved}` : 'New', am.move != null ? `${am.move >= 0 ? '+' : ''}${am.move.toFixed(2)} points on average after the pick` : 'counted on picks whose line moved')}
      ${tile('Same rule at the last line', cl.w + cl.l ? `${cl.w}-${cl.l}${cl.p ? '-' + cl.p : ''}` : 'New', cl.w + cl.l ? `${pctOf(cl.w, cl.l)} · ${cl.units >= 0 ? '+' : ''}${cl.units.toFixed(2)} units` : 'the closing number, for comparison')}
      ${tile('Clean record at the close', `${cw}-${cll}`, `${pctOf(cw, cll)} · ${cn.toLocaleString()} of ${T.need.toLocaleString()} picks · needs 52.4%`)}</div>
    <div class="cb-bar" role="img" aria-label="${cn} of ${T.need} clean picks"><span style="width:${Math.min(100, 100 * cn / T.need).toFixed(1)}%"></span></div>
    <div class="cb-pl">${rows || '<p class="prose">No paper picks yet. They are logged with the late morning lines.</p>'}</div></section>`;
}
function cbSeason(d) {
  const T = d.test, R = d.rec || {}, pctOf = (w, l) => w + l ? (100 * w / (w + l)).toFixed(1) + '%' : 'New';
  const tile = (lab, big, sub, cls) => `<div class="cb-pt${cls ? ' ' + cls : ''}"><small>${lab}</small><b>${big}</b><em>${sub}</em></div>`;
  return `<section class="wr cb-pp" aria-label="Season replay"><div class="wr-head"><b>The picker this season</b><span>every game, priced from earlier games only</span></div>
    <div class="cb-pts">${tile('Winners', R.win != null ? R.win + '%' : 'New', `${R.n || 0} games${R.fav != null ? ' · the favourite ' + R.fav + '%' : ''}`)}${tile('Avg miss', R.miss_l != null ? R.miss_l.toFixed(2) : 'New', R.miss_c != null ? `the closing line ${R.miss_c.toFixed(2)} · lower is better` : '')}
      ${tile('Against the closing spread', R.ats ? `${R.ats[0]}-${R.ats[1]}` : 'New', R.ats ? `${pctOf(R.ats[0], R.ats[1])} · home-court games, every game` : '')}${tile('Tested, ten seasons', T.dev_pct + '%', `${esc(T.dev)} on the seasons the rule was built on`)}</div>
    <p class="wr-src">The game model picks winners about as often as the favourite and misses the margin by a little more than the closing line. Against the closing spread its side is level with a coin flip, which is why no game is picked while it is reworked.</p></section>`;
}

function cbPaint(fresh) {
  const y = window.scrollY, m = document.getElementById('main'); if (!m || S.lg !== 'CBB') return;
  S.fresh = !!fresh; m.innerHTML = cbbHtml(); S.fresh = false; cbbAfter(false); if (!fresh) window.scrollTo(0, y);
}
function cbbAfter(enter) {
  document.querySelectorAll('#main .seg').forEach(sg => placeSeg(sg, false));
  if (CBB.st === 'ready') jbRun();
}
document.addEventListener('click', e => {
  const t = e.target.closest('[data-cb]'); if (!t || S.lg !== 'CBB') return;
  if (t.dataset.cb === 'retry:1') { if (CBB.st === 'error') { CBB.st = 'idle'; render(); } return; }
  if (CBB.st !== 'ready') return;
  const H = S.cb = S.cb || {}, v = t.dataset.cb, i = v.indexOf(':'), k = v.slice(0, i), val = v.slice(i + 1);
  if (k === 'mu') { const [a, b, s] = val.split('-'); H.a = +a; H.b = +b; H.site = +s; if (S.tab === 'sim') { cbPaint(false); window.scrollTo(0, 0); } else goTab('sim'); return; }
  if (k === 'mu1') { if (+val === +H.b) H.b = H.a; H.a = +val; goTab('sim'); return; }
  if (k === 'all') H.all = true; else if (k === 'lim') H.lim = val; else if (k === 'plim') H.plim = true; else if (k === 'site') H.site = +val; else H[k] = val;
  if (t.closest('.seg')) segPress(t);
  cbPaint(k === 'day');
});
document.addEventListener('change', e => { const t = e.target.closest('[data-cbs]'); if (!t || S.lg !== 'CBB') return; const H = S.cb = S.cb || {}, k = t.dataset.cbs, o = k === 'a' ? 'b' : 'a', was = H[k]; H[k] = +t.value; if (+H[o] === +H[k]) H[o] = was; cbPaint(false); });      // a team never plays itself: picking the other side's team swaps them
document.addEventListener('input', e => { const t = e.target.closest('[data-cbq]'); if (!t || S.lg !== 'CBB') return; (S.cb = S.cb || {}).q = t.value;
  const w = document.querySelector('.cb-rk'); if (!w) return; const tmp = document.createElement('div'); tmp.innerHTML = cbRank(CBB.d, S.cb); const nb = tmp.querySelector('tbody'), ob = w.querySelector('tbody'); if (nb && ob) ob.innerHTML = nb.innerHTML; const more = w.querySelector('[data-cb="all:1"]'); if (more) more.hidden = !!t.value.trim(); });
