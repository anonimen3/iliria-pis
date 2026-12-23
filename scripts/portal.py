"""Public pages of the Iliria state portal. Independent of the legislative index."""
import datetime
import html
import json
import re
from urllib.parse import quote

def esc(value):
    return html.escape(str(value or ''), quote=True)

def prose(text):
    blocks=[]
    for part in re.split(r'\n\s*\n|(?=^## )|(?<=\n)(?=## )', (text or '').strip(), flags=re.M):
        if part.startswith('## '):
            line,_,part=part.partition('\n')
            blocks.append('<h3>'+esc(line[3:])+'</h3>')
        if part.strip():
            blocks.append('<p>'+esc(part.strip()).replace('\n','<br>')+'</p>')
    return ''.join(blocks)

def rows(value):
    for line in (value or '').splitlines():
        if line.strip():
            yield [x.strip() for x in line.split('\t' if '\t' in line else '|')]

def link(url,text):
    return f'<a href="{esc(url)}">{esc(text)}</a>'

def heading(text):
    return '<h2>'+esc(text)+'</h2>'

def opt(value,text):
    return f'<option value="{esc(value)}">{esc(text)}</option>'

def table(lines):
    if not lines:
        return ''
    out=[]
    for i,cells in enumerate(lines):
        tag='th' if i==0 else 'td'
        out.append('<tr>'+''.join(f'<{tag}>{esc(c)}</{tag}>' for c in cells)+'</tr>')
    return '<div class="scroll"><table>'+''.join(out)+'</table></div>'

class Portal:
    def __init__(self,root):
        self.root=root
        data=root/'portal-data'
        def load(key):
            return json.loads((data/(key+'.json')).read_text(encoding='utf-8'))
        self.pis=load('labels')
        self.cfg=load('settings')
        self.visible=self.cfg.get('visible',True)
        self.title=self.cfg['title']
        self.labels=self.cfg['labels']
        self.country=load('country')
        self.orgs={}
        self.posts=[]
        self.pages={'home':'index','news':'news','organs':'institutions','decisions':'decisions'}
        if self.country.get('visible',True):
            self.pages['country']='country'
        if not self.visible:
            return
        for key in ('parliament','president','cabinet','council','court'):
            inst=load(key)
            if inst.get('visible',True):
                self.orgs[key]=inst
        if not self.orgs:
            del self.pages['organs']
        codes=set()
        for path in sorted((data/'posts').glob('*.json')):
            post=load('posts/'+path.stem)
            if not post.get('published') or post.get('org') not in self.orgs:
                continue
            code=post['code']
            if not re.fullmatch('[a-z0-9][a-z0-9_-]*',code) or code in codes:
                raise ValueError(f'Невалиден или повторен идентификатор на публикация: {path}')
            codes.add(code)
            post['url']='post-'+code+'.html'
            post['section']='decisions' if post['kind'] in ('Решение','Съобщение') else 'news'
            post['when']=datetime.date.fromisoformat(post['date']).strftime('%d.%m.%Y')
            self.posts.append(post)
        self.posts.sort(key=lambda d:d['date'],reverse=True)

    def media(self,value,pdf=False):
        if not value:
            return ''
        path=str(value).lstrip('/')
        if path=='assets/gerb.webp' and not pdf:
            return '../'+path
        if not path.startswith('uploads/') or '\\' in path or '..' in path.split('/'):
            return ''
        allowed={'.pdf'} if pdf else {'.jpg','.jpeg','.png','.webp','.gif','.avif'}
        item=self.root/path
        if item.suffix.lower() not in allowed or not item.is_file():
            print('WARNING: Пропуснат файл на портала: '+path)
            return ''
        return '../'+quote(path,safe='/')

    def figure(self,path,cap='',alt='',cls=''):
        url=self.media(path)
        if not url:
            return ''
        caption='<figcaption>'+esc(cap)+'</figcaption>' if cap else ''
        return f'<figure class="{cls}"><a href="{url}"><img src="{url}" alt="{esc(cap or alt)}"></a>{caption}</figure>'

    def files(self,data):
        items=[]
        for doc in data.get('files') or []:
            url=self.media(doc.get('pdf'),True)
            if url:
                items.append('<li>'+link(url,doc['title']+' (PDF)')+'</li>')
        return heading(self.labels['attachments'])+'<ul>'+''.join(items)+'</ul>' if items else ''

    def sections(self,data,contents=False):
        body=toc=''
        for i,s in enumerate(data.get('sections') or [],1):
            title=s.get('title','')
            image=self.figure(s.get('image'),s.get('caption'),title,'illustration')
            body+=f'<section id="part-{i}">'+(heading(title) if title else '')+image+prose(s.get('body'))+table(list(rows(s.get('table'))))+'</section>'
            if title:
                toc+='<li>'+link('#part-'+str(i),title)+'</li>'
        if contents and toc:
            body='<nav class="contents"><b>'+esc(self.labels['contents'])+'</b><ol>'+toc+'</ol></nav>'+body
        return body

    def page(self,slug,title,active,body):
        l,c=self.labels,self.cfg
        nav=''.join('<a '+('aria-current="page" ' if key==active else '')+f'href="{name}.html">{esc(l[key])}</a>' for key,name in self.pages.items())
        back=link('../index.html',l['back'])
        motto='<span class="motto">'+esc(c['motto'])+'</span>' if c.get('motto') else ''
        self.write('portal/'+slug+'.html',f'''<!doctype html>
<html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | {esc(self.title)}</title><link rel="icon" href="../assets/favicon.png">
<link rel="stylesheet" href="../assets/portal.css"><script defer src="../assets/portal.js"></script></head>
<body id="top"><div class="paper">
<div class="utility"><span class="tricolor"></span><span>‹ &nbsp;{back}</span></div>
<header><a class="brand" href="index.html"><img src="../assets/gerb.webp" alt=""><span><small>{esc(c.get('state'))}</small><strong>{esc(self.title)}</strong></span></a>{motto}</header>
<nav class="menu">{nav}</nav><main>{body}</main>
<footer><span>{esc(c.get('footer'))}</span><a href="#top">{esc(l['to_top'])} ↑</a></footer>
</div></body></html>''')

    def directory(self):
        return '<ul class="directory">'+''.join('<li>'+link(key+'.html',d['title'])+'</li>' for key,d in self.orgs.items())+'</ul>'

    def rail(self):
        l=self.labels
        organs=(heading(l['organs'])+self.directory()) if self.orgs else ''
        about=''
        if 'country' in self.pages:
            country=self.country
            flag=self.media(country.get('flag'))
            image=f'<img src="{flag}" alt="">' if flag else ''
            about='<a class="nation" href="country.html">'+image+'<span>'+esc(l['country'])+' ›</span></a>'
        return '<aside>'+organs+about+'</aside>' if organs or about else ''

    def story(self,p,full=False,archive=False):
        k=p['org']
        attr=''
        if archive:
            words=' '.join(str(p.get(field) or '') for field in ('body','lead','title'))
            attr=f' data-row data-org="{k}" data-date="{p["date"]}" data-kind="{esc(p["kind"])}" data-words="{esc(words)}"'
        meta=f'<div class="meta"><time datetime="{p["date"]}">{p["when"]}</time> · {link(k+".html",self.orgs[k]["title"])} · {esc(p["kind"])}</div>'
        image=self.figure(p.get('cover'),p.get('caption') if full else '',p['title'],'cover')
        title='<h1>'+esc(p['title'])+'</h1>' if full else '<h3>'+link(p['url'],p['title'])+'</h3>'
        lead='<div class="lead">'+prose(p.get('lead'))+'</div>' if p.get('lead') else ''
        rest=''
        if full:
            pics=''.join(self.figure(a.get('image'),a.get('caption'),p['title']) for a in p.get('gallery') or [])
            rest=prose(p.get('body'))+('<div class="gallery">'+pics+'</div>' if pics else '')+self.files(p)
        return f'<article class="story"{attr}><div class="summary"><div>{meta}{title}{lead}</div>{image}</div>{rest}</article>'

    def filters(self,options,placeholder):
        l=self.labels
        fields=f'<label>{esc(placeholder)}<input type="search" name="q"></label>'
        for key,label,values in options:
            if key=='date':
                fields+='<label>'+esc(l['date'])+'<input type="date" name="date"></label>'
            elif values:
                fields+='<label>'+esc(label)+'<select name="'+key+'">'+opt('',l['all'])+''.join(opt(val,t) for val,t in values)+'</select></label>'
        return '<form class="filters" hidden>'+fields+'<button type="reset">'+esc(l['clear'])+'</button><output aria-live="polite"></output></form><p class="zero" hidden>'+esc(l['noresults'])+'</p>'

    def archive(self,posts,by_org=True):
        if not posts:
            return '<p>'+esc(self.labels['empty'])+'</p>'
        l=self.labels
        sources=[(key,d['title']) for key,d in self.orgs.items()] if by_org else []
        kinds=sorted({p['kind'] for p in posts})
        return '<div data-filter>'+self.filters([('org',l['source'],sources),('kind',l['kind'],[(x,x) for x in kinds]),('date','',[])],l['search'])+''.join(self.story(p,archive=True) for p in posts)+'</div>'

    def deputies(self,org):
        """One page per current representative. A biography is optional."""
        import unicodedata
        import zlib
        from collections import Counter
        def norm(value):
            return unicodedata.normalize('NFC',' '.join((value or '').casefold().split()))
        def code(value):
            result=norm(value)
            if result and not re.fullmatch('[a-z0-9][a-z0-9_-]{0,63}',result):
                raise ValueError('Невалиден код на народен представител: '+result)
            return result
        entries=[]
        for row in rows(org.get('roster')):
            if row[0]:
                name,party,district,uid=(row+['','',''])[:4]
                entries.append(dict(name=name,party=party,district=district,uid=code(uid)))
        leaders=org.get('leaders') or []
        # An office holder may be listed before the full membership is entered.
        by_name=Counter(norm(m['name']) for m in entries)
        explicit={m['uid'] for m in entries if m['uid']}
        office={}
        for i,p in enumerate(leaders):
            n,uid=norm(p['name']),code(p.get('uid'))
            if uid and uid in explicit:
                match=next(m for m in entries if m['uid']==uid)
            elif not uid and by_name[n]==1:
                match=next(m for m in entries if norm(m['name'])==n)
            elif by_name[n]==0:
                match=dict(name=p['name'],party='',district='',uid=uid,office_only=True)
                entries.append(match)
                by_name[n]+=1
                if uid:
                    explicit.add(uid)
            else:
                print('WARNING: За еднозначна връзка с ръководството въведи съвпадащ код за '+p['name'])
                continue
            match['office']=p
            office[i]=match
        extras={}
        for p in org.get('profiles') or []:
            uid=code(p.get('uid'))
            n=norm(p.get('name'))
            key=('id',uid) if uid else ('name',n)
            if key in extras:
                raise ValueError('Две допълнения за един профил: '+str(key[1]))
            extras[key]=p
        slugs=set()
        for m in entries:
            n,uid=norm(m['name']),m['uid']
            if uid:
                slug='mp-id-'+uid
            else:
                if by_name[n]>1:
                    raise ValueError('Добави различни кодове в четвъртата колона за съименниците: '+m['name'])
                slug='mp-%08x' % zlib.crc32(n.encode('utf-8'))
            if slug in slugs:
                raise ValueError('Повтарящ се адрес на депутат. Провери кодовете за '+m['name'])
            slugs.add(slug)
            m['url']=slug+'.html'
            extra=extras.pop(('id',uid),None) if uid else None
            if extra is None and by_name[n]==1:
                extra=extras.pop(('name',n),None)
            m['extra']=extra or {}
            self.profile(org,m,slug)
        if extras:
            print('WARNING: Допълнителни данни без съответстващ профил:',list(extras))
        return [m for m in entries if not m.get('office_only')],office

    def profile(self,org,m,slug):
        labels=self.labels
        name=m['name']
        leader=m.get('office',{})
        data=m['extra']
        title=org.get('member_title') or 'Народен представител'
        position=leader.get('role') or data.get('role')
        image=self.figure(data.get('image') or leader.get('image'),'',name,'portrait')
        bio=data.get('bio') or leader.get('bio')
        info=[(labels['party'],m['party']),(labels['district'],m['district'])]
        info.extend((x.get('label'),x.get('value')) for x in data.get('facts') or [])
        cells=''.join('<tr><th scope="row">'+esc(k)+'</th><td>'+esc(v)+'</td></tr>' for k,v in info if k and v)
        back='parliament.html' if m.get('office_only') else 'parliament.html#members'
        text='<p>‹ '+link(back,org['title'] if m.get('office_only') else labels['members'])+'</p>'
        text+='<h1>'+esc(name)+'</h1><div class="person">'+image+'<div><div class="role">'+esc(title)+'</div>'
        text+='<h3>'+esc(position or org['title'])+'</h3></div></div>'
        if cells:
            text+='<table>'+cells+'</table>'
        if bio:
            text+=heading(org.get('bio_title') or 'Биография')+prose(bio)
        text+=self.sections(data)
        self.page(slug,name,'organs','<div class="columns"><div>'+text+'</div>'+self.rail()+'</div>')

    def roster(self,records):
        if not records:
            return ''
        l=self.labels
        groups={}
        districts=set()
        for m in records:
            g,d=m['party'],m['district']
            if g:
                groups[g]=groups.get(g,0)+1
            if d:
                districts.add(d)
        summary=''
        if groups:
            summary=heading(l['distribution'])+'<dl class="counts">'+''.join('<div><dt>'+esc(g)+'</dt><dd>'+str(n)+'</dd></div>' for g,n in sorted(groups.items(),key=lambda x:-x[1]))+'</dl>'
        opts=[('party',l['party'],[(g,g) for g in sorted(groups)]),('district',l['district'],[(d,d) for d in sorted(districts)])]
        search=self.filters(opts,l['name'])
        labels=[l['name']]+[t for k,t,v in opts if v]
        head='<tr>'+''.join('<th>'+esc(x)+'</th>' for x in labels)+'</tr>'
        body=''
        for m in records:
            name,g,d=m['name'],m['party'],m['district']
            cells=([g] if groups else [])+([d] if districts else [])
            body+=f'<tr data-row data-words="{esc(name)}" data-party="{esc(g)}" data-district="{esc(d)}"><td>'+link(m["url"],name)+'</td>'+''.join('<td>'+esc(x)+'</td>' for x in cells)+'</tr>'
        return summary+'<section id="members">'+heading(l['members'])+'<div data-filter>'+search+'<div class="scroll"><table><thead>'+head+'</thead><tbody>'+body+'</tbody></table></div></div></section>'

    def institution(self,key,org):
        l=self.labels
        people=''
        members,office=self.deputies(org) if key=='parliament' else ([],{})
        for i,person in enumerate(org.get('leaders') or []):
            person_name='<a style="text-decoration:underline" href="'+office[i]['url']+'">'+esc(person['name'])+'</a>' if i in office else esc(person['name'])
            image=self.figure(person.get('image'),'',person['name'],'portrait')
            people+='<article class="person">'+image+'<div><h3>'+person_name+'</h3><div class="role">'+esc(person.get('role'))+'</div>'+prose(person.get('bio'))+'</div></article>'
        text='<h1>'+esc(org['title'])+'</h1>'+prose(org.get('intro'))
        if people:
            text+=heading(l['leadership'])+people
        if key=='parliament':
            text+=self.roster(members)
        else:
            members=list(rows(org.get('roster')))
            if members:
                text+=heading(l['composition'])+table([[l['name'],l.get('role','Длъжност')]]+members)
        text+=self.sections(org)+self.files(org)
        posts=[p for p in self.posts if p['org']==key]
        if posts:
            text+=heading(l['more'])+self.archive(posts,False)
        return '<div class="columns"><div>'+text+'</div>'+self.rail()+'</div>'

    def encyclopedia(self):
        d=self.country
        symbols=''.join(self.figure(d.get(k),d.get(k+'_label'),d['title']) for k in ('flag','crest'))
        facts=''.join('<tr><th>'+esc(row['label'])+'</th><td>'+esc(row['value'])+'</td></tr>' for row in d.get('facts') or [])
        side=''
        if symbols or facts:
            side='<aside class="facts">'+heading(d['title'])+('<div class="symbols">'+symbols+'</div>' if symbols else '')+('<table>'+facts+'</table>' if facts else '')+'</aside>'
        return '<div class="columns wiki"><div><h1>'+esc(d['title'])+'</h1>'+prose(d.get('intro'))+self.sections(d,True)+'</div>'+side+'</div>'

    def generate(self,write):
        self.write=write
        if not self.visible:
            return
        l=self.labels
        notice=prose(self.cfg.get('notice'))
        home='<div class="notice">'+notice+'</div>' if notice else ''
        visible=self.posts[:max(1,min(25,int(self.cfg.get('limit') or 5)))]
        if visible:
            home+=heading(l['latest'])+'<div class="feed">'+''.join(self.story(p) for p in visible)+'</div>'
            home+='<p class="more">'+link('news.html',l['news_link'])+' &nbsp; · &nbsp; '+link('decisions.html',l['decisions'])+'</p>'
        elif 'country' in self.pages:
            d=self.country
            home+='<div class="intro"><h1>'+link('country.html',d['title'])+'</h1>'+prose(d.get('intro'))+self.sections({'sections':(d.get('sections') or [])[:1]})+'</div>'
        else:
            home+=heading(l['latest'])+self.archive([])
        self.page('index',l['home'],'home','<div class="columns"><div>'+home+'</div>'+self.rail()+'</div>')
        for key in ('news','decisions'):
            self.page(key,l[key],key,'<h1>'+esc(l[key])+'</h1>'+self.archive([p for p in self.posts if p['section']==key]))
        for post in self.posts:
            key=post['section']
            self.page(post['url'][:-5],post['title'],key,'<div class="detail"><p>‹ '+link(key+'.html',l[key])+'</p>'+self.story(post,True)+'</div>')
        if self.orgs:
            directory='<h1>'+esc(l['organs'])+'</h1>'
            for key,org in self.orgs.items():
                leaders=org.get('leaders') or []
                first=leaders[0] if leaders else {}
                directory+='<section class="org"><h2>'+link(key+'.html',org['title'])+'</h2>'+prose(' · '.join(x for x in (first.get('name'),first.get('role')) if x))+'</section>'
                self.page(key,org['title'],'organs',self.institution(key,org))
            self.page('institutions',l['organs'],'organs',directory)
        if 'country' in self.pages:
            self.page('country',self.country['title'],'country',self.encyclopedia())
