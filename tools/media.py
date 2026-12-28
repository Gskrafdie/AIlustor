#!/usr/bin/env python3
"""The heavy files (h/ and i/ pictures, reel sound) live in their own public repositories next to this one:
AIlustor-posters-1, AIlustor-infographics-1, AIlustor-reels-1, then -2 and so on. library.json lists them in "homes"; an item's "q" says which one holds it.
A new or corrected piece starts here, in h/, i/ and m/, and the app plays it from here at once. Its entry has "to" instead of "q": the repository it is going to.
A chat that can push to the media repositories copies the files over from time to time with "collect"; "settle" then points the library there.
Nobody needs access to the media repositories to publish a piece.
  media.py settle DIR      at the start of an update: pieces that have arrived get their "q"; what moved more than 10 hours ago is removed from here. Then run finish.py
  media.py check DIR       every file the library names is in its place, at the right size
  media.py next DIR KIND   after the user has created the next repository (KIND: poster, info or reel): new pieces go there from now on
  media.py collect NAME    run inside an up-to-date clone of the media repository NAME, never here: copies over what is on its way there, and pushes it"""
import concurrent.futures as cf,datetime,hashlib,json,os,re,subprocess,sys,tempfile,time,urllib.request,urllib.error
NAME={'poster':'AIlustor-posters-','info':'AIlustor-infographics-','reel':'AIlustor-reels-'}; WEB='https://gskrafdie.github.io/'; FULL=800e6      # leaves room for corrections: GitHub allows 1000 MB a site
OWNER='Gskrafdie'; OK=re.compile(r'(h|i)/[pi]-[a-z0-9-]+\.jpg|m/[a-z]+-\d+\.mp3'); now=lambda:datetime.datetime.now(datetime.timezone.utc)
def load(D):
    with open(os.path.join(D,'library.json'),encoding='utf-8') as fh: return json.load(fh)
def save(D,lib):
    j=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'))
    with open(os.path.join(D,'library.json'),'w',encoding='utf-8') as fh: fh.write('{'+''.join(f'"{k}":{j(v)},' for k,v in lib.items() if k!='items')+'"items":[\n'+',\n'.join(j(x) for x in lib['items'])+'\n]}')
def files(i): return [f"m/{i['au']}.mp3"] if i['k']=='reel' else [f"i/{i['id']}.jpg"]+([f"h/{i['id']}.jpg"] if i.get('hb') else [])
def size(i): return i['d']*24e3 if i['k']=='reel' else i.get('b',0)+i.get('hb',0)
def own(i): return i['k']!='reel' or i['au']==i['id']          # some reels play the sound of another one
def where(lib):
    """each heavy file that has settled -> the name of the repository that holds it"""
    H=lib.get('homes') or []; w={}
    for i in lib['items']:
        if 'q' not in i: continue
        for f in files(i):
            if own(i) or f not in w: w[f]=H[i['q']]
    return w
def last(lib,k): return max((n for n,h in enumerate(lib['homes']) if h.startswith(NAME[k])),key=lambda n:int(lib['homes'][n].rsplit('-',1)[1]))
def assign(lib):
    """finish.py calls this: every piece that is still here gets the repository it is going to, the newest of its kind, as long as that has room"""
    if not lib.get('homes'): return
    used={}
    for i in lib['items']:
        n=i.get('q',i.get('to'))
        if n is not None and own(i): used[n]=used.get(n,0)+size(i)
    for k in NAME:
        n=last(lib,k); h=lib['homes'][n]; a,b=h.rsplit('-',1); link=f'{a}-{int(b)+1} (https://github.com/new?name={a}-{int(b)+1}&visibility=public)'; left=0
        for i in lib['items']:
            if i['k']!=k or 'q' in i or 'to' in i or not own(i): continue
            if used.get(n,0)+size(i)>FULL: left+=1; continue
            i['to']=n; used[n]=used.get(n,0)+size(i)
        if left: print(f'NOTE {h} is full. {left} piece(s) work, but stay in the main repository until the user has created the public repository {link}: then media.py next')
        elif used.get(n,0)>FULL*.9: print(f'NOTE {h} holds {used[n]/1e6:.0f} of {FULL/1e6:.0f} MB: tell the user that the next one will be needed soon, {link}')
    by={i['id']:i for i in lib['items']}
    for i in lib['items']:                                     # a shared sound has one place only: the place of the reel it belongs to
        if not own(i) and i['au'] in by:
            for x in('q','to'): i.pop(x,None); x in by[i['au']] and i.update({x:by[i['au']][x]})
def git(d,*a,**k): return subprocess.run(['git','-C',d,*a],check=k.pop('check',True),capture_output=True,text=True,**k).stdout.strip()
def get(u):
    for n in range(3):
        try:
            with urllib.request.urlopen(f'{u}?{int(time.time())}',timeout=90) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code==404: return None
        except Exception: pass
        time.sleep(2*n+1)
def head(u,tries=3):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,method='HEAD'),timeout=30) as r: return int(r.headers.get('Content-Length') or 0)
        except urllib.error.HTTPError as e:
            if e.code==404: return -1
        except Exception: pass
        time.sleep(2*n+1)
    return -2
def rd(p):
    with open(p,'rb') as fh: return fh.read()
def settle(D):
    lib=load(D); P=os.path.join(D,'tools/sync.json'); S=json.loads(rd(P)); moved=S.setdefault('moved',{}); wait=S.setdefault('waiting',{}); t=now(); T=t.strftime('%Y-%m-%dT%H:%M:%SZ'); old=lambda s,h:t-datetime.datetime.strptime(s+'+0000','%Y-%m-%dT%H:%M:%SZ%z')>datetime.timedelta(hours=h)
    there=[]; still=[]
    for i in lib['items']:
        if 'to' not in i or not own(i): continue
        fs=files(i)
        if all(os.path.exists(f'{D}/{f}') and get(f"{WEB}{lib['homes'][i['to']]}/{f}")==rd(f'{D}/{f}') for f in fs):      # the very same file, on the web
            n=i['to']
            for x in lib['items']:
                if x is i or x.get('au')==i['id']: x['q']=n; x.pop('to',None)
            moved.update({f:T for f in fs}); wait.pop(i['id'],None); there.append(i['id'])
        else:
            still.append(i['id'])
            if old(wait.setdefault(i['id'],T),72): print(f"NOTE {i['id']} works, but {lib['homes'][i['to']]} has not collected it for days: run media.py collect in a clone of it, from a chat that can push there")
    w=where(lib); gone=0
    for f,s in list(moved.items()):
        if f not in w: del moved[f]                             # corrected again since, so it is here once more
        elif old(s,10):                                        # open pages have long been refreshed
            if os.path.exists(f'{D}/{f}'): os.remove(f'{D}/{f}'); gone+=1
            del moved[f]
    for x in set(wait)-{i['id'] for i in lib['items'] if 'to' in i}: del wait[x]
    for x in('moved','waiting'):
        if not S[x]: del S[x]
    with open(P,'w',encoding='utf-8') as fh: json.dump(S,fh,ensure_ascii=False,indent=1,sort_keys=True)
    if there: save(D,lib)
    print(f'{len(there)} settled {there}, {len(still)} on their way {still}, {gone} file(s) removed from here'+('. Now run finish.py' if there or gone else ''))
def check(D):
    lib=load(D); w=where(lib); S={}; H=lib.get('homes') or []
    for i in lib['items']:
        if i['k']!='reel': S[f"i/{i['id']}.jpg"]=i.get('b'); S[f"h/{i['id']}.jpg"]=i.get('hb')
    lost=[f"{i['id']}: no such repository" for i in lib['items'] if 'q' in i and 'to' in i or not 0<=i.get('q',i.get('to',0))<max(len(H),1)]; here=sorted({f for i in lib['items'] for f in files(i) if 'q' not in i})
    lost+=[f'{f}: two places' for f in here if f in w]
    with cf.ThreadPoolExecutor(16) as ex: R=dict(zip(w,ex.map(lambda f:head(f'{WEB}{w[f]}/{f}'),w)))
    for f in here: R[f]=os.path.getsize(f'{D}/{f}') if os.path.exists(f'{D}/{f}') else -1
    lost+=[f'{w.get(f,"main")}/{f}: '+('not there' if n==-1 else 'no answer' if n==-2 else f'{n} bytes, the library says {S[f]}') for f,n in R.items() if n<=0 or S.get(f) and n!=S[f]]
    if lost: sys.exit('\n'.join(lost[:40]+[f'{len(lost)} problem(s)']))
    print(f'{len(w)} media files are on the web and {len(here)} still here, all as the library says')
def following(D,k):
    lib=load(D); a,b=lib['homes'][last(lib,k)].rsplit('-',1); h=f'{a}-{int(b)+1}'
    if head(f'{WEB}{h}/README.md')<0 and '--force' not in sys.argv: sys.exit(f'{WEB}{h}/ does not answer yet: it needs a README.md, a .nojekyll file and GitHub Pages switched on (branch main)')
    lib['homes'].append(h); save(D,lib); print('new',k,'pieces go to',h,'- now run finish.py')
def collect(h):
    """inside the media repository h: fetch the files of the pieces that are on their way here. Only ever adds or replaces"""
    ref=os.environ.get('MAIN_REF') or 'main'; br=git('.','rev-parse','--abbrev-ref','HEAD'); base=os.environ.get('MAIN_URL') or f'https://github.com/{OWNER}/AIlustor'
    with tempfile.TemporaryDirectory() as M:
        subprocess.run(['git','clone','-q','--depth','1','--filter=blob:none','--no-checkout','-b',ref,base,M],check=True); lib=json.loads(git(M,'show','HEAD:library.json')); want={}
        for i in lib['items']:
            if 'to' in i and lib['homes'][i['to']]==h:
                for f in files(i): want[f]=1
        bad=[f for f in want if not OK.fullmatch(f)]; assert not bad,bad
        have=lambda d,f:git(d,'rev-parse','-q','--verify',f'HEAD:{f}',check=False); got=[]
        for f in want:
            a=have(M,f)
            if not a: print('not in the main repository:',f); continue
            if a==have('.',f): continue
            b=subprocess.run(['git','-C',M,'show',f'HEAD:{f}'],check=True,capture_output=True).stdout; o=subprocess.run(['git','hash-object','-w','--stdin'],input=b,check=True,capture_output=True).stdout.decode().strip(); assert o==a,f
            git('.','update-index','--add','--cacheinfo',f'100644,{o},{f}'); got.append(f)
    me=('-c','user.name=AIlustor','-c','user.email=Gskrafdie@users.noreply.github.com')
    if got: git('.',*me,'commit','-qm',f'Collect {len(got)} file(s) from the library')
    if git('.','rev-list',f'origin/{br}..HEAD'): git('.','push','-q','origin',f'HEAD:{br}')
    print(f'{len(want)} on their way here, {len(got)} collected {got}')
if __name__=='__main__':
    c=sys.argv[1]
    if c=='next': following(os.path.abspath(sys.argv[2]),sys.argv[3])
    elif c in('open','push'): print(f'"media.py {c}" is no longer needed: add.py writes everything here, and the media repositories get it later')
    else: {'settle':lambda a:settle(os.path.abspath(a)),'check':lambda a:check(os.path.abspath(a)),'collect':collect}[c](sys.argv[2])
