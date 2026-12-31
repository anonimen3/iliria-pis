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
        self.posts=[]
        self.pages={'news':'news','decisions':'decisions'}
        if not self.visible:
            return
        self.country=load('country')
        # The previous 'visible' flag defaulted to true. Require a deliberate opt-in.
        if self.country.get('show_in_portal') is True:
            self.pages['country']='country'
        # Publisher codes are independent of the retired institutional pages.
        self.publishers={
            'parliament':'Народно събрание',
            'president':'Президентство',
            'cabinet':'Министерски съвет',
            'council':'Висш съдебен съвет',
            'court':'Конституционен съд',
        }
        codes=set()
        for path in sorted((data/'posts').glob('*.json')):
            post=load('posts/'+path.stem)
            if post.get('published') is not True:
                continue
            post['org']=str(post.get('org') or '').strip()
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
<header><a class="brand" href="index.html" title="{esc(l['home'])}"><img src="../assets/gerb.webp" alt=""><span><small>{esc(c.get('state'))}</small><strong>{esc(self.title)}</strong></span></a>{motto}</header>
<nav class="menu">{nav}</nav><main>{body}</main>
<footer><span>{esc(c.get('footer'))}</span><a href="#top">{esc(l['to_top'])} ↑</a></footer>
</div></body></html>''')

    def comments_enabled(self,p):
        return p['section']=='news' and p.get('comments_enabled',True) is not False

    def visible_comments(self,items):
        return [c for c in (items or []) if isinstance(c,dict)
                and c.get('visible',True) is not False
                and str(c.get('author') or '').strip()
                and str(c.get('body') or '').strip()]

    def comment_date(self,value):
        if not value:
            return ''
        try:
            dt=datetime.datetime.fromisoformat(str(value))
            label=dt.strftime('%d.%m.%Y, %H:%M')
            return f'<time datetime="{esc(dt.isoformat(timespec="minutes"))}">{label}</time>'
        except (ValueError,TypeError):
            return ''

    def comment_avatar(self,c):
        words=re.findall(r'[^\W_]+',str(c.get('author') or ''),flags=re.UNICODE)
        initials=''.join(w[0].upper() for w in words[:2]) or '?'
        url=self.media(c.get('avatar'))
        if url:
            return f'<span class="comment-avatar"><img src="{esc(url)}" alt="" loading="lazy" decoding="async" width="38" height="38"></span>'
        return f'<span class="comment-avatar comment-initials" aria-hidden="true">{esc(initials)}</span>'

    def comment_item(self,c,reply=False):
        author=esc(str(c.get('author') or '').strip())
        date=self.comment_date(c.get('date'))
        date_html=' <span class="comment-separator">·</span> '+date if date else ''
        body='<p>'+esc(str(c.get('body') or '').strip()).replace('\n','<br>')+'</p>'
        children='' if reply else ''.join(self.comment_item(r,True) for r in self.visible_comments(c.get('replies')))
        replies='<ol class="comment-replies" aria-label="Отговори">'+children+'</ol>' if children else ''
        return f'<li class="citizen-comment"><div class="comment-header">{self.comment_avatar(c)}<div class="comment-meta"><strong>{author}</strong>{date_html}</div></div><div class="comment-body">{body}</div>{replies}</li>'

    def comment_count(self,p):
        comments=self.visible_comments(p.get('comments'))
        return sum(1+len(self.visible_comments(c.get('replies'))) for c in comments)

    def comments(self,p):
        if not self.comments_enabled(p):
            return ''
        items=self.visible_comments(p.get('comments'))
        count=self.comment_count(p)
        note='<p class="comment-note">Фиктивни коментари на жители на Република Илирия.</p>'
        body='<ol class="comment-list">'+''.join(self.comment_item(c) for c in items)+'</ol>' if items else '<p class="comment-empty">Все още няма коментари.</p>'
        return f'<section class="citizen-comments" id="comments" aria-labelledby="comments-title"><h2 id="comments-title">Коментари на гражданите ({count})</h2>{note}{body}</section>'

    def story(self,p,full=False,archive=False):
        k=p['org']
        source=self.publishers.get(k,k)
        attr=''
        if archive:
            words=' '.join([source,p['kind']]+[str(p.get(field) or '') for field in ('body','lead','title')])
            attr=f' data-row data-org="{esc(k)}" data-date="{p["date"]}" data-kind="{esc(p["kind"])}" data-words="{esc(words)}"'
        parts=[f'<time datetime="{esc(p["date"])}">{p["when"]}</time>',esc(source),esc(p['kind'])]
        meta='<div class="meta">'+' · '.join(x for x in parts if x)+'</div>'
        image=self.figure(p.get('cover'),p.get('caption') if full else '',p['title'],'cover')
        title='<h1>'+esc(p['title'])+'</h1>' if full else '<h3>'+link(p['url'],p['title'])+'</h3>'
        lead='<div class="lead">'+prose(p.get('lead'))+'</div>' if p.get('lead') else ''
        rest=''
        if full:
            pics=''.join(self.figure(a.get('image'),a.get('caption'),p['title']) for a in p.get('gallery') or [])
            rest=prose(p.get('body'))+('<div class="gallery">'+pics+'</div>' if pics else '')+self.files(p)
        comment_link=''
        if not full and self.comments_enabled(p):
            count=self.comment_count(p)
            if count:
                comment_link='<p class="comment-link">'+link(p['url']+'#comments','1 коментар' if count==1 else f'{count} коментара')+'</p>'
        return f'<article class="story"{attr}><div class="summary"><div>{meta}{title}{lead}{comment_link}</div>{image}</div>{rest}</article>'

    def filters(self,options,placeholder):
        l=self.labels
        fields=f'<label>{esc(placeholder)}<input type="search" name="q"></label>'
        for key,label,values in options:
            if key=='date':
                fields+='<label>'+esc(l['date'])+'<input type="date" name="date"></label>'
            elif values:
                fields+='<label>'+esc(label)+'<select name="'+key+'">'+opt('',l['all'])+''.join(opt(val,t) for val,t in values)+'</select></label>'
        return '<form class="filters" hidden>'+fields+'<button type="reset">'+esc(l['clear'])+'</button><output aria-live="polite"></output></form><p class="zero" hidden>'+esc(l['noresults'])+'</p>'

    def archive(self,posts):
        if not posts:
            return '<p>'+esc(self.labels['empty'])+'</p>'
        l=self.labels
        keys={p['org'] for p in posts if p['org']}
        sources=sorted(((key,self.publishers.get(key,key)) for key in keys),key=lambda pair:pair[1])
        kinds=sorted({p['kind'] for p in posts})
        return '<div data-filter>'+self.filters([('org',l['source'],sources),('kind',l['kind'],[(x,x) for x in kinds]),('date','',[])],l['search'])+''.join(self.story(p,archive=True) for p in posts)+'</div>'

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
        home+='<h1>'+esc(l['latest'])+'</h1>'
        if visible:
            home+='<div class="feed">'+''.join(self.story(p) for p in visible)+'</div>'
            home+='<p class="more">'+link('news.html',l['news_link'])+' &nbsp; · &nbsp; '+link('decisions.html',l['decisions'])+'</p>'
        else:
            home+=self.archive([])
        self.page('index',l['home'],'home',home)
        for key in ('news','decisions'):
            self.page(key,l[key],key,'<h1>'+esc(l[key])+'</h1>'+self.archive([p for p in self.posts if p['section']==key]))
        for post in self.posts:
            key=post['section']
            self.page(post['url'][:-5],post['title'],key,'<div class="detail"><p>‹ '+link(key+'.html',l[key])+'</p>'+self.story(post,True)+self.comments(post)+'</div>')
        if 'country' in self.pages:
            self.page('country',self.country['title'],'country',self.encyclopedia())
