"""Build the bilingual journal after translate_posts.py. Run with Markdown 3.8."""
import html
import json
import math
import re
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape as xml

import markdown

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://zohrehshirvalian.ir"
LABELS = {
    "fa": dict(p="مطالب سیاسی", s="مطالب جامعه‌شناسی", e="مطالب اقتصادی", d="مطالب دیجیتال"),
    "en": dict(p="Politics", s="Sociology", e="Economics", d="Digital"),
}
LANGS = ("fa", "en")


def esc(value):
    return html.escape(str(value or ""), quote=True)


def url(post, lang):
    return ("/en" if lang == "en" else "") + "/articles/" + post["slug"] + "/"


def cover(post):
    path = post.get("image") or ""
    if path.startswith(("/uploads/", "uploads/")) and ".." not in path.split("/"):
        return "/" + quote(path.lstrip("/"), safe="/")
    return ""


def minutes(post):
    return max(1, math.ceil(len((post.get("body") or "").split()) / 200))


ICONS = {
    "next": '<path d="M4 12h16m-7-7 7 7-7 7"/>',
    "back": '<path d="M20 12H4m7-7-7 7 7 7"/>',
    "up": '<path d="M12 20V4m-7 7 7-7 7 7"/>',
    "down": '<path d="m6 9 6 6 6-6"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
    "time": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "copy": '<rect x="8" y="8" width="13" height="13" rx="3"/><path d="M16 5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.2M3 12h.2M3 18h.2"/>',
}


def icon(kind):
    return (f'<svg class="ji ji-{kind}" width="19" height="19" viewBox="0 0 24 24" '
            'aria-hidden="true" focusable="false" fill="none" stroke="currentColor" '
            f'stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">{ICONS[kind]}</svg>')


def meta(post, lang):
    fa = lang == "fa"
    date = esc(post.get("date"))
    count = str(minutes(post))
    if fa:
        count = count.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
    label = esc(LABELS[lang].get(post.get("category") or "d", ""))
    return f'''<div class="jmeta">
      <span class="jtopic">{label}</span>
      <time datetime="{date}" dir="auto">{date}</time>
      <span class="jtime">{icon("time")}{count} {"دقیقه مطالعه" if fa else "min read"}</span>
    </div>'''


SHARED_CSS = """
:root{--ink:#2c2041;--plum:#56347e;--iris:#7046a1;--soft:#f1eafb;--paper:#faf7f2;
  --rule:#e4dae9;--muted:#665d72;--lift:0 10px 24px #44256817}
:where(a,button,summary,input,[tabindex]):focus-visible{outline:3px solid #9255c6;outline-offset:4px}
:where(a,button,summary){touch-action:manipulation}
.ji{display:inline-block;flex:none;vertical-align:middle;pointer-events:none}
[dir=rtl] :is(.ji-next,.ji-back){transform:scaleX(-1)}
.jmeta,.jtime,.jtopic{display:flex;align-items:center}
.jmeta{flex-wrap:wrap;gap:8px 14px;color:var(--muted);font-size:13px;font-weight:500;line-height:1.55}
.jtopic{gap:7px;border-radius:20px;background:var(--soft);color:var(--plum);font-weight:700;padding:5px 12px}
.jtopic:before{content:'';width:6px;height:6px;border-radius:50%;background:#8856b4}
.jtime{gap:5px;margin-inline-start:auto}
.jtime .ji{width:16px;height:16px;color:var(--iris)}
.jmeta time,.jtime{white-space:nowrap}
a.jbtn,button.jbtn{display:inline-flex;align-items:center;justify-content:center;gap:9px;min-height:46px;
  padding:10px 19px;border-radius:30px;text-decoration:none;cursor:pointer;background:white;
  border:1px solid #d5c4e3;color:var(--plum);font:inherit;font-weight:650;font-size:14px;line-height:1.55;
  transition:transform .2s,box-shadow .22s,background-color .2s,border-color .2s,color .2s}
.jbtn.solid{background:var(--plum);border-color:var(--plum);color:white;box-shadow:0 4px 11px #5134781e}
.jbtn .ji{transition:translate .2s}
.jbtn:focus-visible{outline:3px solid #955fc5;outline-offset:4px}
@media(hover:hover) and (pointer:fine){
  .jbtn:hover{background:#f5eefc;border-color:#976bbe;transform:translateY(-2px);box-shadow:var(--lift)}
  .jbtn.solid:hover{background:#7144a0;border-color:#7144a0;box-shadow:0 7px 17px #54317b38}
  .jbtn:hover .ji-next,.jbtn:hover .ji-back{translate:3px}
  [dir=rtl] .jbtn:hover .ji-next,[dir=ltr] .jbtn:hover .ji-back{translate:-3px}
  [dir=rtl] .jbtn:hover .ji-back{translate:3px}
  .jbtn:hover .ji-up{translate:0 -3px}
}
.jbtn:active,.jbtn.solid:active{transform:scale(.97);box-shadow:none}
@media(max-width:520px){
  .jmeta{font-size:12px;gap:7px 10px}.jtopic{padding:5px 9px;gap:5px}.jtime{gap:4px}
}
@media(max-width:385px){.jtime{margin-inline-start:0}.jmeta{column-gap:8px}}
@media(prefers-reduced-motion:reduce){
  html{scroll-behavior:auto!important}
  *,*::before,*::after{animation:none!important;transition:none!important}
  .jbtn,.jbtn .ji,.post,.jmedia img,.toc-link{translate:none!important}
  .jbtn,.post,.jmedia img,.toc-link{transform:none!important}
}
"""

DATE_JS = """
document.querySelectorAll('time[datetime]').forEach(t => {
  const d = new Date(t.dateTime + 'T12:00:00Z');
  const fa = t.closest('[lang]').lang === 'fa';
  if (!Number.isNaN(+d)) t.textContent = new Intl.DateTimeFormat(
    fa ? 'fa-IR' : 'en-GB', {dateStyle:'long', timeZone:'UTC'}).format(d);
});
"""

HOME_CSS = """
/* Keep the existing portfolio palette, fixed language switch and section order. */
header{padding-right:122px;min-height:70px}
header b,.ey{direction:ltr;unicode-bidi:isolate}
.hero:before{left:-60px;top:-135px;background:radial-gradient(circle,#d5bbecb0,transparent 69%)}
html[lang=en] .hero:before{left:auto;right:-60px}
header .langswitch{height:48px}
.intro small,.bio-lines span,.quick b,.quick small{text-wrap:balance}
.quick b{display:block;line-height:1.55}.quick small{margin-top:5px}
.quick small,.doc small,.ey{color:#694391}
footer{padding-inline:max(6%,(100% - 792px)/2)}
@media(max-width:649px){
  .hero{padding-top:22px;padding-bottom:30px}
  .hero .bio-lines{line-height:1.8}
  .hero .quick{margin-block:16px}
  .intro small{display:block;line-height:1.75}
  .hero .quick a{padding:10px}
  .quick a small{font-size:11.5px}
  #journal .jcopy p{line-height:1.8}
}
@media(min-width:650px){header{padding-left:max(5%,(100% - 1020px)/2);padding-right:max(122px,(100% - 1020px)/2)}}

.ey{text-align:right}html[lang=en] .ey{text-align:left}
header nav{gap:clamp(10px,2vw,24px);font-size:14px;align-items:center}
header nav a{display:inline-flex;align-items:center;min-height:44px;font-weight:600;transition:color .2s}
header nav a:hover,header nav a:focus-visible{color:var(--iris);text-decoration:underline;text-underline-offset:7px}
.langswitch{direction:rtl;top:11px;right:12px;border:1px solid var(--rule)}
.langswitch button{display:grid;place-items:center;min-width:40px;height:40px;font-size:13px;border-color:transparent}
.langswitch button:not(.on):hover{background:var(--soft)}
.bio-lines{font-size:16px}
.intro small{font-size:14px;color:var(--plum)}
.quick a{animation-fill-mode:backwards}
.quick small,.doc small{font-size:12px}
.socialgrid .pill,.civil .pill{min-height:44px;font-size:13px}
.socialgrid .pill{padding:8px 10px}
.socialgrid svg.academic{background:none}
.socialgrid .pill:last-child:nth-child(odd){grid-column:1/-1}
@media(min-width:650px){
  .socialgrid{grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
  .socialgrid .pill:last-child:nth-child(odd){grid-column:auto}
}
@media(max-width:649px){
  header{padding:9px 110px 9px 12px;min-height:66px}
  .langswitch{top:9px;right:8px}
  header nav{flex:1;justify-content:space-between;font-size:clamp(11px,3vw,13px);gap:4px;line-height:1.4}
  header b{display:none}
  .quick a{padding:12px 10px;font-size:14px}.quick small{line-height:1.7;margin-top:5px}
  .intro small{font-size:13px}.bio-lines{font-size:14px}
  .socialgrid .pill{font-size:12px;gap:5px;padding:8px 4px}
  .socialgrid .pill:last-child:nth-child(odd){justify-self:center;width:calc(50% - 4px)}
  h2{font-size:24px;line-height:1.6}
}
@media(max-width:350px){header nav{font-size:10.5px}header{padding-right:106px;padding-left:7px}}
#academic,#papers,#digital,#journal{scroll-margin-top:78px}
.project>a,.civil .pill{position:relative;display:inline-flex;align-items:center;min-height:44px;
  background:#fff;color:#483265;border:0;border-radius:30px;padding:9px 17px;font-size:14px;font-weight:650;
  transition:transform .2s,box-shadow .2s}
.project:first-of-type>a{color:#154b3d}
.project>a:hover,.civil .pill:hover{transform:translateY(-2px);box-shadow:0 6px 15px #27143a30}
.project .ey,.project>a,.civil .pill{z-index:1}
.project:after,.civilmark{pointer-events:none}
.project{isolation:isolate}
.project:before{position:absolute;content:'';inset:0;background:#17072726;z-index:-1}
.project strong{font-size:32px}
.skill summary{line-height:1.5;padding-block:10px}
.skill{padding:7px 0 10px}
#papers .doc h4{font-size:15px}
footer a{display:inline-flex;align-items:center;min-height:44px;margin:0 0 5px 0;padding:5px 15px;
  border:1px solid #ffffff61;border-radius:24px;font-size:14px;margin-inline-end:7px}
footer a:hover{background:#ffffff24}
#journal{padding-top:32px;padding-bottom:58px;display:grid;grid-template-columns:1fr minmax(240px,40%);
  column-gap:16px;align-items:center}
#journal>*{min-width:0;grid-column:1/-1}
#journal h2{grid-column:1;margin:8px 0 10px;line-height:1.55}
#journal #search{grid-column:2;min-height:48px;padding:10px 16px;border-radius:16px;line-height:1.7;
  font-size:16px;color:var(--ink);border:1px solid #daccdf;box-shadow:0 2px 6px #59348305}
#search::placeholder{color:#71667b;font-size:14px}
#journal #search:focus{border-color:var(--iris);outline:3px solid #a579cf40;outline-offset:1px}
#journal .filters{gap:8px;margin:14px 0 22px}
.filters button{min-height:44px;padding:8px 15px;font-size:13px;line-height:1.5;
  background:white;color:var(--plum);font-weight:550;transition:background .2s,color .2s}
.filters button.on{background:#e8d9f6;color:#48206f;border-color:#ac8bcd;font-weight:750}
.filters button:not(.on):hover{background:#f6effc;border-color:var(--iris)}
#journal .post{position:relative;display:flex;align-items:stretch;gap:22px;flex-direction:column;
  background:#fffeff;border:1px solid var(--rule);border-radius:23px;padding:22px;
  box-shadow:0 7px 22px #4e316309;transition:box-shadow .25s,border-color .25s;margin:0 0 20px}
.jbody{display:flex;align-items:center;gap:24px}
.jcopy{flex:1;min-width:0;overflow-wrap:anywhere}
.jmedia{flex:0 0 39%;border-radius:15px;overflow:hidden;background:var(--soft);aspect-ratio:16/9}
.jmedia img{display:block;width:100%;height:100%;object-fit:contain;transition:transform .45s}
.jcopy h3{margin:0 0 9px;font-size:clamp(18px,2.1vw,21px);line-height:1.7;
  color:var(--ink);text-wrap:balance;transition:color .2s}
.jcopy p{font-size:15px;line-height:1.95;margin:0 0 17px;display:-webkit-box;-webkit-line-clamp:3;
  -webkit-box-orient:vertical;overflow:hidden;color:#5e5569}
html[lang=en] .jcopy h3{line-height:1.42}
html[lang=en] .jcopy p{line-height:1.7}
#journal .jbtn{min-width:151px;gap:15px}
#journal .post:focus-within{border-color:#9c74bf;box-shadow:var(--lift)}
#journal .read:after{content:'';position:absolute;inset:0;border-radius:23px;z-index:1}
#journal .read{transform:none}
#journal .read:active{background:#452562}
#journal .jcopy p{position:relative;z-index:2;cursor:text}
@media(hover:hover) and (pointer:fine){
  #journal .post:hover{border-color:#cbb6df;box-shadow:var(--lift)}
  .post:has(.read:hover) h3{color:var(--iris)}
  .post:has(.read:hover) img{transform:scale(1.035)}
}
#empty:not([hidden]){padding:24px;background:#fff;border-radius:15px;text-align:center;margin:0;
  border:1px dashed #cdb9df}
#clearFilters{justify-self:center;margin-top:12px}
#clearFilters[hidden]{display:none}
@media(max-width:700px){
  #journal{grid-template-columns:minmax(0,1fr);padding:18px 5% 38px}
  #journal h2,#journal #search{grid-column:1/-1}
  #journal h2{margin-bottom:12px}
  #journal .post{border-radius:19px;padding:16px;gap:16px}
  #journal .filters{gap:5px;margin:12px 0 16px}
  .filters button{flex:1 0 auto;min-width:44px;padding:8px 7px;font-size:12px}

  .jbody{flex-direction:column;align-items:stretch;gap:15px}
  .jmedia{flex:none;width:100%;border-radius:12px}
  .jcopy h3{font-size:19px;line-height:1.7}
  #journal .jbtn{width:100%}
}
@media(max-width:400px){
  #journal .post{padding:13px}.jcopy h3{font-size:18px}
  .filters button{font-size:12px;padding:7px 5px}
}
@media(max-width:376px){
  #journal .filters{display:grid;grid-template-columns:repeat(6,1fr)}
  .filters button{grid-column:span 2}
  .filters button:nth-child(n+4){grid-column:span 3}
  .jmeta .jtime{margin-inline-start:auto}
  #journal .jcopy p{-webkit-line-clamp:2}
  #journal .jcopy h3{font-size:17px}
  .jmeta{font-size:11.5px}
}
@media(max-width:354px){
  .jmeta{gap:6px}
  .jmeta .jtime{margin-inline-start:0}
  .jmeta .jtopic{padding-inline:7px}
  .jmeta .jtopic:before{display:none}
  .jtime .ji{width:14px}
}
"""

def card(post, lang):
    ident = f"{lang}-{post['slug']}"
    image = cover(post)
    media = (f'<div class="jmedia"><img src="{esc(image)}" alt="{esc(post.get("image_alt"))}" '
             'width="1280" height="720" loading="lazy"></div>') if image else ""
    summary = f'<p>{esc(post["summary"])}</p>' if post.get("summary") else ""
    hidden = ' style="display:none"' if lang == "en" else ""
    cta = "مطالعهٔ کامل" if lang == "fa" else "Read article"
    return f'''<article class="post" lang="{lang}" data-language="{lang}" data-type="{esc(post.get('category','d'))}"{hidden}>
      {meta(post, lang)}
      <div class="jbody">
        {media}
        <div class="jcopy">
          <h3 id="title-{ident}">{esc(post['title'])}</h3>
          {summary}
          <a class="jbtn solid read" id="read-{ident}" aria-labelledby="read-{ident} title-{ident}" href="{url(post,lang)}">{cta}{icon("next")}</a>
        </div>
      </div>
    </article>'''


# The original home script still owns filtering and the language toggle.
# Add the enhancements after it has set the initial language.
HOME_JS = """
document.addEventListener('DOMContentLoaded', () => {
  const panel = document.getElementById('journal');
  const box = panel.querySelector('#search');
  const reset = panel.querySelector('#clearFilters');
  const empty = panel.querySelector('#empty');
  const filters = panel.querySelectorAll('[data-cat]');
  const choices = document.querySelectorAll('[data-lang]');
  box.type = 'search';
  empty.setAttribute('role','status');
  panel.append(reset);
  const compact = matchMedia('(max-width:700px)');
  const topics = {all:'همه',p:'سیاست',s:'جامعه‌شناسی',e:'اقتصاد',d:'دیجیتال'};
  function refresh(){
    const fa = document.documentElement.lang === 'fa';
    const label = fa ? 'جست‌وجو در نوشته‌ها' : 'Search articles';
    box.placeholder = label + '…';
    box.setAttribute('aria-label',label);
    reset.hidden = empty.hidden || (!box.value && panel.querySelector('[data-cat="all"]').classList.contains('on'));
    filters.forEach(b => {
      b.setAttribute('aria-pressed', b.classList.contains('on'));
      const label = fa ? b.dataset.fa : b.dataset.en;
      const short = fa ? topics[b.dataset.cat] : (b.dataset.cat === 'all' ? 'All' : label);
      b.textContent = compact.matches && short ? short : label;
    });
    document.title = fa ? 'زهره شیرولیان' : 'Zohreh Shirvalian';
  }
  if (compact.addEventListener) compact.addEventListener('change',refresh);
  else compact.addListener(refresh);
  reset.onclick = () => {
    box.value = '';
    panel.querySelector('[data-cat="all"]').click();
    box.focus({preventScroll:true});
  };
  filters.forEach(b => b.addEventListener('click', refresh));
  choices.forEach(b => {
    b.addEventListener('click', () => {
      if(b.dataset.lang !== document.documentElement.lang) box.value = '';
    }, true);
    b.addEventListener('click',refresh);
  });
  box.addEventListener('input',refresh);
  refresh();
});
"""

ARTICLE_CSS = """
@font-face{font-family:Vazirmatn;font-weight:100 900;font-display:swap;
  src:url('https://cdn.jsdelivr.net/npm/vazirmatn@33.0.3/fonts/webfonts/Vazirmatn[wght].woff2') format('woff2')}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:90px}
body{margin:0;color:var(--ink);background:var(--paper);font:17px/2.1 Vazirmatn,Tahoma,Arial,sans-serif}
html[lang=en] body{line-height:1.85}
main,nav{max-width:856px;padding-inline:28px;margin:auto}
main{padding-block:36px 64px}
header{position:sticky;top:0;z-index:5;background:#faf7f2f7;backdrop-filter:blur(16px);
  border-bottom:1px solid var(--rule)}
nav{display:grid;grid-template-columns:1fr auto 1fr;direction:ltr;align-items:center;padding-block:12px;gap:12px}
.brand{text-decoration:none;font-weight:750;color:var(--ink);font-size:16px;text-align:center;padding:6px}
.brand:hover{color:var(--iris)}
nav .jbtn{padding:9px 16px;min-height:44px}
nav .back{justify-self:start}
nav .locale{justify-self:end;min-width:112px}
#progress{height:3px;position:absolute;bottom:-1px;width:0;background:#8550ac}
h1,h2,h3,h4{color:var(--ink);line-height:1.65;text-wrap:pretty;overflow-wrap:anywhere}
h1{font-size:clamp(26px,4vw,39px);line-height:1.55;text-wrap:balance;margin:22px 0}
html[lang=en] h1{line-height:1.25}
h2{font-size:clamp(21px,2.7vw,27px);margin:1.9em 0 .6em}
h3{font-size:20px;margin-block:1.6em .55em}
.byline{display:flex;align-items:center;gap:11px;font-size:15px;font-weight:600}
.avatar{display:block;width:46px;height:46px;border-radius:50%;object-fit:cover;box-shadow:0 0 0 3px white,0 0 0 4px #d5c6e8}
img{max-width:100%;height:auto;border-radius:16px}
.cover{display:block;width:100%;margin:26px auto 0;border-radius:22px;height:auto}
aside,#toc{padding:22px;border-radius:20px;background:#fff;border:1px solid var(--rule);margin-top:30px}
#toc{padding:0;background:#f3eef9}
#toc summary{cursor:pointer;list-style:none;padding:17px 20px;display:flex;align-items:center;
  gap:10px;font-weight:700;color:var(--plum);border-radius:18px}
#toc summary::-webkit-details-marker{display:none}
#toc .ji-down{margin-inline-start:auto;transition:rotate .2s}
#toc[open] .ji-down{rotate:180deg}
#toc ol,.related{list-style:none;padding:0;display:grid;gap:8px;margin:0}
#toc ol{padding:0 14px 14px;counter-reset:section}
#toc li{counter-increment:section}
.toc-link{display:flex;align-items:center;gap:12px;min-height:48px;border-radius:13px;
  padding:11px 14px;border:1px solid #e8dfef;background:#fff;color:var(--ink);text-decoration:none;
  font-size:15px;line-height:1.7;font-weight:550;transition:box-shadow .2s,border-color .2s,color .2s}
.toc-link .ji{margin-inline-start:auto;color:var(--iris)}
#toc .toc-link:before{content:counter(section,decimal-leading-zero);color:var(--iris);font-size:14px;font-weight:650;min-width:1.6em}
html[lang=fa] #toc .toc-link:before{content:counter(section,persian)}
.toc-link:hover,.toc-link:focus-visible{border-color:#b89ad9;color:var(--plum);box-shadow:0 3px 14px #4d25611a}
article{overflow-wrap:anywhere;padding-block:14px;color:#382f44}
article a{color:#5e338e;text-underline-offset:4px;text-decoration-thickness:1px}
article a:hover{color:#3b146b;text-decoration-thickness:2px}
article p{margin:1em 0}
article ul,article ol{padding-inline:1.3em}
article li{margin-block:8px}
article li::marker{color:#845aac}
article li[dir]{text-align:start}
article li:dir(ltr){line-height:1.8}
article hr{border:0;border-top:1px solid var(--rule);margin:2em 0}
article h2:target,article h3:target{color:var(--iris)}
article blockquote{margin:1.5em 0;padding:8px 20px;background:var(--soft);border-inline-start:4px solid var(--iris);border-radius:10px}
article pre,article table{display:block;max-width:100%;overflow:auto;direction:ltr}
article table{direction:inherit;border-collapse:collapse}
th,td{border:1px solid var(--rule);padding:8px 12px}
th{background:var(--soft)}
.actions{border-top:1px solid var(--rule);padding-top:22px;display:flex;align-items:center;flex-wrap:wrap;gap:12px}
#status{font-size:14px;color:var(--plum)}
#status:empty{display:none}
.author{display:flex;gap:18px;align-items:center;background:#eee7f6}
.author .avatar{width:62px;height:62px}
.author p{margin:2px 0 0;color:#60526e;font-size:14px;line-height:1.7}
.author .jbtn{margin-inline-start:auto;white-space:nowrap}
aside h2{margin:0 0 14px;font-size:21px}
@media(max-width:670px){
  nav,main{padding-inline:5%}nav{grid-template-columns:auto auto;justify-content:space-between;gap:5px}
  nav .jbtn{font-size:13px;padding:8px 13px;gap:6px}
  nav .locale{min-width:96px}.brand{display:none}
  main{padding-block:25px 42px}h1{margin:17px 0 20px;line-height:1.62}
  .cover{margin-top:21px;border-radius:16px}article{font-size:16px;line-height:2.08}
  html[lang=en] article{line-height:1.78}
  .author{display:grid;grid-template-columns:auto 1fr;gap:16px;padding:17px}
  .author .avatar{width:52px;height:52px}.author .jbtn{grid-column:1/-1;width:100%}
  #toc,aside{margin-top:20px}#toc summary{padding:14px}
  #toc ol{padding:0 9px 9px}.toc-link{font-size:14px;gap:8px;padding:11px}
  #toc .toc-link:before{min-width:1em}
  .actions{gap:8px}.actions .jbtn{flex:auto;font-size:13px;gap:6px;padding:10px}
}
"""

ARTICLE_JS = """
const meter = document.querySelector('#progress');
function measure(){
  meter.style.width = Math.min(100,Math.max(0,100*scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight))) + '%';
}
addEventListener('scroll',measure,{passive:true});
addEventListener('resize',measure);
addEventListener('load',measure);
document.querySelector('#toc')?.addEventListener('toggle',measure);
measure();
const statusBox = document.querySelector('#status');
const fa = document.documentElement.lang === 'fa';
let timer;
document.querySelector('#share').onclick = async () => {
  try {
    await navigator.clipboard.writeText(location.href);
    statusBox.textContent = fa ? 'لینک کپی شد' : 'Link copied';
    clearTimeout(timer);
    timer = setTimeout(()=>{statusBox.textContent=''},2600);
  } catch {
    prompt(fa ? 'لینک را کپی کنید' : 'Copy this link',location.href);
  }
};
document.querySelector('#up').onclick = () => {
  document.querySelector('h1').focus({preventScroll:true});
  window.scrollTo({top:0,behavior:'auto'});
};
"""
def render_body(post, lang):
    """Preserve body links and heading IDs, skipping a repeated article headline."""
    raw = (post.get("body") or "").replace("&amp;", "&")
    md = markdown.Markdown(extensions=["extra", "toc"])
    content = md.convert(html.escape(raw, quote=False))
    content = re.sub(r'\b(href|src)="(?!https?://|/|#|mailto:)[^"]*"',
                     r'\1="#"', content, flags=re.I)

    def normalize(s):
        return " ".join(html.unescape(s).split()).casefold()

    first = re.match(r'<h1\b[^>]*>(.*?)</h1>', content, re.S)
    if first and normalize(re.sub(r"<[^>]*>", "", first[1])) == normalize(post["title"]):
        content = content[first.end():].lstrip()
    # Other headings authored as H1 remain visible as subheadings.
    content = re.sub(r'<(/?)h1\b', r'<\1h2', content)
    content = content.replace("<li>", '<li dir="auto">')
    entries = []
    for ident, label in re.findall(r'<h[23]\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</h[23]>', content, re.S):
        text = html.unescape(re.sub(r'<[^>]+>', '', label))
        entries.append(f'<li><a class="toc-link" href="#{esc(ident)}">'
                       f'{esc(text)}{icon("next")}</a></li>')
    toc = ""
    if entries:
        label = "فهرست مطالب" if lang == "fa" else "Contents"
        toc = (f'<details id="toc" open><summary>{icon("list")}{label}{icon("down")}</summary>'
               f'<ol>{"".join(entries)}</ol></details>')
    return toc, content


def build_page(post, lang, siblings):
    def tr(fa, en):
        return fa if lang == "fa" else en

    other = tr("en", "fa")
    direction = tr("rtl", "ltr")
    author = tr("زهره شیرولیان", "Zohreh Shirvalian")
    avatar = '<img class="avatar" src="/profile.jpg" alt="" width="62" height="62">'
    canonical = BASE + url(post, lang)
    desc = post.get("meta_description") or post.get("summary", "")
    title = post["title"]
    schema = {
        "@context": "https://schema.org", "@type": "Article",
        "headline": title, "description": desc,
        "author": {"@type": "Person", "name": "Zohreh Shirvalian", "url": BASE},
        "mainEntityOfPage": canonical, "inLanguage": lang, "datePublished": post.get("date", ""),
    }
    image = cover(post)
    og_image = picture = ""
    if image:
        schema["image"] = BASE + image
        og_image = f'<meta property="og:image" content="{BASE + image}">'
        picture = f'<img class="cover" src="{esc(image)}" alt="{esc(post.get("image_alt"))}" fetchpriority="high">'
    schema_text = json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c")
    toc, content = render_body(post, lang)
    related = "".join(
        f'<li><a class="toc-link" href="{url(r, lang)}">{esc(r["title"])}{icon("next")}</a></li>'
        for r in siblings if r["slug"] != post["slug"] and r.get("category") == post.get("category")
    )
    if related:
        related = f'<aside><h2>{tr("مطالب مرتبط","Related articles")}</h2><ul class="related">{related}</ul></aside>'
    return f'''<!doctype html>
<html lang="{lang}" dir="{direction}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(post.get("seo_title") or title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="fa" href="{BASE + url(post,'fa')}">
<link rel="alternate" hreflang="en" href="{BASE + url(post,'en')}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:type" content="article">{og_image}
<script type="application/ld+json">{schema_text}</script>
<style>{SHARED_CSS}{ARTICLE_CSS}</style>
</head>
<body>
<header>
  <nav aria-label="{tr('راهنمای مقاله','Article navigation')}">
    <a class="jbtn back" dir="{direction}" href="/?lang={lang}#journal">{icon("back")}{tr("بازگشت به نوشته‌ها","Back to writing")}</a>
    <a class="brand" dir="{direction}" href="/?lang={lang}">{author}</a>
    <a class="jbtn solid locale" lang="{other}" hreflang="{other}" href="{url(post,other)}">{icon("globe")}{tr("English","فارسی")}</a>
  </nav>
  <div id="progress" aria-hidden="true"></div>
</header>
<main>
  {meta(post, lang)}
  <h1 tabindex="-1">{esc(title)}</h1>
  <div class="byline">{avatar}{author}</div>
  {picture}
  {toc}
  <article>{content}</article>
  <div class="actions">
    <button class="jbtn solid" id="share" type="button">{icon("copy")}{tr("کپی لینک","Copy link")}</button>
    <button class="jbtn" id="up" type="button">{icon("up")}{tr("بازگشت به بالا","Back to top")}</button>
    <span id="status" role="status"></span>
  </div>
  <aside class="author">
    {avatar}
    <div><strong>{author}</strong><p>{tr("پژوهشگر علوم سیاسی و کارشناس محتوا و سئو","Political science researcher and content & SEO specialist")}</p></div>
    <a class="jbtn" href="/?lang={lang}">{tr("پروفایل نویسنده","Author profile")}{icon("next")}</a>
  </aside>
  {related}
</main>
<script>{DATE_JS}{ARTICLE_JS}</script>
</body></html>'''


def home(source, cards):
    """Refresh generated sections only. Repeated builds yield the same HTML."""
    start, end = "<!-- GENERATED POSTS -->", "<!-- END GENERATED POSTS -->"
    if source.count(start) != 1 or source.count(end) != 1 or source.index(start) >= source.index(end):
        raise ValueError("Check generated post markers in index.html")
    prefix, tail = source.split(start)
    suffix = tail.split(end)[1]
    # The portfolio's original stylesheet sits before its header.
    prefix = re.sub(r'\n?<style id="journal-style">.*?</style>', "", prefix, flags=re.S)
    style = f'\n<style id="journal-style">{SHARED_CSS}{HOME_CSS}</style>'
    if "</style>" not in prefix:
        raise ValueError("Expected the portfolio stylesheet in index.html")
    prefix = prefix.replace("</style>", "</style>" + style, 1)
    reset = ('<button type="button" class="jbtn" id="clearFilters" hidden '
             'data-fa="نمایش همهٔ نوشته‌ها" data-en="Show all articles">نمایش همهٔ نوشته‌ها</button>')
    return prefix + start + cards + reset + f"<script>{DATE_JS}{HOME_JS}</script>" + end + suffix


def build():
    posts = json.loads((ROOT / "data/posts.json").read_text(encoding="utf-8"))["posts"]
    posts = sorted((p for p in posts if p.get("published") is True),
                   key=lambda p: p.get("date", ""), reverse=True)
    translations = json.loads((ROOT / "data/translations.json").read_text(encoding="utf-8")) if posts else {}
    seen = set()
    pages = []
    for post in posts:
        slug = post["slug"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in seen:
            raise ValueError(f"Invalid or duplicate slug: {slug}")
        seen.add(slug)
        fields = translations[slug]["fields"]
        translated = {**post, **{k: fields[k] for k in ("title", "body", "summary", "seo_title",
                                                       "meta_description", "image_alt") if k in fields}}
        pages.append({"fa": post, "en": translated})

    index = ROOT / "index.html"
    cards = "\n".join(card(pair[lang], lang) for pair in pages for lang in LANGS)
    updated = home(index.read_text(encoding="utf-8"), cards)
    links = [BASE + "/"]
    localized = {l: [pair[l] for pair in pages] for l in LANGS}
    for pair in pages:
        for lang in LANGS:
            post = pair[lang]
            path = url(post, lang)
            page = build_page(post, lang, localized[lang])
            dest = ROOT / path.strip("/") / "index.html"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(page, encoding="utf-8")
            links.append(BASE + path)
    index.write_text(updated, encoding="utf-8")
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               + "".join(f"<url><loc>{xml(link)}</loc></url>" for link in links) + "</urlset>")
    (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print(f"Built {len(posts)} published articles in Persian and English.")


if __name__ == "__main__":
    build()
