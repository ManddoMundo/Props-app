#!/usr/bin/env python3
"""Wrap the built page as a standalone web app (Fair Line) that a phone can add to its home screen.
Writes /home/claude/props/site/docs: index.html, research/*.json, manifest, icons, share card, service worker.
Hosted from the repo's /docs folder by GitHub Pages (https://manddomundo.github.io/Props-app/).
v3.36: the title, font links and other head tags the built page opens with are moved into the real <head> (they sat in
<body>, so link previews found no title); a description, Open Graph and Twitter card tags and a 1200x630 share card (og.png)
are added; and a service worker keeps the app usable offline: network first, the saved copy only when the network fails,
so it never shows yesterday's lines while today's can be fetched.
v4.2.4: the saved app's status area is "black-translucent" (it was "default"). After iOS 27.2.1 the iPhone Duo kept its side
strip for itself under "default", so the side rail had nowhere to draw; the same page inside another app still got the strip.
With this setting the page runs under the status areas and keeps clear of them with the safe-area insets it already uses.
v4.4.1: 4.2.4 was not enough. On the folded iPhone Duo, iOS 27.2 lays a saved app out narrower than the cover screen (the
status column is left out) and reports no side inset, so the rail has zero width. COLFIX below runs only in the saved app:
when the page is a column narrower than the screen and no inset is reported, it asks for a viewport as wide as the screen
and hands the column's width to the page as --cover-col, which the page treats like the inset it used to get. It undoes
itself if the phone refuses, on unfold or rotation, and can be turned off in Model, Screen check (localStorage fl-covercol).
v4.4.2: the 'did the phone refuse' check read window.innerWidth, which stays at the narrow width on the Duo even when the
page has been laid out at full width, so 4.4.1 drew the rail and took it away 0.6 s later. It now measures the layout itself.
v4.6.2: the rail came and went in the saved app with the phone unfolded (two screenshots a minute apart, Nov 30: one with a
rail squeezed inside the page and the header cut off, one with none). Unfolded, iOS lays the page out short of the status
column and, some of the time, also reports that column as a side inset. The page believed the inset and kept clear of a column
it was never under. The rule now is what the page can measure, not what the phone says: if the page is laid out 40 to 160
short of the screen, the status column is outside the page, any side inset is ignored (html.noinset), and the page uses its
full width. Folded, the page is then widened under the column and the rail drawn there, as since 4.4.1; that step no longer
waits for the phone to report no inset. Unfolded, the page is left as it is, with no rail (Armanddo's choice)."""
import json, os, re, shutil
O="/home/claude/props/out/"; S="/home/claude/props/src/"; D="/home/claude/props/site/docs/"
URL="https://manddomundo.github.io/Props-app/"
DESC="NBA and NFL player props priced from ten thousand simulated games, with a paper-bet desk that keeps score."
os.makedirs(D+"research",exist_ok=True)
page=open(O+"index.html").read()
# the head tags the built page starts with (title, metas, font links) belong in <head>
m=re.match(r'(?:\s*(?:<title>[^<]*</title>|<meta\b[^>]*>|<link\b[^>]*>))+',page)
lead=m.group(0).strip() if m else ""
body=page[m.end():] if m else page
if "<title>" not in lead: lead="<title>Fair Line</title>\n"+lead
VER=open(S+"VERSION").read().strip()
# v4.4.1 the cover column fix for the saved app (see the note at the top). Kept out of the f-string below so its braces stay plain.
COLFIX=r"""<script>/* Fair Line v4.4.1: saved app on the folded iPhone Duo. iOS 27.2 leaves the status column out of the page and reports no inset. */
(function(){var W=window,d=document,R=d.documentElement,F=W.FL_COL={state:'browser',col:0};try{
if(navigator.standalone!==true)return;
var off=false;try{off=localStorage.getItem('fl-covercol')==='off'}catch(e){}
if(off){F.state='off';return}
F.state='idle';var vp=d.querySelector('meta[name=viewport]'),BASE=vp.content,on=null,dead=false;
function inset(){var p=d.createElement('div');p.style.cssText='position:fixed;visibility:hidden;pointer-events:none;padding-right:env(safe-area-inset-right,0px)';R.appendChild(p);var v=parseFloat(getComputedStyle(p).paddingRight)||0;R.removeChild(p);return v}
function clear(){if(!on)return;vp.content=BASE;R.style.removeProperty('--cover-col');R.classList.remove('covercol');on=null;F.state='idle';F.col=0}
/* v4.6.2: is the page laid out short of the screen (the status column is outside it)? Measured, whatever inset the phone reports. */
function short(){var iw=W.innerWidth,ih=W.innerHeight,sw=screen.width,sh=screen.height,full=ih>iw?Math.min(sw,sh):Math.max(sw,sh),g=Math.round(full-Math.max(iw,R.clientWidth));return g>=40&&g<=160?g:0}
function mark(){var g=on?0:short();R.classList.toggle('noinset',g>0);F.short=g;F.inset=Math.round(inset())}
function check(){if(dead){mark();return}var sw=screen.width,sh=screen.height,iw=W.innerWidth,ih=W.innerHeight;
if(on){if(on.sw===sw&&on.sh===sh&&ih>=iw)return;clear();mark();setTimeout(check,150);return}
var gap=Math.round(sw-iw);mark();
if(sh>sw&&sw<=600&&ih>iw&&gap>=40&&gap<=160){R.classList.remove('noinset');on={sw:sw,sh:sh};vp.content='width='+sw+', height='+sh+', initial-scale=1, viewport-fit=cover';
R.style.setProperty('--cover-col',gap+'px');R.classList.add('covercol');F.state='on';F.col=gap;F.short=0;setTimeout(verify,600)}}
function wide(){var q=d.createElement('div');q.style.cssText='position:fixed;top:0;right:0;width:1px;height:1px;visibility:hidden;pointer-events:none';R.appendChild(q);var r=q.getBoundingClientRect().right;R.removeChild(q);return Math.max(r,R.clientWidth,W.innerWidth)}
function verify(){if(on&&wide()<on.sw-2){clear();dead=true;F.state='refused';mark()}}
check();d.addEventListener('DOMContentLoaded',check);['load','pageshow','resize','orientationchange'].forEach(function(n){W.addEventListener(n,function(){setTimeout(check,60);setTimeout(check,700)})});
d.addEventListener('visibilitychange',function(){setTimeout(check,120)});setTimeout(check,1500);
W.addEventListener('scroll',function(){if(on&&W.scrollX&&!(W.visualViewport&&W.visualViewport.scale>1.01))W.scrollTo(0,W.scrollY)},{passive:true});
}catch(e){}})();</script>"""
head=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{lead}
<meta name="description" content="{DESC}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Fair Line"><meta property="og:title" content="Fair Line">
<meta property="og:description" content="{DESC}"><meta property="og:url" content="{URL}">
<meta property="og:image" content="{URL}og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Fair Line: NBA and NFL player props, with a tote board showing a fair line, the desk's chance and the edge">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="Fair Line"><meta name="twitter:description" content="{DESC}"><meta name="twitter:image" content="{URL}og.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Fair Line">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="theme-color" content="#f5f7ea" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#22302a" media="(prefers-color-scheme: dark)">
<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icon-180.png"><link rel="icon" type="image/png" href="icon-192.png">
<style>:root{{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}body{{margin:0;font:14px system-ui,sans-serif}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>
{COLFIX}
<script>if('serviceWorker' in navigator&&location.protocol==='https:'&&/github\\.io$/.test(location.hostname))addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{{}}));</script>
</head><body>
"""
open(D+"index.html","w").write(head+body+"\n</body></html>\n")
json.dump({"name":"Fair Line","short_name":"Fair Line","description":DESC,"start_url":".","scope":".","display":"standalone","background_color":"#cdd8c4","theme_color":"#f5f7ea",
           "icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]},open(D+"manifest.webmanifest","w"),indent=1)
R=["nfl.json","splits_nba.json","splits_nfl.json","nba_match.json","sim_nba.json","sim_nfl.json"]      # fetched when their sheet or tab opens (sim: v3.20)
for f in R:
    if os.path.exists(O+"research/"+f): shutil.copy(O+"research/"+f,D+"research/"+f)
for n in ("icon-180.png","icon-192.png","icon-512.png"):
    if os.path.exists(S+"icons/"+n): shutil.copy(S+"icons/"+n,D+n)
if os.path.exists(S+"og.png"): shutil.copy(S+"og.png",D+"og.png")
# the service worker: network first for the app's own files (fresh lines whenever there is a signal), the saved copy when
# the network fails or takes over 6 seconds; Google Fonts are saved on first use. A new version name drops the old caches.
SW="""/* Fair Line service worker (site.py, v3.36). Network first: the saved copy is only for when there is no signal. */
const V = 'fl-__VER__', CORE = ['./', 'manifest.webmanifest', 'icon-192.png', __RESEARCH__];
self.addEventListener('install', e => { e.waitUntil(caches.open(V).then(c => Promise.all(CORE.map(u => c.add(u).catch(() => {})))).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('fl-') && k !== V && k !== 'fl-fonts').map(k => caches.delete(k)))).then(() => self.clients.claim())); });
const late = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error('slow')), ms))]);
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url); if (r.method !== 'GET') return;
  if (/fonts\\.(googleapis|gstatic)\\.com$/.test(u.hostname)) {
    e.respondWith(caches.open('fl-fonts').then(c => c.match(r).then(hit => hit || fetch(r).then(res => { if (res.ok || res.type === 'opaque') c.put(r, res.clone()); return res; })))); return; }
  if (u.origin !== location.origin) return;
  const net = fetch(r).then(res => { if (res.ok) { const cp = res.clone(); caches.open(V).then(c => c.put(r, cp)); } return res; });
  const saved = () => caches.match(r, { ignoreSearch: true }).then(hit => hit || (r.mode === 'navigate' ? caches.match('./') : null));
  // slow network: use the saved copy if there is one, otherwise keep waiting for the network; no network at all: the saved copy
  e.respondWith(late(net, 6000).catch(() => saved().then(hit => hit || net.catch(() => saved().then(h => h || Response.error())))));
});
"""
open(D+"sw.js","w").write(SW.replace("__VER__",VER).replace("__RESEARCH__",", ".join(f"'research/{f}'" for f in R if os.path.exists(D+"research/"+f))))
open(D+".nojekyll","w").write("")
print("site:",sorted(os.listdir(D)),os.path.getsize(D+"index.html")//1024,"KB")
