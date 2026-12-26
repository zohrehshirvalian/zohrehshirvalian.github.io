import json, re, html, math
from pathlib import Path
from datetime import date
from urllib.parse import quote
from xml.sax.saxutils import escape as xml
ROOT=Path(__file__).resolve().parents[1]
BASE='https://zohrehshirvalian.ir'
E=lambda x:html.escape(str(x or ''),quote=True)
labels={'p':'مطالب سیاسی','s':'مطالب جامعه‌شناسی','e':'مطالب اقتصادی','d':'مطالب دیجیتال'}
posts=[p for p in json.loads((ROOT/'data/posts.json').read_text()).get('posts',[]) if p.get('published') is True]
seen=set()
for p in posts:
 s=p.get('slug','')
 if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',s) or s in seen: raise ValueError('Invalid or duplicate slug: '+s)
 seen.add(s)
posts.sort(key=lambda p:p.get('date',''),reverse=True)
def url(p):return '/articles/'+p['slug']+'/'
def image(p):
 s=p.get('image') or ''
 return '/'+quote(s.lstrip('/'),safe='/') if s.startswith(('/uploads/','uploads/')) and '..' not in s.split('/') else ''
def body(p):
 return ''.join('<p>'+E(x).replace('\n','<br>')+'</p>' for x in re.split(r'\n\s*\n',p.get('body','')) if x.strip())

def mins(p):return max(1,math.ceil(len(re.sub('<[^>]+>',' ',body(p)).split())/200))
def card(p):
 im=image(p); return f'<article class="post" data-type="{E(p.get("category","d"))}">'+(f'<img class="cover" src="{E(im)}" alt="{E(p.get("image_alt"))}" loading="lazy">' if im else '')+f'<div><small>{E(labels.get(p.get("category"),""))} · <time datetime="{E(p.get("date"))}">{E(p.get("date"))}</time> · {mins(p)} دقیقه مطالعه</small><h3><a href="{url(p)}">{E(p.get("title"))}</a></h3><p>{E(p.get("summary"))}</p><a class="pill" href="{url(p)}" data-fa="مطالعه نوشته" data-en="Read article">مطالعه نوشته</a></div></article>'
css='''@import url('https://cdn.jsdelivr.net/npm/vazirmatn@33.0.3/Vazirmatn-font-face.css');*{box-sizing:border-box}body{margin:0;background:#faf7f2;color:#29213d;font:16px/2 Vazirmatn,Tahoma,sans-serif}main,nav{max-width:780px;margin:auto;padding:24px}nav{display:flex;justify-content:space-between;border-bottom:1px solid #ded4e8}a{color:#694594}h1{font-size:clamp(28px,5vw,44px);line-height:1.5}small{color:#7951a8}img{max-width:100%;height:auto;border-radius:16px}article{overflow-wrap:anywhere}button{font:inherit;border:1px solid #cdbbdf;background:white;border-radius:24px;padding:8px 18px;cursor:pointer}aside{border-top:1px solid #ded4e8;margin-top:40px;padding-top:20px}pre{overflow:auto}table{display:block;overflow:auto}'''
for p in posts:
 title=E(p['title']); desc=E(p.get('meta_description') or p.get('summary')); canonical=BASE+url(p); im=image(p); dt=p.get('date',''); schema={'@context':'https://schema.org','@type':'Article','headline':p['title'],'description':p.get('meta_description') or p.get('summary',''),'author':{'@type':'Person','name':'Zohreh Shirvalian','url':BASE},'mainEntityOfPage':canonical,'inLanguage':'fa'}
 if dt:schema['datePublished']=dt
 if im:schema['image']=BASE+im
 related=''.join(f'<p><a href="{url(q)}">{E(q["title"])}</a></p>' for q in posts if q is not p and q.get('category')==p.get('category'))
 schema_text=json.dumps(schema,ensure_ascii=False).replace('<','\\u003c')
 page=f'''<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(p.get('seo_title') or p['title'])}</title><meta name="description" content="{desc}"><link rel="canonical" href="{canonical}"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{canonical}"><meta property="og:type" content="article">'''+(f'<meta property="og:image" content="{BASE+im}">' if im else '')+f'''<script type="application/ld+json">{schema_text}</script><style>{css}</style></head><body><nav><a href="/">زهره شیرولیان</a><a href="/#journal">بازگشت به نوشته‌ها</a></nav><main><small>{E(labels.get(p.get('category'),''))} · <time datetime="{E(dt)}">{E(dt)}</time> · {mins(p)} دقیقه مطالعه</small><h1>{title}</h1><p>نویسنده: زهره شیرولیان</p>'''+(f'<img src="{E(im)}" alt="{E(p.get("image_alt"))}">' if im else '')+f'''<article>{body(p)}</article><button id="share">اشتراک‌گذاری / کپی لینک</button><span id="status" role="status"></span>'''+(f'<aside><h2>مطالب مرتبط</h2>{related}</aside>' if related else '')+'''</main><script>document.querySelectorAll('time').forEach(t=>{if(t.dateTime){const d=new Date(t.dateTime+'T12:00:00Z');if(!isNaN(d))t.textContent=new Intl.DateTimeFormat('fa-IR',{dateStyle:'long',timeZone:'UTC'}).format(d)}});document.querySelector('#share').onclick=async()=>{try{if(navigator.share){await navigator.share({title:document.title,url:location.href})}else{await navigator.clipboard.writeText(location.href);document.querySelector('#status').textContent=' لینک کپی شد'}}catch(e){if(e.name!=='AbortError')prompt('لینک مقاله',location.href)}};</script></body></html>'''
 dest=ROOT/url(p).strip('/')/'index.html';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(page)
index=ROOT/'index.html';s=index.read_text(); marker='<!-- GENERATED POSTS -->'; end='<!-- END GENERATED POSTS -->';s=re.sub(re.escape(marker)+'.*?'+re.escape(end),lambda _:marker+''.join(map(card,posts))+end,s,flags=re.S);index.write_text(s)
(ROOT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+xml(u)+'</loc></url>' for u in [BASE+'/']+[BASE+url(p) for p in posts])+'</urlset>')
(ROOT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+BASE+'/sitemap.xml\n')
