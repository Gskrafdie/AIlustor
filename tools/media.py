#!/usr/bin/env python3
"""The heavy files (h/ and i/ pictures, reel sound, the films of the daily cards) live in their own public repositories next to this one:
AIlustor-posters-1, AIlustor-infographics-1, AIlustor-reels-1, AIlustor-cards-1, then -2 and so on. library.json lists them in "homes"; an item's "q" says which one holds it.
On disk they sit beside DIR, e.g. SITE and AIlustor-posters-1 in the same folder.
  media.py open DIR        fetch each of them lightly (no old pictures are downloaded); add.py then writes new files there
  media.py push DIR        publish what add.py wrote, and wait until every file can be opened on the web. Always before library.json is pushed
  media.py check DIR       every file the library names is on the web, at the right size
  media.py next DIR KIND   after the user has created the next repository (KIND: poster, info, reel or card): new pieces go there from now on"""
import concurrent.futures as cf,hashlib,json,os,re,subprocess,sys,time,urllib.request,urllib.error
NAME={'poster':'AIlustor-posters-','info':'AIlustor-infographics-','reel':'AIlustor-reels-','card':'AIlustor-cards-'}; WEB='https://gskrafdie.github.io/'; FULL=800e6      # leaves room for corrections: GitHub allows 1000 MB a site
def load(D):
    with open(os.path.join(D,'library.json'),encoding='utf-8') as fh: return json.load(fh)
def folder(D,name): return os.path.join(os.environ.get('AILUSTOR_MEDIA') or os.path.dirname(os.path.abspath(D)),name)
def films(i): return [f"m/{i['id']}.mp4",f"m/{i['id']}-hd.mp4"] if i['k']=='card' else []      # the moving card, at 1080 x 1440 and 2160 x 2880
def files(i): return [f"m/{i['au']}.mp3"] if i['k']=='reel' else [f"i/{i['id']}.jpg"]+([f"h/{i['id']}.jpg"] if i.get('hb') else [])+films(i)
def size(i): return i['d']*24e3 if i['k']=='reel' else sum(i.get(x,0) for x in('b','hb','f','fh'))
def where(lib):
    """each heavy file -> the name of the repository that holds it"""
    H=lib.get('homes') or []; w={}
    for i in lib['items']:
        if 'q' not in i: continue
        for f in files(i):
            if i['k']!='reel' or i['au']==i['id'] or f not in w: w[f]=H[i['q']]
    return w
def last(lib,k): return max((n for n,h in enumerate(lib['homes']) if h.startswith(NAME[k])),key=lambda n:int(lib['homes'][n].rsplit('-',1)[1]))
def place(lib,k,new=5e6):
    """the repository for a new piece: the newest one of its kind, as long as it has room"""
    if not any(h.startswith(NAME[k]) for h in lib['homes']): sys.exit(f'no repository for {k} yet: the user creates {NAME[k]}1, then run media.py next')
    n=last(lib,k); used=sum(size(i) for i in lib['items'] if i.get('q')==n and (i['k']!='reel' or i['au']==i['id']))
    if used+new>FULL:
        h=lib['homes'][n]; a,b=h.rsplit('-',1); sys.exit(f'{h} is full ({used/1e6:.0f} MB). Ask the user to create the public repository {a}-{int(b)+1} (https://github.com/new?name={a}-{int(b)+1}&visibility=public), then run media.py next')
    if used+new>FULL*.9: print(f"NOTE {lib['homes'][n]} holds {used/1e6:.0f} of {FULL/1e6:.0f} MB: tell the user that the next one will be needed soon")
    return n
def written(d): return [f'{s}/{x}' for s in('h','i','m') if os.path.isdir(f'{d}/{s}') for x in sorted(os.listdir(f'{d}/{s}'))]      # the files that are really on disk here
def git(d,*a,**k): return subprocess.run(['git','-C',d,*a],check=k.pop('check',True),capture_output=True,text=True,**k).stdout.strip()
def right(d,h):
    """stop unless folder d really is a clone of repository h: media must never go into another one"""
    u=git(d,'remote','get-url','origin')
    if not re.search(rf'/{re.escape(h)}(\.git)?/?$',u,re.I): sys.exit(f"{d} is a clone of {u.rsplit('/',1)[-1]}, not of {h}. Move it away and run media.py open again")
def opened(D):
    base=git(D,'remote','get-url','origin'); lib=load(D)
    for h in lib['homes']:
        d=folder(D,h)
        if os.path.isdir(d+'/.git'):
            right(d,h)
            here=lambda r:dict(reversed(x.split(' ',2)[2].split('\t')) for x in git(d,'ls-tree','-r',r).split('\n') if x); sent=here('origin/main'); git(d,'fetch','-q','--depth','1','origin','+main:refs/remotes/origin/main'); now=here('origin/main')
            for f in written(d):                               # a file left from an earlier run that has been corrected since must not go back over the newer one
                a=git(d,'hash-object','--',f)
                if a==sent.get(f) and a!=now.get(f): os.remove(f'{d}/{f}'); print('left over, removed:',h,f)
            git(d,'reset','-q','--soft','origin/main'); git(d,'read-tree','HEAD'); print(h,'is up to date'); continue
        subprocess.run(['git','clone','-q','--depth','1','--filter=blob:none','--no-checkout','-b','main',re.sub(r'/ailustor(?=(\.git)?/?$)','/'+h,base,flags=re.I),d],check=True); right(d,h); git(d,'read-tree','HEAD'); print(h,'ready')
def head(u,tries=3):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,method='HEAD'),timeout=30) as r: return int(r.headers.get('Content-Length') or 0)
        except urllib.error.HTTPError as e:
            if e.code==404: return -1
        except Exception: pass
        time.sleep(2*n+1)
    return -2
def push(D):
    lib=load(D); new=[]
    for h in lib['homes']:
        d=folder(D,h)
        if not os.path.isdir(d): continue
        fs=written(d)
        if not fs: continue
        right(d,h); git(d,'add','--',*fs); new+=[(h,f) for f in fs]        # also those an earlier try has pushed: whether they are live is what counts
        ch=[x for x in git(d,'diff','--cached','--name-only').split('\n') if x]
        if not ch:
            if git(d,'rev-list','origin/main..HEAD'): git(d,'push','-q','origin','HEAD:main'); print(h,'pushed what an earlier try had left')
            continue
        assert not git(d,'diff','--cached','--name-only','--diff-filter=D'),'a push must never delete media'
        git(d,'-c','user.name=AIlustor','-c','user.email=Gskrafdie@users.noreply.github.com','commit','-qm',f'{len(ch)} file(s) for the library'); git(d,'push','-q','origin','HEAD:main'); print(h,'pushed',len(ch),'files')
    t=time.time(); todo=dict.fromkeys(new)
    while todo and time.time()-t<900:                          # the web copy must be the very same file before the library points at it
        for h,f in list(todo):
            with open(f'{folder(D,h)}/{f}','rb') as fh: a=fh.read()
            try:
                with urllib.request.urlopen(f'{WEB}{h}/{f}?{hashlib.sha256(a).hexdigest()[:8]}-{int(time.time())}',timeout=60) as r: ok=r.read()==a
            except Exception: ok=False
            if ok: del todo[h,f]
        if todo: time.sleep(10)
    if todo: sys.exit(f'not on the web yet: {list(todo)}. Do not push library.json; run media.py push again in a few minutes')
    print(f'media is live ({len(new)} files)' if new else 'no new media')
def check(D):
    lib=load(D); w=where(lib); S={}
    for i in lib['items']:
        if i['k']!='reel': S[f"i/{i['id']}.jpg"]=i.get('b'); S[f"h/{i['id']}.jpg"]=i.get('hb'); S.update(zip(films(i),(i.get('f'),i.get('fh'))))
    lost=[f"{i['id']}: {f} has no repository" for i in lib['items'] for f in files(i) if f not in w]
    with cf.ThreadPoolExecutor(16) as ex: R=dict(zip(w,ex.map(lambda f:head(f'{WEB}{w[f]}/{f}'),w)))
    lost+=[f'{w[f]}/{f}: '+('not on the web' if n==-1 else 'no answer' if n==-2 else f'{n} bytes, the library says {S[f]}') for f,n in R.items() if n<=0 or S.get(f) and n!=S[f]]
    if lost: sys.exit('\n'.join(lost[:40]+[f'{len(lost)} problem(s)']))
    print(len(R),'media files are on the web, all as the library says')
def following(D,k):
    lib=load(D); first=not any(h.startswith(NAME[k]) for h in lib['homes']); a,b=(NAME[k]+'0' if first else lib['homes'][last(lib,k)]).rsplit('-',1); h=f'{a}-{int(b)+1}'; p=os.path.join(D,'library.json')
    if head(f'{WEB}{h}/README.md')<0 and '--force' not in sys.argv: sys.exit(f'{WEB}{h}/ does not answer yet: it needs a README.md, a .nojekyll file and GitHub Pages switched on (branch main)')
    with open(p,encoding='utf-8') as fh: s=fh.read()
    old='"homes":'+json.dumps(lib['homes'],separators=(',',':')); assert s.count(old)==1; s=s.replace(old,'"homes":'+json.dumps(lib['homes']+[h],separators=(',',':')))
    with open(p,'w',encoding='utf-8') as fh: fh.write(s)
    print('new',k,'pieces go to',h)
if __name__=='__main__':
    c,D=sys.argv[1],os.path.abspath(sys.argv[2]); following(D,sys.argv[3]) if c=='next' else {'open':opened,'push':push,'check':check}[c](D)
