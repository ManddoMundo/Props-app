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
waits for the phone to report no inset. Unfolded, the page is left as it is, with no rail (Armanddo's choice).
v4.15.1: unfolded, a strip the colour of the page still showed where the rail would be (Armanddo, Dec 1), outside the saved app
or when the page was short of the screen by an amount outside 40 to 160. The measuring now runs in every context, and at 700 wide
by 560 tall or more the side inset is ignored unless the page is laid out the full width of the screen. The rail itself is
never drawn at that size (index.src.html). The folded fix is unchanged and still saved app only.
v4.7.0: help adding the app to a phone (INSTALL below). On a phone that has not saved the app, a slip above the page offers
pictured steps for that phone: iPhone (Safari, or another browser), Android (one-tap install where the browser offers it,
Chrome's menu, Samsung Internet's menu), and a warning with a copy-link button inside X, Instagram and other in-app browsers,
which cannot add apps. English and Spanish, following the page's own language key. It never shows in the saved app, on a
computer, or inside another page (the Claude artifact). "Not now" hides the slip for 14 days. Opening the app with #install
at the end of the address shows the steps at once (the website's account page links that way). Display only.
v4.21.0: the page says it is not for search listings and names the website as the address that counts (robots noindex,follow; v4.22.0
dropped the canonical link to fairlinedesk.com that 4.21.0 paired with it, because Google advises against the pair), so search traffic arrives through the website's front door. The title is fuller and the
description names college basketball. The steps sheet tells the page when it opens and closes (FL_NAV), so the phone's Back
gesture closes it. Display only."""
import json, os, re, shutil
O="/home/claude/props/out/"; S="/home/claude/props/src/"; D="/home/claude/props/site/docs/"
URL="https://manddomundo.github.io/Props-app/"
SITE="https://fairlinedesk.com/"
TITLE="Fair Line: NBA, NFL and College Prop Research"
DESC="NBA, NFL and college basketball player props priced from ten thousand simulated games, with a paper-bet desk that keeps score."
os.makedirs(D+"research",exist_ok=True)
page=open(O+"index.html").read()
# the head tags the built page starts with (title, metas, font links) belong in <head>
m=re.match(r'(?:\s*(?:<title>[^<]*</title>|<meta\b[^>]*>|<link\b[^>]*>))+',page)
lead=m.group(0).strip() if m else ""
body=page[m.end():] if m else page
# v4.21.0 the fuller title; the built page still carries the short one for the artifact
lead=re.sub(r"<title>[^<]*</title>","<title>"+TITLE+"</title>",lead,count=1) if "<title>" in lead else "<title>"+TITLE+"</title>\n"+lead
VER=open(S+"VERSION").read().strip()
# v4.4.1 the cover column fix for the saved app (see the note at the top). Kept out of the f-string below so its braces stay plain.
COLFIX=r"""<script>/* Fair Line v4.4.1: saved app on the folded iPhone Duo. iOS 27.2 leaves the status column out of the page and reports no inset. */
(function(){var W=window,d=document,R=d.documentElement,F=W.FL_COL={state:'browser',col:0};try{
/* v4.15.1: the measuring below now runs everywhere (browser tab, the Claude artifact, the saved app). Only the folded fix that rewrites the viewport stays in the saved app. */
var SA=navigator.standalone===true,off=false;try{off=localStorage.getItem('fl-covercol')==='off'}catch(e){}
if(SA)F.state=off?'off':'idle';var vp=d.querySelector('meta[name=viewport]'),BASE=vp?vp.content:'',on=null,dead=!SA||off||!vp;
function inset(){var p=d.createElement('div');p.style.cssText='position:fixed;visibility:hidden;pointer-events:none;padding-right:env(safe-area-inset-right,0px)';R.appendChild(p);var v=parseFloat(getComputedStyle(p).paddingRight)||0;R.removeChild(p);return v}
function clear(){if(!on)return;vp.content=BASE;R.style.removeProperty('--cover-col');R.classList.remove('covercol');on=null;F.state='idle';F.col=0}
/* v4.6.2: is the page laid out short of the screen (the status column is outside it)? Measured, whatever inset the phone reports. */
function short(){var iw=W.innerWidth,ih=W.innerHeight,sw=screen.width,sh=screen.height,full=ih>iw?Math.min(sw,sh):Math.max(sw,sh),g=Math.round(full-Math.max(iw,R.clientWidth));return g>=40&&g<=160?g:0}
/* v4.15.1: unfolded (700 wide and 560 tall or more, which no phone held sideways is) the page never keeps a side strip clear, unless it is laid out the full width of the screen and so really runs under the status column. */
function unf(){var iw=W.innerWidth,ih=W.innerHeight;if(on||iw<700||ih<560)return 0;var sw=screen.width,sh=screen.height,full=ih>iw?Math.min(sw,sh):Math.max(sw,sh);return full-Math.max(iw,R.clientWidth)>=8?1:0}
function mark(){var g=on||!SA?0:short(),u=unf();R.classList.toggle('noinset',g>0||u>0);F.short=g;F.unf=u;F.inset=Math.round(inset())}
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
# v4.7.0 help adding the app to a phone (see the note at the top). A raw string, kept out of the f-string so its braces stay plain.
INSTALL=r"""<style>/* Fair Line v4.7.0: help adding the app to a phone (site.py INSTALL). Display only. */
.fli-wrap{background:var(--desk);padding-top:10px}
.fli-wrap[hidden]{display:none}
.fli-strip{max-width:1500px;margin:0 auto;display:flex;flex-wrap:wrap;align-items:center;gap:10px 12px;padding:10px 12px;background:var(--panel);border:2px solid var(--ink);border-radius:11px;box-shadow:3px 3px 0 var(--ink)}
.fli-ico{flex:0 0 auto;width:30px;height:44px;color:var(--ink)}
.fli-strip p{flex:1 1 170px;min-width:0;margin:0;font:500 13px/1.3 var(--fx-ui,sans-serif);color:var(--mute)}
.fli-strip p b{display:block;font:700 17px/1.15 var(--fx-ui,sans-serif);letter-spacing:.02em;color:var(--ink)}
.fli-acts{display:flex;gap:8px;flex:0 0 auto;align-items:center}
.fli-go{min-height:42px;padding:0 14px;border:2px solid var(--ink);border-radius:6px;background:var(--accent);color:var(--panel);font:700 15px/1 var(--fx-ui,sans-serif);letter-spacing:.06em;text-transform:uppercase;box-shadow:3px 3px 0 var(--ink);cursor:pointer}
.fli-go:active{transform:translate(3px,3px);box-shadow:none}
.fli-no{min-height:42px;padding:0 10px;border:0;background:none;color:var(--mute);font:700 13px/1 var(--fx-ui,sans-serif);letter-spacing:.08em;text-transform:uppercase;text-decoration:underline;text-underline-offset:3px;cursor:pointer}
.fli-go:focus-visible,.fli-no:focus-visible,.fli-x:focus-visible,.fli-seg button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.fli-ov{position:fixed;inset:0;z-index:95;display:flex;align-items:flex-end;justify-content:center;background:rgba(14,20,17,.74);padding:env(safe-area-inset-top,0px) 0 0}
.fli-ov[hidden]{display:none}
.fli-sheet{box-sizing:border-box;width:100%;max-width:560px;max-height:92vh;max-height:92dvh;overflow:auto;overscroll-behavior:contain;background:var(--panel);color:var(--ink);border:2px solid var(--ink);border-bottom:0;border-radius:14px 14px 0 0;padding:16px 16px calc(18px + env(safe-area-inset-bottom,0px));padding-right:max(16px,calc(var(--sar,0px) + 16px))}
@media (min-width:700px){.fli-ov{align-items:center}.fli-sheet{border-bottom:2px solid var(--ink);border-radius:14px;box-shadow:6px 6px 0 var(--ink)}}
@media (prefers-reduced-motion:no-preference){.fli-ov:not([hidden]) .fli-sheet{animation:fli-up .26s cubic-bezier(.2,.8,.2,1)}}
@keyframes fli-up{from{transform:translateY(24px);opacity:0}to{transform:none;opacity:1}}
.fli-hd{display:flex;align-items:flex-start;gap:10px}
.fli-hd div{flex:1 1 auto;min-width:0}
.fli-lbl{display:block;font:600 10px/1.3 var(--mono,monospace);letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}
.fli-hd h2{margin:4px 0 0;font:400 23px/1.1 var(--display,serif);text-wrap:balance}
.fli-x{flex:0 0 auto;width:42px;height:42px;border:2px solid var(--ink);border-radius:6px;background:var(--paper);color:var(--ink);font:700 22px/1 var(--fx-ui,sans-serif);cursor:pointer}
.fli-seg{display:grid;grid-template-columns:1fr 1fr;gap:3px;margin-top:14px;padding:3px;background:#000;border-radius:9px}
.fli-seg button{min-height:42px;border:0;border-radius:6px;background:none;color:#9aa79d;font:700 15px/1 var(--fx-ui,sans-serif);letter-spacing:.08em;text-transform:uppercase;cursor:pointer}
.fli-seg button[aria-selected="true"]{background:linear-gradient(#ffdc8f,#ffb833);color:#1d1404}
.fli-note{margin-top:12px;padding:12px 12px 12px 16px;background:var(--paper);border:1px solid var(--rule);border-left:3px double var(--margin);border-radius:2px}
.fli-note strong{display:block;font:700 17px/1.2 var(--fx-ui,sans-serif);letter-spacing:.02em}
.fli-note p{margin:4px 0 0;font:400 14px/1.4 var(--text,serif)}
.fli-note .fli-go{margin-top:10px}
.fli-warn{border-left-color:var(--bad)}
.fli-or{margin:14px 0 0;font:600 10px/1.3 var(--mono,monospace);letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}
.fli-steps{list-style:none;margin:12px 0 0;padding:0;display:grid;gap:10px}
.fli-steps li{display:grid;grid-template-columns:132px minmax(0,1fr);gap:12px;align-items:center;padding:8px;border:2px solid var(--ink);border-radius:3px;background:var(--panel)}
@media (max-width:359px){.fli-steps li{grid-template-columns:108px minmax(0,1fr);gap:9px}}
.fli-pic{display:block;width:100%;height:auto;background:var(--paper);border:1px solid var(--rule);border-radius:2px}
.fli-pic .s{fill:none;stroke:var(--ink);stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.fli-pic .b{fill:var(--panel);stroke:var(--ink);stroke-width:2}
.fli-pic .l{fill:none;stroke:var(--rule);stroke-width:3;stroke-linecap:round}
.fli-pic .k{fill:var(--ink)}
.fli-pic .r{fill:none;stroke:var(--bad);stroke-width:2.5}
.fli-pic .r2{fill:none;stroke:var(--bad);stroke-width:1}
.fli-pic .m{fill:none;stroke:var(--bad);stroke-width:2.5;stroke-linecap:round}
.fli-pic text{font:600 8px var(--mono,monospace);fill:var(--ink)}
.fli-pic text.q{fill:var(--mute)}
.fli-n{display:block;font:800 13px/1 var(--fx-num,sans-serif);letter-spacing:.12em;color:var(--mute)}
.fli-steps strong{display:block;margin-top:3px;font:700 18px/1.15 var(--fx-ui,sans-serif);letter-spacing:.02em}
.fli-steps p{margin:4px 0 0;font:400 13.5px/1.4 var(--text,serif);color:var(--ink)}
.fli-foot{margin:14px 0 0;font:400 13.5px/1.45 var(--text,serif);color:var(--mute)}
.fli-done{display:block;width:100%;margin-top:14px}
</style>
<script>/* Fair Line v4.7.0: help adding the app to a phone. Shows a slip above the page on a phone that has not saved the app,
and a sheet of pictured steps for that phone. Never shows in the saved app, on a computer, or inside another page. Display only. */
(function(){var W=window,d=document,R=d.documentElement;
try{if(W.top!==W)return}catch(e){return}
var ua=navigator.userAgent||'';
var IOS=/iPad|iPhone|iPod/.test(ua)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1),AND=/Android/i.test(ua);
function saved(){try{return navigator.standalone===true||!!(W.matchMedia&&W.matchMedia('(display-mode: standalone)').matches)}catch(e){return false}}
var APP=/Twitter/i.test(ua)?'X':/Instagram/i.test(ua)?'Instagram':/Barcelona/.test(ua)?'Threads':/FBAN|FBAV|FB_IAB/.test(ua)?'Facebook':/TikTok|musical_ly|BytedanceWebview/i.test(ua)?'TikTok':/LinkedInApp/i.test(ua)?'LinkedIn':/Snapchat/i.test(ua)?'Snapchat':'';
var INAPP=!!APP||(IOS&&!/Safari\//.test(ua))||(AND&&/; wv\)/.test(ua));
var IOSALT=IOS&&/CriOS|FxiOS|EdgiOS|OPiOS|DuckDuckGo/.test(ua),SAM=AND&&/SamsungBrowser/i.test(ua);
var T={en:{
 t:'Add Fair Line to your phone',sub:'Opens full screen, like an app. No App Store.',subIn:'This screen cannot add apps. See how to get around it.',
 how:'Show me how',inst:'Install',no:'Not now',lbl:'No App Store needed',close:'Close',done:'Done',ios:'iPhone',and:'Android',step:'STEP',
 one:'One tap on this phone',oneP:'Your browser can add Fair Line for you.',oneB:'Install Fair Line',or:'Or do it by hand',
 inT:'First, leave this in-app browser',inTn:"First, leave {app}'s browser",inI:'It cannot add apps to your phone. Tap the three dots or the compass on this screen, then choose Open in Safari. Or copy the link and paste it into Safari.',
 inA:'It cannot add apps to your phone. Tap the three dots on this screen, then choose Open in Chrome. Or copy the link and paste it into Chrome.',copy:'Copy the link',copied:'Link copied',
 i1:'Tap Share',i1p:'The square with an arrow, at the bottom of Safari. If you do not see it, tap the three dots first.',i1alt:'The square with an arrow, next to the address bar. If it is missing, open this page in Safari.',
 i2:'Tap Add to Home Screen',i2p:'Scroll down the list to find it.',i3:'Tap Add',i3p:'If you see Open as Web App, leave it on. Fair Line lands on your home screen.',
 a1:'Tap the three dots',a1p:'Top right corner of Chrome.',a2:'Tap Add to Home screen',a2p:'On some phones it says Install app.',a3:'Tap Install',a3p:'Fair Line lands on your home screen.',
 s1:'Tap the three lines',s1p:'Bottom right corner of Samsung Internet.',s2:'Tap Add page to, then Home screen',s2p:'On some phones it says Add to.',s3:'Tap Add',
 foot:'After that, open Fair Line from the new icon. It runs full screen and keeps the last board for when you have no signal.',
 pShare:'Share',pAdd:'Add to Home Screen',pAddA:'Add to Home screen',pBtn:'Add',pCancel:'Cancel',pInst:'Install',pOpen:'Open in Safari',pOpenA:'Open in Chrome',pHome:'Home screen'},
es:{
 t:'Agrega Fair Line a tu teléfono',sub:'Se abre a pantalla completa, como una app. Sin App Store.',subIn:'Esta pantalla no puede agregar apps. Mira cómo resolverlo.',
 how:'Ver cómo',inst:'Instalar',no:'Ahora no',lbl:'Sin App Store',close:'Cerrar',done:'Listo',ios:'iPhone',and:'Android',step:'PASO',
 one:'Un toque en este teléfono',oneP:'Tu navegador puede agregar Fair Line por ti.',oneB:'Instalar Fair Line',or:'O hazlo a mano',
 inT:'Primero, sal de este navegador interno',inTn:'Primero, sal del navegador de {app}',inI:'No puede agregar apps a tu teléfono. Toca los tres puntos o la brújula en esta pantalla y elige Abrir en Safari. O copia el enlace y pégalo en Safari.',
 inA:'No puede agregar apps a tu teléfono. Toca los tres puntos en esta pantalla y elige Abrir en Chrome. O copia el enlace y pégalo en Chrome.',copy:'Copiar el enlace',copied:'Enlace copiado',
 i1:'Toca Compartir',i1p:'El cuadro con una flecha, en la parte de abajo de Safari. Si no lo ves, toca primero los tres puntos.',i1alt:'El cuadro con una flecha, junto a la barra de direcciones. Si no aparece, abre esta página en Safari.',
 i2:'Toca Agregar a Inicio',i2p:'Baja por la lista para encontrarlo. En algunos teléfonos dice Añadir a pantalla de inicio.',i3:'Toca Agregar',i3p:'Si ves Abrir como app web, déjalo activado. Fair Line queda en tu pantalla de inicio.',
 a1:'Toca los tres puntos',a1p:'Esquina superior derecha de Chrome.',a2:'Toca Agregar a la pantalla principal',a2p:'En algunos teléfonos dice Instalar app.',a3:'Toca Instalar',a3p:'Fair Line queda en tu pantalla de inicio.',
 s1:'Toca las tres líneas',s1p:'Esquina inferior derecha de Samsung Internet.',s2:'Toca Agregar página a y luego Pantalla de inicio',s2p:'En algunos teléfonos dice Agregar a.',s3:'Toca Agregar',
 foot:'Después, abre Fair Line desde el nuevo ícono. Se abre a pantalla completa y guarda el último tablero para cuando no tengas señal.',
 pShare:'Compartir',pAdd:'Agregar a Inicio',pAddA:'Instalar app',pBtn:'Agregar',pCancel:'Cancelar',pInst:'Instalar',pOpen:'Abrir en Safari',pOpenA:'Abrir en Chrome',pHome:'Pantalla de inicio'}};
function L(){return R.getAttribute('data-fl-lang')==='es'?T.es:T.en}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function svg(body,alt){return '<svg class="fli-pic" viewBox="0 0 132 96" role="img" aria-label="'+esc(alt)+'">'+body+'</svg>'}
var RING=function(x,y,r){return '<circle class="r" cx="'+x+'" cy="'+y+'" r="'+r+'"/><circle class="r2" cx="'+x+'" cy="'+y+'" r="'+(r+3.5)+'"/>'};
var BOX=function(x,y,w,h){return '<rect class="r" x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="6"/><rect class="r2" x="'+(x-3.5)+'" y="'+(y-3.5)+'" width="'+(w+7)+'" height="'+(h+7)+'" rx="9"/>'};
function TX(x,y,str,max){var w=Math.min(max,str.length*4.800);return '<text x="'+x+'" y="'+y+'" textLength="'+w.toFixed(1)+'" lengthAdjust="spacingAndGlyphs">'+esc(str)+'</text>'}
var PAGE='<rect class="b" x="8" y="8" width="116" height="36" rx="3"/><path class="l" d="M16 18h56M16 26h84M16 34h40"/>';
var TILE=function(x,y){return '<rect class="b" x="'+x+'" y="'+y+'" width="26" height="26" rx="6"/><circle class="m" cx="'+(x+13)+'" cy="'+(y+13)+'" r="8"/><path class="m" d="M'+(x+9)+' '+(y+11)+'h8M'+(x+9)+' '+(y+15.5)+'h8"/>'};
var P={
 iShare:function(l){return svg(PAGE+'<rect class="b" x="8" y="54" width="116" height="32" rx="16"/><path class="s" d="M26 64l-6 6 6 6M40 64l6 6-6 6"/><rect class="b" x="54" y="63" width="30" height="14" rx="7"/><path class="s" d="M98 68v9h14v-9M105 72V59M100.500 63.500l4.500-4.500 4.500 4.500"/>'+RING(105,69,14),l.pShare)},
 iShareAlt:function(l){return svg('<rect class="b" x="8" y="12" width="116" height="32" rx="16"/><rect class="b" x="18" y="21" width="62" height="14" rx="7"/><path class="s" d="M96 26v9h14v-9M103 30V17M98.500 21.500l4.500-4.500 4.500 4.500"/>'+RING(103,27,14)+'<rect class="b" x="8" y="54" width="116" height="34" rx="3"/><path class="l" d="M16 64h56M16 72h84M16 80h40"/>',l.pShare)},
 iRow:function(l){return svg('<rect class="b" x="8" y="6" width="116" height="84" rx="8"/><path class="l" d="M20 20h60M20 74h48"/><path class="s" d="M8 32h116M8 62h116"/><rect class="s" x="18" y="40" width="14" height="14" rx="3"/><path class="s" d="M25 43.500v7M21.500 47h7"/>'+TX(38,50,l.pAdd,76)+''+BOX(12,35,108,24),l.pAdd)},
 iAdd:function(l){return svg('<rect class="b" x="8" y="6" width="116" height="84" rx="8"/><text class="q" x="16" y="23">'+esc(l.pCancel)+'</text><text x="113" y="23" text-anchor="end">'+esc(l.pBtn)+'</text><path class="s" d="M8 34h116"/>'+TILE(18,46)+'<text x="52" y="57">Fair Line</text><path class="l" d="M52 66h44"/>'+BOX(113-l.pBtn.length*4.900-6,11,l.pBtn.length*4.900+12,18),l.pBtn)},
 aDots:function(l){return svg('<rect class="b" x="8" y="10" width="116" height="30" rx="4"/><rect class="b" x="16" y="18" width="72" height="14" rx="7"/><circle class="k" cx="108" cy="19" r="2"/><circle class="k" cx="108" cy="25" r="2"/><circle class="k" cx="108" cy="31" r="2"/>'+RING(108,25,13)+'<rect class="b" x="8" y="50" width="116" height="38" rx="3"/><path class="l" d="M16 60h56M16 68h84M16 76h40"/>','Chrome')},
 aRow:function(l){return svg('<rect class="b" x="8" y="6" width="116" height="84" rx="8"/><path class="l" d="M20 20h60M20 74h48"/><path class="s" d="M8 32h116M8 62h116"/><rect class="s" x="19" y="39" width="11" height="16" rx="2"/><path class="s" d="M24.500 43v6M22 47l2.500 2.500 2.500-2.500"/>'+TX(36,50,l.pAddA,78)+''+BOX(12,35,108,24),l.pAddA)},
 aInst:function(l){return svg('<rect class="b" x="8" y="8" width="116" height="80" rx="8"/>'+TILE(18,18)+'<text x="52" y="29">Fair Line</text><path class="l" d="M52 38h44"/><text class="q" x="62" y="72" text-anchor="end">'+esc(l.pCancel)+'</text><text x="112" y="72" text-anchor="end">'+esc(l.pInst)+'</text>'+BOX(112-l.pInst.length*4.900-6,60,l.pInst.length*4.900+12,18),l.pInst)},
 sLines:function(l){return svg(PAGE+'<rect class="b" x="8" y="54" width="116" height="32" rx="4"/><path class="s" d="M24 64l-6 6 6 6M38 64l6 6-6 6"/><rect class="s" x="58" y="63" width="14" height="14" rx="3"/><path class="s" d="M98 64h14M98 70h14M98 76h14"/>'+RING(105,70,14),'Samsung Internet')},
 sRow:function(l){return svg('<rect class="b" x="8" y="6" width="116" height="84" rx="8"/><path class="l" d="M20 20h60M20 74h48"/><path class="s" d="M8 32h116M8 62h116"/><path class="s" d="M19 47h12M25 41v12"/>'+TX(38,50,l.pHome,76)+''+BOX(12,35,108,24),l.pHome)},
 inapp:function(l,and){return svg('<rect class="b" x="8" y="8" width="116" height="30" rx="4"/><path class="l" d="M18 23h44"/><circle class="k" cx="84" cy="23" r="2"/><circle class="k" cx="91" cy="23" r="2"/><circle class="k" cx="98" cy="23" r="2"/>'+(and?'':'<circle class="s" cx="113" cy="23" r="6"/><path class="s" d="M115.500 20.500l-1.800 4.200-4.200 1.800 1.800-4.200z"/>')+RING(91,23,13)+'<rect class="b" x="8" y="50" width="116" height="34" rx="6"/>'+TX(20,71,and?l.pOpenA:l.pOpen,92)+''+BOX(12,56,108,22),and?l.pOpenA:l.pOpen)}};
var deferred=null,wrap=null,ov=null,osTab=IOS?'ios':AND?'and':'ios',back=null;
function get(k){try{return localStorage.getItem(k)}catch(e){return null}}
function put(k,v){try{localStorage.setItem(k,v)}catch(e){}}
function hushed(){var t=+get('fl-install-hide')||0;return get('fl-install-done')==='1'||(t&&Date.now()-t<14*864e5)}
function strip(){if(!wrap)return;var l=L(),show=(IOS||AND)&&!saved()&&!hushed();wrap.hidden=!show;if(!show)return;
 wrap.innerHTML='<div class="fli-strip"><svg class="fli-ico" viewBox="0 0 30 44" aria-hidden="true"><rect x="3" y="2" width="24" height="40" rx="5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M15 12v14M9.500 20.500l5.500 5.500 5.500-5.500" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M11 35h8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'+
 '<p><b>'+esc(l.t)+'</b>'+esc(INAPP?l.subIn:l.sub)+'</p><div class="fli-acts"><button type="button" class="fli-go" data-fli="'+(deferred&&!INAPP?'inst':'how')+'">'+esc(deferred&&!INAPP?l.inst:l.how)+'</button><button type="button" class="fli-no" data-fli="no">'+esc(l.no)+'</button></div></div>'}
function steps(l){var S;
 if(osTab==='ios')S=[[IOSALT?P.iShareAlt(l):P.iShare(l),l.i1,IOSALT?l.i1alt:l.i1p],[P.iRow(l),l.i2,l.i2p],[P.iAdd(l),l.i3,l.i3p]];
 else if(SAM)S=[[P.sLines(l),l.s1,l.s1p],[P.sRow(l),l.s2,l.s2p],[P.iAdd(l),l.s3,l.a3p]];
 else S=[[P.aDots(l),l.a1,l.a1p],[P.aRow(l),l.a2,l.a2p],[P.aInst(l),l.a3,l.a3p]];
 return '<ol class="fli-steps">'+S.map(function(s,i){return '<li>'+s[0]+'<div><span class="fli-n">'+l.step+' 0'+(i+1)+'</span><strong>'+esc(s[1])+'</strong><p>'+esc(s[2])+'</p></div></li>'}).join('')+'</ol>'}
function sheet(){var l=L(),mine=(osTab==='ios'&&IOS)||(osTab==='and'&&AND),h='<div class="fli-sheet" role="dialog" aria-modal="true" aria-labelledby="fliT"><div class="fli-hd"><div><span class="fli-lbl">'+esc(l.lbl)+'</span><h2 id="fliT">'+esc(l.t)+'</h2></div><button type="button" class="fli-x" data-fli="close" aria-label="'+esc(l.close)+'">&times;</button></div>'+
 '<div class="fli-seg" role="tablist"><button type="button" role="tab" data-fli="ios" aria-selected="'+(osTab==='ios')+'">'+l.ios+'</button><button type="button" role="tab" data-fli="and" aria-selected="'+(osTab==='and')+'">'+l.and+'</button></div>';
 if(INAPP&&mine)h+='<div class="fli-note fli-warn"><strong>'+esc(APP?l.inTn.replace('{app}',APP):l.inT)+'</strong><p>'+esc(osTab==='ios'?l.inI:l.inA)+'</p>'+P.inapp(l,osTab==='and').replace('class="fli-pic"','class="fli-pic" style="max-width:200px;margin-top:10px"')+'<button type="button" class="fli-go" data-fli="copy">'+esc(l.copy)+'</button></div>';
 if(deferred&&osTab==='and'&&AND&&!INAPP)h+='<div class="fli-note"><strong>'+esc(l.one)+'</strong><p>'+esc(l.oneP)+'</p><button type="button" class="fli-go" data-fli="inst">'+esc(l.oneB)+'</button></div><p class="fli-or">'+esc(l.or)+'</p>';
 h+=steps(l)+'<p class="fli-foot">'+esc(l.foot)+'</p><button type="button" class="fli-go fli-done" data-fli="close">'+esc(l.done)+'</button></div>';
 ov.innerHTML=h}
function open(){if(!ov)return;var was=!ov.hidden;back=d.activeElement;sheet();ov.hidden=false;d.body.style.overflow='hidden';var x=ov.querySelector('.fli-x');if(x)x.focus();if(!was)try{if(W.FL_NAV)W.FL_NAV.open('install',shut)}catch(e){}}
function shut(){if(!ov||ov.hidden)return;ov.hidden=true;d.body.style.overflow='';try{if(W.FL_NAV)W.FL_NAV.closed('install')}catch(e){}if(back&&back.focus)try{back.focus()}catch(e){}}
function install(){if(!deferred){open();return}var p=deferred;deferred=null;try{p.prompt();p.userChoice.then(function(c){if(c&&c.outcome==='accepted'){put('fl-install-done','1');shut()}strip()},function(){strip()})}catch(e){open()}}
function copy(b){var u=location.href.split('#')[0],l=L(),ok=function(){b.textContent=l.copied;setTimeout(function(){b.textContent=L().copy},2200)};
 if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(ok,ok);return}
 var ta=d.createElement('textarea');ta.value=u;ta.style.cssText='position:fixed;opacity:0';d.body.appendChild(ta);ta.select();try{d.execCommand('copy')}catch(e){}d.body.removeChild(ta);ok()}
function act(e){var b=e.target.closest&&e.target.closest('[data-fli]');if(!b){if(e.target===ov)shut();return}var a=b.getAttribute('data-fli');
 if(a==='how')open();else if(a==='inst')install();else if(a==='no'){put('fl-install-hide',String(Date.now()));strip()}else if(a==='close')shut();else if(a==='copy')copy(b);
 else if(a==='ios'||a==='and'){osTab=a;sheet();var t=ov.querySelector('[data-fli="'+a+'"]');if(t)t.focus()}}
function boot(){var main=d.getElementById('main');if(!main||wrap)return;
 wrap=d.createElement('div');wrap.className='fli-wrap gut';wrap.hidden=true;main.parentNode.insertBefore(wrap,main);
 ov=d.createElement('div');ov.className='fli-ov';ov.hidden=true;d.body.appendChild(ov);
 wrap.addEventListener('click',act);ov.addEventListener('click',act);
 d.addEventListener('keydown',function(e){if(!ov||ov.hidden)return;if(e.key==='Escape'){shut();return}
  if(e.key==='Tab'){var f=ov.querySelectorAll('button');if(!f.length)return;var a=f[0],z=f[f.length-1];if(e.shiftKey&&d.activeElement===a){e.preventDefault();z.focus()}else if(!e.shiftKey&&d.activeElement===z){e.preventDefault();a.focus()}}});
 strip();
 try{new MutationObserver(function(){strip();if(ov&&!ov.hidden)sheet()}).observe(R,{attributes:true,attributeFilter:['data-fl-lang']})}catch(e){}
 if(/^#install\b/.test(location.hash)&&!saved())setTimeout(open,400);
 W.addEventListener('hashchange',function(){if(/^#install\b/.test(location.hash)&&!saved())open()})}
W.addEventListener('beforeinstallprompt',function(e){e.preventDefault();deferred=e;strip();if(ov&&!ov.hidden)sheet()});
W.addEventListener('appinstalled',function(){deferred=null;put('fl-install-done','1');shut();strip()});
W.FL_INSTALL={open:function(){open()},state:function(){return{ios:IOS,android:AND,inapp:INAPP,app:APP,saved:saved(),oneTap:!!deferred}}};
if(d.readyState==='loading')d.addEventListener('DOMContentLoaded',boot);else boot();
})();</script>"""
head=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{lead}
<meta name="description" content="{DESC}">
<meta name="robots" content="noindex,follow">
<meta property="og:type" content="website"><meta property="og:site_name" content="Fair Line"><meta property="og:title" content="Fair Line: NBA, NFL and College Prop Research">
<meta property="og:description" content="{DESC}"><meta property="og:url" content="{URL}">
<meta property="og:image" content="{URL}og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Fair Line: NBA, NFL and college player props, with a tote board showing a fair line, the desk's chance and the edge">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="Fair Line: NBA, NFL and College Prop Research"><meta name="twitter:description" content="{DESC}"><meta name="twitter:image" content="{URL}og.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Fair Line">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="theme-color" content="#f5f7ea" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#22302a" media="(prefers-color-scheme: dark)">
<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icon-180.png"><link rel="icon" type="image/png" href="icon-192.png">
<style>:root{{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}body{{margin:0;font:14px system-ui,sans-serif}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>
{COLFIX}
{INSTALL}
<script>if('serviceWorker' in navigator&&location.protocol==='https:'&&/github\\.io$/.test(location.hostname))addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{{}}));</script>
</head><body>
"""
open(D+"index.html","w").write(head+body+"\n</body></html>\n")
json.dump({"name":"Fair Line","short_name":"Fair Line","description":DESC,"start_url":".","scope":".","display":"standalone","background_color":"#cdd8c4","theme_color":"#f5f7ea",
           "icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]},open(D+"manifest.webmanifest","w"),indent=1)
R=["nfl.json","splits_nba.json","splits_nfl.json","nba_match.json","sim_nba.json","sim_nfl.json","cbb.json", "cbb_props.json"]      # fetched when their sheet or tab opens (sim: v3.20)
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
  net.catch(() => {});      // v4.13.1: if the saved copy already answered, a later network failure is not left unhandled
  e.respondWith(late(net, 6000).catch(() => saved().then(hit => hit || net.catch(() => saved().then(h => h || Response.error())))));
});
"""
open(D+"sw.js","w").write(SW.replace("__VER__",VER).replace("__RESEARCH__",", ".join(f"'research/{f}'" for f in R if os.path.exists(D+"research/"+f))))
open(D+".nojekyll","w").write("")
print("site:",sorted(os.listdir(D)),os.path.getsize(D+"index.html")//1024,"KB")
