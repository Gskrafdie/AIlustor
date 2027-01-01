#!/usr/bin/env python3
"""Finish the public site after pieces were added or replaced.
  finish.py DIR            DIR is the clone of github.com/Gskrafdie/AIlustor
Gives every file version its own address (so nobody sees an old copy), draws the share card (link preview) and writes the page
of each piece, and updates the count in README.md. Safe to run again: unchanged pieces come out identical."""
import datetime,hashlib,html,json,os,re,shutil,sys
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from cards import card; from refs import LIMIT,fix; import media
D=os.path.abspath(sys.argv[1])+'/'; URL='https://gskrafdie.github.io/AIlustor/'
SER={'qp':'Qur’an patterns','ramadan':'100 days till Ramadan','rooted':'Rooted'}; LANE={'dhikr':'Dhikr','reminder':'Reminder','dua':'Duʿāʾ'}
with open(D+'library.json',encoding='utf-8') as fh: lib=json.load(fh)
with open(D+'more.json',encoding='utf-8') as fh: more=json.load(fh)
# every verse in a caption is named, whichever way the caption came in
named=0
for i,m in more.items():
    c,log,long=fix(m.get('cap',''))
    if long: print(f"NOTE {i}: its caption still has bare verse numbers ({', '.join(b for _,b in log)}). Naming them needs {long-LIMIT} characters fewer: shorten a few plain words, never a quotation or a fact, and run finish.py again")
    elif log: m['cap']=c; named+=1; print(f"{i}: named {', '.join(b for _,b in log)}")
if named:
    with open(D+'more.json','w',encoding='utf-8') as fh: fh.write('{\n'+',\n'.join(json.dumps(k)+':'+json.dumps(v,ensure_ascii=False,separators=(',',':')) for k,v in more.items())+'\n}')
L=lib['items']; E=lambda s:html.escape(s,quote=True)
def h(p):
    with open(p,'rb') as fh: return hashlib.sha256(fh.read()).hexdigest()[:8]
bad=[i['id'] for i in L if not more.get(i['id'],{}).get('cap')]
if bad: sys.exit(f'no caption: {bad}. Every piece needs its caption before it goes in.')
v={f'{d}/{f}':h(D+f'{d}/{f}') for d in 'timrh' if os.path.isdir(D+d) for f in sorted(os.listdir(D+d)) if f!='p.html'}
if lib.get('homes'):                                           # pictures and reel sound live in the media repositories: a file written just now is read there, the others keep what the library already says
    for f,n in media.where(lib).items():
        s=f'{media.folder(D,n)}/{f}'; v.pop(f,None)
        if os.path.exists(s): v[f]=h(s)
        elif f in lib.get('v',{}): v[f]=lib['v'][f]
    v=dict(sorted(v.items(),key=lambda x:('timrh'.index(x[0][0]),x[0])))
    for i in L:
        if 'q' not in i: sys.exit(f"{i['id']} has no media repository: add it with add.py")
for i in L:                                                    # nothing may point at a file that is not there
    need=[f"t/{i['h'][0]}.webp"]+([f"m/{i['au']}.mp3",f"r/{i['s']}-{i['n']//10}.json"] if i['k']=='reel' else [f"i/{i['id']}.jpg"]+([f"h/{i['id']}.jpg"] if i.get('hb') else [])+media.films(i))
    lost=[f for f in need if f not in v]
    if lost: sys.exit(f"{i['id']}: missing {lost}")
j=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'))
# the needs a piece answers (Search shows them as topics): kept by hand in tools/needs.json, with a first guess for new pieces
NF=D+'tools/needs.json'
with open(NF,encoding='utf-8') as fh: N=json.load(fh)
WORD=dict(forgiveness=r'forgiv|repent|\btawbah|\bsinned',worry=r'worr|anxi|\bfear\b|distress|overwhelm',hope=r'\bhope|despair|\brelief',patience=r'patien|\bṣabr|hardship|\btrial',money=r'\bmoney|\brizq|provision|wealth|poverty|\bdebt',trust=r'tawakkul|rel(y|ied) on allah|trust in allah',gratitude=r'grat(eful|itude)|thank',family=r'\bparent|\bmother|\bfather|\bchildren|\bwife|\bhusband',hurt=r'\banger|\bangry|insult|argu(e|ing|ment)|pardon')
seen=set(N.get('_seen',[])); 
if not seen: seen={i['id'] for i in L}
for i in L:
    if i['id'] in seen: continue
    t=(i['t']+' '+more[i['id']]['cap'].split('Sources')[0]).lower(); g=[k for k,r in WORD.items() if len(re.findall(r,t))>1]
    for k in g: N[k].append(i['id'])
    print(f"NOTE {i['id']}: guessed topics {g or 'none'} for Search. Read it and correct tools/needs.json if that is wrong, then run finish.py again"); seen.add(i['id'])
N['_seen']=sorted(seen&{i['id'] for i in L})
with open(NF,'w',encoding='utf-8') as fh: fh.write('{\n'+',\n'.join(json.dumps(k)+':'+json.dumps(v,ensure_ascii=False) for k,v in N.items())+'\n}\n')
for i in L:
    w=[k for k in N if k[0]!='_' and i['id'] in N[k]]; i.pop('w',None)
    if w: i['w']=w
v['more.json']=h(D+'more.json')                                # the captions count as a change too
out=lambda:'{"updated":"%s",%s"v":%s,"items":[\n'%(lib['updated'],f'"homes":{j(lib["homes"])},' if lib.get('homes') else '',j(v))+',\n'.join(j(x) for x in L)+'\n]}'
with open(D+'library.json',encoding='utf-8') as fh: was=fh.read()
if out()!=was: lib['updated']=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')   # devices keep a copy and compare this date
with open(D+'library.json','w',encoding='utf-8') as fh: fh.write(out())
def lead(c):
    lines=[x.strip() for x in c.split('\n') if x.strip()]
    p=[x for x in lines if not re.match(r'[^A-Za-z]*[\u0600-\u06ff]',x)]
    if not p: p=lines or ['']
    o=p[0]+(' '+p[1] if len(p[0])<70 and len(p)>1 and not re.match('Sources|•|—',p[1]) else ''); return o if len(o)<200 else o[:197].rsplit(' ',1)[0]+'…'
os.makedirs(D+'o',exist_ok=True); os.makedirs(D+'p',exist_ok=True); sheets={}; ids={i['id'] for i in L}
for f in os.listdir(D+'o'): f[:-4] in ids or os.remove(D+'o/'+f)
for f in os.listdir(D+'p'):
    if f not in ids:
        fp=D+'p/'+f; shutil.rmtree(fp) if os.path.isdir(fp) else os.remove(fp)
force_all='--all' in sys.argv[2:]
cache_p=D+'.git/ailustor-og-cache.json'
og_cache={}
if not force_all and os.path.isdir(D+'.git') and os.path.exists(cache_p):
    try:
        with open(cache_p,encoding='utf-8') as fh: og_cache=json.load(fh)
    except Exception: og_cache={}
cards_v=h(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cards.py'))
next_cache={}; drawn=0
for i in L:
    n,k=map(int,i['h'])
    t=i['t']; sub=f"{SER[i['s']]}, episode {i['n']}" if i['k']=='reel' else f"{LANE[i['c']]}, {i['ref']}" if i['k']=='card' else i.get('ref') or 'AIlustor library'; long=i['d'] if i['k']=='reel' else None; z=800 if i['k']=='card' else 750; cap=more[i['id']]['cap']; d=lead(cap); u=f"{URL}p/{i['id']}/"
    o_path=f"{D}o/{i['id']}.jpg"
    fp=hashlib.sha256(j([cards_v,v[f"t/{n}.webp"],k,t,sub,cap,i['a'],long]).encode('utf-8')).hexdigest()[:16]
    if force_all or not os.path.exists(o_path) or og_cache.get(i['id'])!=fp:
        im=sheets.get(n) or sheets.setdefault(n,Image.open(f'{D}t/{n}.webp').convert('RGB'))
        card(im.crop((k%3*600,k//3*z,k%3*600+600,k//3*z+z)),t,sub,cap,i['a'],long).save(o_path,quality=84,progressive=True)
        drawn+=1
    next_cache[i['id']]=fp
    body=''.join(f'<p>{E(x)}</p>' for x in cap.split('\n') if x.strip()); os.makedirs(D+f"p/{i['id']}",exist_ok=True)
    p_path=D+f"p/{i['id']}/index.html"
    page_html=f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(t)} · AIlustor library</title>
<meta name="description" content="{E(d)}">
<link rel="canonical" href="{u}">
<meta property="og:type" content="website"><meta property="og:site_name" content="AIlustor library"><meta property="og:title" content="{E(t+' · '+sub)}"><meta property="og:description" content="{E(d)}">
<meta property="og:url" content="{u}"><meta property="og:image" content="{URL}o/{i['id']}.jpg?v={h(o_path)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../../icon.svg" type="image/svg+xml"><meta name="theme-color" content="#0c0c0e">
<script>location.replace('../../#{i['id']}')</script>
<style>body{{margin:0;background:#0c0c0e;color:#f5f2ec;font:16px/1.6 system-ui,sans-serif}}main{{max-width:600px;margin:auto;padding:24px}}img{{width:100%;height:auto;border-radius:18px}}a{{color:inherit}}</style></head>
<body><main><img src="../../o/{i['id']}.jpg" width="1200" height="630" alt="{E(t)}"><h1>{E(t)}</h1><p>{E(sub)}</p>{body}<p><a href="../../#{i['id']}">Open in the AIlustor library</a></p><p>More on Instagram: <a href="https://www.instagram.com/algo._.graphics/">@algo._.graphics</a></p></main></body></html>
'''
    old_html=''
    if os.path.exists(p_path):
        with open(p_path,encoding='utf-8') as fh: old_html=fh.read()
    if old_html!=page_html:
        with open(p_path,'w',encoding='utf-8') as fh: fh.write(page_html)
if os.path.isdir(D+'.git'):
    with open(cache_p,'w',encoding='utf-8') as fh: json.dump(next_cache,fh)
with open(D+'README.md',encoding='utf-8') as fh: r=fh.read()
with open(D+'README.md','w',encoding='utf-8') as fh: fh.write(re.sub(r'^\d+ pieces,',f'{len(L)} pieces,',r,flags=re.M))
mb=sum(os.path.getsize(os.path.join(a,f)) for a,_,fs in os.walk(D) if '.git' not in a.split(os.sep) for f in fs)/1e6
print(len(L),'pieces,',round(mb),'MB of the 1000 MB a GitHub Pages site may hold'+f' ({drawn} cards drawn)')
soft=[i['id'] for i in L if i['k']!='reel' and not i.get('hb')]
if soft: print('NOTE not at full resolution yet, draw these from their boards with boards.py make and add them again:',soft)
if mb>850: print('NOTE the site is nearly full: tell the user before adding more')
