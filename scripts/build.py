#!/usr/bin/env python3
"""Static generator for Iliria PIS. Python standard library only."""
import argparse,collections,datetime,html,json,re,shutil,urllib.parse,os
from pathlib import Path
R=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--out',default='_site');parser.add_argument('--base-url',default=os.environ.get('PIS_BASE_URL',''));parser.add_argument('--court',action='store_true');args=parser.parse_args();O=Path(args.out).resolve()
if O==R or O in R.parents:raise SystemExit('Choose separate output directory')
O.mkdir(parents=True,exist_ok=True)
E=lambda x:html.escape(str(x),quote=True)
CATS={'Кодекс':('codes','Кодекси'),'Органичен закон':('organic','Органични закони'),'Закон':('laws','Закони'),'Наредба':('regulations','Наредби'),'Правилник':('rules','Правилници'),'Постановление':('orders','Постановления'),'Тарифа':('tariffs','Тарифи'),'Инструкция':('instructions','Инструкции'),'Друг нормативен акт':('other','Други нормативни актове')}
ART=re.compile(r'^Чл\.\s*(\d+)([а-я]?)\s*\.',re.I)
ID=re.compile(r'[a-z0-9][a-z0-9_-]*\Z')
BASE=args.base_url.rstrip('/')+'/' if args.base_url else ''
SET=json.loads((R/'site-config.json').read_text());COURT=args.court or SET.get('court_public',False)
DEFAULT_SETTINGS={'court_public': False, 'header_state': 'РЕПУБЛИКА ИЛИРИЯ', 'header_title': 'ПРАВНО-ИНФОРМАЦИОННА СИСТЕМА', 'header_subtitle': 'Електронен портал за законодателство и официални документи', 'footer_text': 'Правно-информационна система • Република Илирия', 'home_panel': 'Добре дошли', 'home_title': 'Правно-информационна система', 'home_text': 'Достъп до Конституцията, кодексите, законите и подзаконовите нормативни актове на Република Илирия, както и до отделните регистри на официални документи.', 'home_notice': '', 'about_purpose': 'Правно-информационната система предоставя систематизиран достъп до нормативната база и регистрите на официални документи на Република Илирия.', 'about_history': '2003 г. — начало на електронния каталог на законодателството.\n\n2008 г. — преминаване към единна структура на нормативните актове.\n\n2014 г. — въвеждане на систематизиран електронен архив и данни за обнародването.\n\n2023 г. — разширяване на пълнотекстовото търсене и подготовка на самостоятелни регистри.\n\n2026 г. — обновяване на ПИС, въвеждане на нова редакционна система и отделни електронни регистри.', 'about_maintenance': 'В рамките на проекта системата се поддържа от Редакцията на правно-информационната система. Държавен вестник се издава от Народното събрание съгласно Закона за Държавен вестник. Консолидираните текстове се поддържат отделно от изданията на вестника.', 'recent_count': 6}
DEFAULT_SETTINGS.update({'about_project_title': 'Характер на проекта', 'about_project_text': 'Република Илирия е измислена държава.'})
SET={**DEFAULT_SETTINGS, **SET}
def setting(key):return E(SET.get(key, ''))
def paragraphs(value):return ''.join('<p>'+E(p).replace('\n','<br>')+'</p>' for p in re.split(r'\n[ \t]*\n',str(value)) if p.strip())
VIS_DEFAULTS={'auto_hide_empty':True,'constitution':True,**{v[0]:True for v in CATS.values()},'gazette':True,'treaties':True}
VIS_PATH=R/'settings'/'categories.json'
VIS={**VIS_DEFAULTS,**(json.loads(VIS_PATH.read_text(encoding='utf-8')) if VIS_PATH.exists() else {})}
PAGES=[]
HIDDEN_PAGES=set()
def warn(message):print('WARNING: '+message)
def visible_section(key):return bool(VIS.get(key,True))


def write(path,content,listed=True):
 if str(path) in PAGES:raise ValueError(f'Duplicate generated page: {path}')
 if not listed:
  HIDDEN_PAGES.add(str(path))
  content=content.replace('</head>','<meta name="robots" content="noindex"></head>',1)
 p=O/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content,encoding='utf-8');PAGES.append(str(path))

from portal import Portal
portal=Portal(R)
L=portal.pis
CATS={key:(slug,L.get(slug,name)) for key,(slug,name) in CATS.items()}
def ui_label(key):return E(L.get(key,''))
def nav(prefix='',active=''):
 items=[('index.html','Начало','home'),('catalog.html','Нормативни актове','catalog'),('search.html','Търсене','search'),('darzhaven-vestnik/index.html','Държавен вестник','gazette'),('dogovori/index.html','Международни договори','treaties')]
 items=[item for item in items if item[2] not in ('gazette','treaties') or visible_section(item[2])]
 if COURT:items.append(('sadebna-praktika/index.html','Съдебна практика','court'))
 if portal.visible:items.append(('portal/index.html',portal.title,'portal'))
 items.append(('about.html','За системата','about'))
 return '<nav class="tabs" aria-label="Главно меню">'+''.join(f'<a {"class=active" if k==active else ""} href="{prefix+u}">{E(L.get(k,t))}</a>' for u,t,k in items)+'</nav>'

def side(prefix=''):
 items=([('acts/constitution.html',L['constitution'])] if 'Конституция' in visible_types and 'constitution' in visible_codes else [])+[(f'catalog.html#{v[0]}',v[1]) for typ,v in CATS.items() if typ in visible_types]
 quick=[('catalog.html#recent',L['recent']),('catalog.html#changes',L['changes']),('catalog.html#archive',L['archive']),('help.html',L['searchhelp'])]
 def links(heading,ls):return '<section class="panel"><h2>'+heading+'</h2><ul>'+''.join(f'<li><a href="{prefix+u}">{E(t)}</a></li>' for u,t in ls)+'</ul></section>'
 return '<aside class="side">'+links(ui_label('side'),items)+links(ui_label('quick'),quick)+'</aside>'

def head(title,prefix,desc=''):
 return f'<!doctype html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="{E(desc or title+" — правно-информационен проект за измислената Република Илирия.")}"><title>{E(title)} | ПИС Илирия</title><link rel="icon" href="{prefix}assets/favicon.png"><link rel="stylesheet" href="{prefix}assets/style.css"></head>'

def shell(title,content,prefix='',active='',sidebar=True,crumb=None,extra=''):
 return head(title,prefix)+f'''<body><div class="wrap"><header class="mast"><div class="utility"><a href="{prefix}index.html">{ui_label("home")}</a> | <a href="{prefix}sitemap.html">{ui_label("map")}</a> | <a href="{prefix}help.html">{ui_label("help")}</a> | <a href="{prefix}about.html">{ui_label("about")}</a> | <a href="{prefix}admin/">{ui_label("admin")}</a></div><div class="brand"><a href="{prefix}index.html"><img class="crest" src="{prefix}assets/gerb.webp" alt="Герб на Република Илирия"></a><div class="name"><div class="state">{setting("header_state")}</div><h1>{setting("header_title")}</h1><p>{setting("header_subtitle")}</p></div></div></header>{nav(prefix,active)}<div class="crumb"><a href="{prefix}index.html">ПИС</a> &gt; {E(crumb or title)}</div><div class="layout{' single' if not sidebar else ''}">{side(prefix) if sidebar else ''}<main>{content}</main></div><footer class="foot"><span>{setting("footer_text")}</span><span><a href="{prefix}about.html">{ui_label("about")}</a> | <a href="{prefix}sitemap.html">{ui_label("map")}</a></span></footer></div>{extra}</body></html>'''

def panel(t,b):return f'<section class="panel"><h2>{E(t)}</h2><div class="panelbody">{b}</div></section>'
def read(folder):
 result=[]; entries=[]
 for p in sorted((R/'content'/folder).glob('*.json')):
  d=json.loads(p.read_text(encoding='utf-8'));code=d.get('code',p.stem)
  if not isinstance(code,str) or not ID.fullmatch(code):raise ValueError(f'Invalid identifier: content/{folder}/{p.name}')
  d['code']=code;entries.append((p,d))
 canonical={d['code'] for p,d in entries if p.stem==d['code']}
 for p,d in entries:
  code=d['code']
  if p.stem!=code:
   if code in canonical:
    warn(f'Duplicate identifier in content/{folder}/{p.name}; using {code}.json. No source file changed.')
    continue
   raise ValueError(f'Identifier does not match filename: content/{folder}/{p.name}; expected {code}.json')
  result.append(d)
 return result

def cleanfile(p):
 p=str(p or '').replace('\\','/').lstrip('/')
 if not p.startswith('uploads/') or '..' in Path(p).parts:return ''
 return p if (R/p).is_file() else ''

def displaydate(d):
 try:return datetime.date.fromisoformat(d[:10]).strftime('%d.%m.%Y')
 except (ValueError,TypeError):return d or '—'

records=read('acts');gaz=read('gazette');treaties=read('treaties');courts=read('court')
# Gazette issue numbers are unique per year, even when codes differ.
def issue_key(d):
 try:
  y,n=int(d['year']),int(d['number'])
  if y<1000 or y>9999 or n<1:raise ValueError()
  return y,n
 except (KeyError,ValueError,TypeError):raise ValueError(f'Invalid gazette year/number: {d["code"]}')
gaz_groups=collections.defaultdict(list)
for d in gaz:gaz_groups[issue_key(d)].append(d)
gaz=[]
for (year,number),group in sorted(gaz_groups.items()):
 standard=f'{year}-{number:03d}'
 if len(group)>1:
  canonical=[d for d in group if d['code']==standard]
  if not canonical:raise ValueError(f'Duplicate gazette {year}/{number}: '+', '.join(d['code'] for d in group))
  warn(f'Duplicate gazette {year}/{number}; using {standard}. Other source files retained.')
  group=canonical
 d=group[0];gaz.append(d)
 if d['code']!=standard and d['code']!=f'{year}-{number:04d}':
  warn(f'Gazette {d["code"]}: code does not match year / issue number.')
 try:
  date=datetime.date.fromisoformat(d.get('date',''))
  if str(date)!=d.get('date') or date.year!=year:raise ValueError()
  if d.get('kind','Редовен')!='Извънреден' and date.weekday()!=4:
   warn(f'Gazette {d["code"]}: regular issue date {date} is not Friday.')
 except (TypeError,ValueError):
  warn(f'Gazette {d["code"]}: invalid date or date does not match issue year.')
for collection in (gaz,treaties,courts):
 for entry in collection:
  f=cleanfile(entry.get('pdf'))
  if not f or Path(f).suffix.lower()!='.pdf':raise ValueError(f'PDF missing or invalid: {entry["code"]}')
type_settings={'Конституция':'constitution',**{k:v[0] for k,v in CATS.items()}}
present_types={d['type'] for d in records}
visible_types={typ for typ,key in type_settings.items() if visible_section(key) and (not VIS['auto_hide_empty'] or typ in present_types)}
visible_records=[d for d in records if d['type'] in visible_types]
visible_codes={d['code'] for d in visible_records}
# The admin manifest includes hidden and archived entries, plus every source identifier.
admin_index={}
for folder in ('acts','gazette','treaties','court'):
 source=[(p,json.loads(p.read_text(encoding='utf-8'))) for p in sorted((R/'content'/folder).glob('*.json'))]
 admin_index[folder]=[{'code':d.get('code',p.stem),'slug':p.stem,**({k:d.get(k) for k in ('year','number')} if folder=='gazette' else {})} for p,d in source]
bycode={d['code']:d for d in records}; article_sets={d['code']:{m[0]+m[1].lower() for m in re.findall(r'^Чл\.\s*(\d+)([а-я]?)\s*\.',d['body'],re.M|re.I)} for d in records}
# Conservative linking: only explicit cross-references with unambiguous short identifiers and valid article targets.
aliases={'АПК':'apk','НК':'nk','НПК':'npk','ГПК':'gpk','ЗАНН':'zann','ЗЗД':'zzd','КСО':'kso','ИК':'ik','ЗНА':'zna','ЗСВ':'zsv','ЗКС':'zks','ЗИН':'zin','Конституцията':'constitution','Наказателния кодекс':'nk','Наказателно-процесуалния кодекс':'npk','Гражданския процесуален кодекс':'gpk','Административнопроцесуалния кодекс':'apk','Трудовия кодекс':'tk','Търговския кодекс':'tkodeks','Семейния кодекс':'sk','Данъчния кодекс':'dk','Изборния кодекс':'ik'}
REF=re.compile(r'\bчл\.\s*(\d+)([а-я]?)(?:\s*,\s*ал\.\s*\d+(?:\s*,\s*т\.\s*\d+)?)?\s+от\s+(?:'+ '|'.join(re.escape(x) for x in sorted(aliases,key=len,reverse=True))+r')(?![\w-])',re.I)
alias_lower={a.lower():c for a,c in aliases.items()}
def linkline(t,prefix,history=False):
 if history:return E(t).replace('\n','<br>')
 out=[];pos=0
 for m in REF.finditer(t):
  alias=re.split(r'\s+от\s+',m.group(0),flags=re.I)[-1].lower();code=alias_lower.get(alias);key=m[1]+m[2].lower()
  if code not in article_sets or key not in article_sets[code]:continue
  out.append(E(t[pos:m.start()]));out.append(f'<a href="{prefix}acts/{code}.html#чл-{key}">{E(m[0])}</a>');pos=m.end()
 out.append(E(t[pos:]));return ''.join(out).replace('\n','<br>')

# Support Markdown tables and illustrations alongside the original PIS syntax.
# Older uploads placed KDvP illustrations in two repository-root folders.
EXTRA_IMAGES={}
MD_IMAGE=re.compile(r'!\[([^\]\n]*)\]\(([^()\n]+)\)')
IMAGE_EXTS={'.png','.jpg','.jpeg','.gif','.webp','.avif'}
def resolve_image(value):
 path=str(value or '').replace('\\','/').lstrip('/')
 if Path(path).suffix.lower() not in IMAGE_EXTS:return ''
 found=cleanfile(path)
 if found and (R/found).resolve().is_relative_to((R/'uploads').resolve()):return found
 if not re.fullmatch(r'uploads/kdvp/[A-Za-z0-9_.-]+',path):return ''
 name=Path(path).name
 candidates=[R/folder/name for folder in ('kdvp-1','kdvp-2')]
 found=[p for p in candidates if p.is_file() and p.resolve().is_relative_to(p.parent.resolve())]
 if not found:return ''
 if len(found)>1 and found[0].read_bytes()!=found[1].read_bytes():
  raise ValueError(f'Conflicting KDvP illustrations: {name}')
 EXTRA_IMAGES[path]=found[0]
 return path

def markdown_image(match,prefix,table=False):
 alt,value=match.groups()
 path=resolve_image(value.strip())
 if not path:
  warn(f'Illustration missing or invalid: {value}')
  return '<span class="missing-image">'+E(alt or 'Изображение')+' (липсва файл)</span>'
 url=E(prefix+urllib.parse.quote(path))
 image=f'<img src="{url}" alt="{E(alt or "Изображение от приложението към акта")}">'
 if table:return f'<a class="legal-table-image" href="{url}" target="_blank" rel="noopener">{image}</a>'
 return f'<figure class="legal-image">{image}</figure>'

def markdown_rows(block):
 lines=block.splitlines()
 if len(lines)<2 or not all(line.strip().startswith('|') and line.strip().endswith('|') for line in lines):return None
 rows=[[c.strip().replace(r'\|','|') for c in re.split(r'(?<!\\)\|',line.strip()[1:-1])] for line in lines]
 if not rows[0] or len(rows[0])!=len(rows[1]) or not all(re.fullmatch(r':?-{3,}:?',c) for c in rows[1]):return None
 if any(len(r)!=len(rows[0]) for r in rows):return None
 return rows[:1]+rows[2:]

def markdown_cell(cell,prefix):
 def escaped(t):return re.sub(r'&lt;br\s*/?&gt;', '<br>', E(t), flags=re.I)
 parts=[];pos=0
 for match in MD_IMAGE.finditer(cell):
  parts.append(escaped(cell[pos:match.start()]));parts.append(markdown_image(match,prefix,True));pos=match.end()
 parts.append(escaped(cell[pos:]))
 return ''.join(parts)

def markdown_table(rows,prefix):
 def row(cells,tag):
  return '<tr>'+''.join(f'<{tag}'+(' class="legal-image-cell"' if MD_IMAGE.search(c) else '')+'>'+markdown_cell(c,prefix)+f'</{tag}>' for c in cells)+'</tr>'
 return '<div class="legal-table"><table><thead>'+row(rows[0],'th')+'</thead><tbody>'+''.join(row(r,'td') for r in rows[1:])+'</tbody></table></div>'

def body_html(body,prefix,history=False):
 out=[];toc=[];plain=[];counts=collections.Counter();heads=0
 for b in re.split(r'\n[ \t]*\n',body.replace('\r\n','\n').strip()):
  if not b.strip():continue
  if b.startswith(':::table\n'):
   ls=b.splitlines();rows=[json.loads(x) for x in ls[1:-1]];assert ls[-1]==':::endtable' and rows
   out.append('<div class="legal-table"><table><tbody>'+''.join('<tr>'+''.join(f'<{"th" if j==0 else "td"}>{E(c).replace(chr(10),"<br>")}</{"th" if j==0 else "td"}>' for c in r)+'</tr>' for j,r in enumerate(rows))+'</tbody></table></div>');plain.extend(str(c) for r in rows for c in r);continue
  if b.startswith(':::image '):
   path=cleanfile(b[9:].strip());
   if path:out.append(f'<figure class="legal-image"><img src="{prefix+urllib.parse.quote(path)}" alt="Изображение от приложението към акта" loading="lazy"></figure>')
   continue
  rows=markdown_rows(b) if b.lstrip().startswith('|') else None
  if rows is not None:
   out.append(markdown_table(rows,prefix));plain.extend(c for r in rows for c in r);continue
  image=MD_IMAGE.fullmatch(b.strip())
  if image:
   out.append(markdown_image(image,prefix));plain.append(image[1]);continue
  m=re.match(r'^(#{1,4}) (.+)$',b,re.S)
  if m:
   heads+=1;level=len(m[1]);t=m[2];key=f'section-{heads}'
   tag=max(2,level);part_class=' class="legal-part"' if level==1 else ''
   out.append(f'<h{tag} id="{key}"{part_class}>{E(t).replace(chr(10),"<br>")}</h{tag}>');toc.append(f'<a class="toc-level-{level}" href="#{key}">{E(t)}</a>');plain.append(t);continue
  if b.startswith(':: '):out.append(f'<p class="heading-cont">{E(b[3:]).replace(chr(10),"<br>")}</p>');plain.append(b[3:]);continue
  if b.startswith('::: '):out.append(f'<p class="article-caption">{E(b[4:])}</p>');plain.append(b[4:]);continue
  plain.append(b);m=ART.match(b)
  if m:
   key=m[1]+m[2].lower();counts[key]+=1;anchor='чл-'+key+(f'-{counts[key]}' if counts[key]>1 else '');out.append(f'<p id="{anchor}"><b class="article-num">{E(m[0])}</b>{linkline(b[m.end():],prefix,history)}</p>')
  else:out.append(f'<p>{linkline(b,prefix,history)}</p>')
 return ''.join(out),''.join(toc),'\n'.join(plain),counts

def meta(d,prefix):
 y=str(d.get('year',''));n=str(d.get('number',''));s=f'Обн. ДВ, бр. {n} от {y} г.' if y and n else 'Няма въведени данни за обнародване.'
 if d.get('date'):s+=' — '+displaydate(d['date'])+' г.'
 matching=next((x for x in gaz if str(x.get('number'))==n and str(x.get('year'))==y and cleanfile(x.get('pdf'))),None)
 text=E(s)
 if matching:text=f'<a href="{prefix}darzhaven-vestnik/index.html#{matching["code"]}">{text}</a>'
 if d.get('effective'):text+=' | В сила от '+E(displaydate(d['effective']))
 if d.get('updated'):text+=' | Последно изменение: '+E(displaydate(d['updated']))
 if d.get('organic'):text+=' | Органичен характер'
 if d.get('archived'):text+=' | Архив'
 return text

print_control='<button class="print no-print" type="button" onclick="window.print()">Версия за печат</button>'
doc_script='<script src="../assets/jump.js"></script>'
search_records=[]
for d in records:
 code=d['code'];prefix='../';title=d['title'];body,toc,plain,counts=body_html(d['body'],prefix)
 history=d.get('history') or [];versions=[]
 for j,h in enumerate(history):
  label=h.get('label') or h.get('date') or f'Редакция {j+1}';url=f'{code}-v{j+1}.html';versions.append(f'<li><a href="{url}">{E(label)}</a></li>')
  b,_,_,_=body_html(h.get('body',''),prefix,True);write(f'acts/{url}',shell(title+' — '+label,f'<article class="legal"><h1>{E(title)}</h1><p class="docmeta">Историческа редакция: {E(label)}</p><p class="no-print"><a href="{code}.html">Към актуалния текст</a> {print_control}</p>{b}</article>',prefix,'catalog',False,extra=doc_script),listed=code in visible_codes)
 hist=('<details class="versionbox"><summary>Исторически редакции</summary><ul>'+''.join(versions)+'</ul></details>') if versions else '<p class="docmeta">Исторически редакции: няма добавени.</p>'
 # Constitution opens directly at its text, not a catalog row or contents navigation.
 controls=f'<div class="constitution-print no-print">{print_control}</div>' if code=='constitution' else f'<div class="docnav"><a href="../catalog.html">Към каталога</a> {print_control}<form id="articlejump"><label for="article-number">Към член:</label><input id="article-number" placeholder="1" required><button>Отвори</button><span id="jump-msg" aria-live="polite"></span></form><details><summary>Съдържание на акта</summary><div class="toc">{toc}</div></details></div>'
 content=f'{controls}<article class="legal"><h1 class="legal-title">{E(title)}</h1><p class="docmeta">{meta(d,prefix)}</p>{body}<div class="no-print">{hist}<p><a href="#">В началото на текста</a></p></div></article>'
 write(f'acts/{code}.html',shell(title,content,prefix,'catalog',False,extra=doc_script),listed=code in visible_codes)
 if code in visible_codes:search_records.append(dict(code=code,title=title,type=d['type'],number=str(d.get('number','')),year=str(d.get('year','')),date=d.get('date',''),text=plain,archived=bool(d.get('archived')),updated=d.get('updated','')))

def table(ds):
 if not ds:return '<p class="empty">Няма въведени актове.</p>'
 return '<table class="data"><thead><tr><th>Наименование</th><th>Вид акт</th><th>ДВ, брой</th><th>Година</th></tr></thead><tbody>'+''.join(f'<tr><td><a href="acts/{d["code"]}.html">{E(d["title"])}</a></td><td>{E(d["type"])}</td><td>{E(d.get("number") or "—")}</td><td>{E(d.get("year") or "—")}</td></tr>' for d in ds)+'</tbody></table>'

active=[d for d in visible_records if not d.get('archived')];order=sorted(active,key=lambda d:(d.get('date',''),d['title']),reverse=True)
searchform='''<form class="search" id="searchform"><div class="field"><label for="keyword">Думи:</label><input id="keyword" name="q" type="search" placeholder="Заглавие или текст"></div><div class="field"><label for="kind">Вид акт:</label><select id="kind" name="type"><option value="">Всички актове</option>'''+''.join(f'<option>{E(x)}</option>' for x in ['Конституция',*CATS] if x in visible_types)+'''</select></div><div class="field"><label for="number">Брой ДВ:</label><input id="number" name="number" inputmode="numeric"></div><div class="field"><label for="year">Година:</label><input id="year" name="year" inputmode="numeric"></div><div class="field"><label for="scope">Обхват:</label><select id="scope" name="scope"><option value="all">Заглавие и текст</option><option value="title">Само заглавие</option></select></div><div class="actions"><button type="submit">Търси</button> <button type="reset">Изчисти</button></div></form>'''
constitution_home='<a href="acts/constitution.html">Конституция на Република Илирия</a> · ' if 'Конституция' in visible_types and 'constitution' in visible_codes else ''
register_links=''
if visible_section('gazette'):register_links+='<a href="darzhaven-vestnik/index.html"><strong>'+ui_label('gazette')+'</strong><small>'+ui_label('gazette_hint')+'</small></a>'
if visible_section('treaties'):register_links+='<a href="dogovori/index.html"><strong>'+ui_label('treaties')+'</strong><small>'+ui_label('treaties_hint')+'</small></a>'
if COURT:register_links+='<a href="sadebna-praktika/index.html"><strong>'+ui_label('court')+'</strong><small>'+ui_label('court_hint')+'</small></a>'
write('index.html',shell(L['home'],panel(SET['home_panel'],f'<div class="intro"><div><h2>{setting("home_title")}</h2>{paragraphs(SET["home_text"])}<p>{constitution_home}<a href="catalog.html">{ui_label("allacts")}</a></p></div></div>')+(panel(L['notice'],paragraphs(SET['home_notice'])) if SET.get('home_notice') else '')+panel(L['search_heading'],searchform.replace('id="searchform"','action="search.html" method="get"'))+(panel(L['registers'],'<div class="register-links">'+register_links+'</div>') if register_links else '')+panel(L['recent'],table(order[:max(1,min(30,int(SET.get("recent_count") or 6)))])+'<p><a href="catalog.html#recent">'+ui_label('full')+'</a></p>'),active='home'))
cat=('<section class="panel" id="constitution"><h2>'+ui_label('constitution')+'</h2><div class="panelbody">'+('<a href="acts/constitution.html">КОНСТИТУЦИЯ НА РЕПУБЛИКА ИЛИРИЯ</a>' if 'constitution' in visible_codes else '<p class="empty">Няма въведени актове.</p>')+'</div></section>') if 'Конституция' in visible_types else ''
for typ,(slug,label) in CATS.items():
 if typ not in visible_types:continue
 cat+=f'<section class="panel" id="{slug}"><h2>{E(label)}</h2><div class="panelbody">{table(sorted([d for d in active if d["type"]==typ],key=lambda d:d["title"]))}</div></section>'
cat+='<section class="panel" id="recent"><h2>'+ui_label('recent')+'</h2><div class="panelbody">'+table(order)+'</div></section><section class="panel" id="changes"><h2>'+ui_label('changes')+'</h2><div class="panelbody">'+table(sorted([d for d in active if d.get('updated')],key=lambda d:d['updated'],reverse=True))+'</div></section><section class="panel" id="archive"><h2>'+ui_label('archive')+'</h2><div class="panelbody">'+table([d for d in visible_records if d.get('archived')])+'</div></section>'
write('catalog.html',shell(L['catalog'],cat,active='catalog'))
write('search.html',shell(L['search'],panel(L['search_heading'],searchform+'<p class="subtle">'+ui_label('search_hint')+'</p>')+panel(L['results'],'<div id="results" aria-live="polite">Въведете критерии за търсене.</div><noscript>За пълнотекстово търсене е необходим JavaScript. <a href="catalog.html">Към статичния каталог.</a></noscript>'),active='search',extra='<script src="assets/search.js"></script>'))
# Full text index is split per act and fetched on demand; title search needs only metadata.
if (O/'search-data').is_dir():
 for old in (O/'search-data').glob('*.json'):old.unlink()
for d in search_records:
 p=O/'search-data'/f'{d["code"]}.json';p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(d['text'],ensure_ascii=False),encoding='utf-8')
(O/'assets').mkdir(exist_ok=True);(O/'assets'/'search-index.js').write_text('window.PIS_INDEX='+json.dumps([{k:v for k,v in d.items() if k!='text'} for d in search_records],ensure_ascii=False,separators=(',',':'))+';',encoding='utf-8')
# Single standalone registry layout, with different visual identities and independent search only.
def register(kind,title,sub,rows,labels,filters,bodyclass):
 prefix='../'; fields=''.join(f'<label>{E(label)} <input data-filter="{E(key)}" type="search"></label>' for key,label in filters)
 header='<thead><tr>'+''.join(f'<th>{E(x)}</th>' for x in labels)+'</tr></thead>'
 body=''.join('<tr id="'+E(code)+'" '+ ' '.join(f'data-{k}="{E(v)}"' for k,v in vals.items())+'>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>' for code,vals,cells in rows)
 empty='<p class="empty" id="registry-empty"'+(' hidden' if rows else '')+'>Няма публикувани записи.</p>'
 content=f'''<body class="registry {bodyclass}"><div class="registry-wrap"><header class="registry-head"><img src="../assets/gerb.webp" alt="Герб"><div><h1>{E(title)}</h1><p>{E(sub)}</p></div></header><nav class="registry-nav"><a href="../index.html">Към ПИС</a> | <a href="./index.html">Архив / регистър</a></nav><main><form class="registry-search" id="registry-search">{fields}<button type="submit">Търси</button> <button type="reset">Изчисти</button></form>{empty}<table class="data" id="registry-table"{' hidden' if not rows else ''}>{header}<tbody>{body}</tbody></table><p id="reg-count" aria-live="polite"></p></main><footer><a href="../about.html">{ui_label("about")}</a> • <a href="../admin/">{ui_label("admin")}</a></footer></div><script src="../assets/register.js"></script></body></html>'''
 write(kind+'/index.html',head(title,prefix)+content,listed=visible_section(bodyclass))

def pdf_link(d):
 f=cleanfile(d.get('pdf'));return f'<a href="../{urllib.parse.quote(f)}" target="_blank" rel="noopener">Отвори PDF</a>' if f else '—'
rows=[]
for d in sorted(gaz,key=lambda d:(str(d.get('year','')),int(d.get('number') or 0)),reverse=True):
 y,n=str(d.get('year','')),str(d.get('number',''));date=displaydate(d.get('date',''));k=d.get('kind','Редовен');items=d.get('contents','') or '';rows.append((d['code'],dict(year=y,number=n,date=date,kind=k,contents=items),[E(y),E(n),E(date),E(k),E(items).replace('\n','<br>'),pdf_link(d)]))
register('darzhaven-vestnik','ДЪРЖАВЕН ВЕСТНИК','НА РЕПУБЛИКА ИЛИРИЯ • Издание на Народното събрание',rows,['Година','Брой','Дата','Вид','Съдържание','Издание'],[('year','Година'),('number','Брой'),('date','Дата'),('kind','Вид'),('contents','Наименование или вид на акт')],'gazette')
rows=[]
for d in sorted(treaties,key=lambda d:d.get('title','')):
 title=d.get('title','');party=d.get('parties','');subject=d.get('subject','');date=d.get('date','');status=d.get('status','');rows.append((d['code'],dict(title=title,parties=party,subject=subject,year=date[:4],status=status),[E(title),E(party),E(subject),E(displaydate(date)),E(d.get('ratification','')),E(displaydate(d.get('effective',''))),E(status),pdf_link(d)]))
register('dogovori','МЕЖДУНАРОДНИ ДОГОВОРИ','Регистър на международните договори на Република Илирия',rows,['Наименование','Страни','Предмет','Подписан','Ратификация','В сила от','Статус','Документ'],[('title','Наименование'),('parties','Страна / организация'),('subject','Предмет'),('year','Година'),('status','Статус')],'treaties')
if COURT:
 rows=[]
 for d in sorted(courts,key=lambda d:d.get('date',''),reverse=True):
  title=d.get('title','');court=d.get('court','');case=d.get('case','');date=d.get('date','');kind=d.get('kind','');rows.append((d['code'],dict(title=title,court=court,case=case,year=date[:4],kind=kind),[E(title),E(court),E(case),E(displaydate(date)),E(kind),pdf_link(d)]))
 register('sadebna-praktika','СЪДЕБНА ПРАКТИКА','Регистър на съдебните актове на Република Илирия',rows,['Акт','Съд','Дело','Дата','Вид','Документ'],[('title','Наименование'),('court','Съд'),('case','Номер на дело'),('year','Година'),('kind','Вид')],'court')
about=''
for key in ('purpose','history','maintenance'):
 value=SET.get('about_'+key,'')
 if SET.get("show_"+key,True) and str(value or '').strip():about+='<h3>'+ui_label(key)+'</h3>'+paragraphs(value)
if SET.get('show_project',True) and str(SET.get('about_project_text') or '').strip():
 about+=('<h3>'+setting('about_project_title')+'</h3>' if str(SET.get('about_project_title') or '').strip() else '')+paragraphs(SET['about_project_text'])
for block in L.get('extra') or []:
 if block.get('body'):about+='<h3>'+E(block.get('title',''))+'</h3>'+paragraphs(block['body'])
write('about.html',shell(L['about'],panel(L['about_heading'],about),active='about'))
write('help.html',shell(L['help'],panel(L['help_heading'],paragraphs(L.get('help_text','')))))
links=[('index.html',L['home']),('catalog.html',L['catalog']),('search.html',L['search']),('about.html',L['about']),('help.html',L['help'])]
if visible_section('gazette'):links.append(('darzhaven-vestnik/index.html',L['gazette']))
if visible_section('treaties'):links.append(('dogovori/index.html',L['treaties']))
if COURT:links.append(('sadebna-praktika/index.html',L['court']))
if (O/'portal').is_dir():
 for old in (O/'portal').glob('*.html'):old.unlink()
portal.generate(write)
if portal.visible:links.append(('portal/index.html',portal.title))
write('sitemap.html',shell(L['map'],panel('Раздели','<ul>'+''.join(f'<li><a href="{u}">{E(t)}</a></li>' for u,t in links)+'</ul>')+panel(L['catalog'],'<ul class="directory">'+''.join(f'<li><a href="acts/{d["code"]}.html">{E(d["title"])}</a></li>' for d in sorted(visible_records,key=lambda d:d['title']))+'</ul>')))

# Absolute sitemap only when deployment URL known; no fabricated hostname.
if BASE:
 write('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+E(BASE+urllib.parse.quote(p))+'</loc></url>' for p in PAGES if p.endswith('.html') and p not in HIDDEN_PAGES)+'</urlset>')
write('robots.txt','User-agent: *\nAllow: /\nDisallow: /admin/\n'+('Sitemap: '+BASE+'sitemap.xml\n' if BASE else ''))
write('llms.txt','# ПИС — Република Илирия\n\nТворчески правно-информационен проект за измислена държава. Текстовете не са реално действащо право.\n\n- [За системата]('+BASE+'about.html)\n- [Каталог]('+BASE+'catalog.html)\n\n## Нормативни актове\n'+'\n'.join(f'- [{d["title"]}]({BASE}acts/{d["code"]}.html)' for d in sorted(visible_records,key=lambda d:d['title']))+'\n')
for directory in ['assets','admin','uploads']:
 shutil.copytree(R/directory,O/directory,dirs_exist_ok=True)
for destination,source in EXTRA_IMAGES.items():
 target=O/destination;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
(O/'admin'/'pis-index.json').write_text(json.dumps(admin_index,ensure_ascii=False),encoding='utf-8')
(O/'.nojekyll').touch();print(f'Generated {len(records)} acts, {len(gaz)} gazette issues, {len(treaties)} treaties; court public={COURT}; {len(PAGES)} output pages.')
