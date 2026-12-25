#!/usr/bin/env python3
"""Turn boards from the two Design canvases into library pieces.
  boards.py setup                       once per workspace: fonts, the page runtime and the painting upscaler, into ~/.cache/ailustor
  boards.py scan  SITE KIND FOLDER      KIND is poster or info. Lists the downloaded board files that are new or changed
  boards.py make  SITE KIND INBOX       INBOX holds <Name>.dc.html for each new or changed board, canvas.json, _blob/<id> pictures
                                        and captions/<Name>.md. Draws each from its own code at 4320 x 5400 (23 megapixels) and writes INBOX/spec.json for add.py.
                                        A poster's painting is first upscaled into INBOX/_hd/<id> (about 7 minutes each); a better one put there is used as it is
  boards.py record SITE KIND INBOX VERSION [Name ...]   after add.py: remembers what was added; names after VERSION have a stand-in caption
"""
import functools,glob,hashlib,html,http.server,json,os,re,subprocess,sys,threading
C=os.path.expanduser('~/.cache/ailustor'); NM=C+'/node_modules'
PK=['@fontsource/amiri@5.3.1','@fontsource/amiri-quran@5.3.1','@fontsource/cormorant-garamond@5.3.1','@fontsource/inter@5.3.2','@fontsource/manrope@5.3.2','@fontsource/noto-naskh-arabic@5.3.1','@fontsource/oswald@5.3.1','@fontsource/readex-pro@5.3.1','@fontsource-variable/playfair-display@5.3.1','react@18.3.1','react-dom@18.3.1']
FONTS={'@fontsource/amiri':['400','700'],'@fontsource/amiri-quran':['400'],'@fontsource/manrope':['400','500','600','700','800'],'@fontsource/cormorant-garamond':['400','500','600','700','400-italic','500-italic','600-italic','700-italic'],'@fontsource-variable/playfair-display':['wght','wght-italic'],'@fontsource/readex-pro':['200','300','400','500','600','700'],'@fontsource/oswald':['400','500','600','700'],'@fontsource/inter':['400','500','600','700','800'],'@fontsource/noto-naskh-arabic':['400','500','600','700']}
CAT={'SCIENCE':'science','PATTERNS':'patterns','SUNNAH':'sunnah','ADAB':'sunnah','ṢALĀH':'sunnah','JUMUʿAH':'sunnah','DUʿĀʾ':'dua','DHIKR':'dua','HISTORY':'studies','ISLAMIC STUDIES':'studies','CALENDAR':'studies','MORALE':'morale','RAMADAN':'ramadan'}
slug=lambda n:re.sub(r'[^a-z0-9]+','-',re.sub(r'(?<=[a-z])(?=[A-Z])','-',n).lower()).strip('-')
sha=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
def sync(D): 
    f=D+'/tools/sync.json'; return json.load(open(f,encoding='utf-8')) if os.path.exists(f) else {'boards':{'poster':{'version':'','files':{}},'info':{'version':'','files':{}}},'stand_in_captions':[]}
def save(D,s): json.dump(s,open(D+'/tools/sync.json','w',encoding='utf-8'),ensure_ascii=False,indent=1,sort_keys=True)
def foot(ls):
    o=[]
    for x in reversed(ls):
        if x.startswith('@algo'): continue
        if x==x.upper() and re.search(r'[A-Z]',x) and not re.fullmatch(r'[A-Z ]{1,14}',x): o.insert(0,x)
        else: break
        if len(o)==3: break
    return re.sub(r',\s*·\s*|\s*·\s*(?=\d+:\d)',', ',' · '.join(o))
def fill(f):
    """a board's colours are properties, normally filled in by the canvas; put the board's own defaults in place"""
    h=open(f,encoding='utf-8').read(); m=re.search(r"data-props='([^']*)'",h); P={k:v['default'] for k,v in json.loads(html.unescape(m[1])).items() if isinstance(v,dict) and 'default' in v} if m else {}
    i=h.find('<script type="text/x-dc"'); b,t=(h[:i],h[i:]) if i>0 else (h,''); b=re.sub(r'\{\{\s*(\w+)\s*\}\}',lambda x:str(P[x[1]]) if x[1] in P else x[0],b)
    left=set(re.findall(r'\{\{.*?\}\}',b))
    return None if left else b+t
# boards that repeat a part from a list (sc-for) keep the list in their own script: fill them in here, as the canvas does
EXPAND=r"""()=>{const s=document.querySelector('script[type="text/x-dc"]'),d=JSON.parse(s.dataset.props||'{}'),P={};for(const k in d)if(d[k]&&typeof d[k]==='object'&&'default' in d[k])P[k]=d[k].default;
  class DCLogic{constructor(p){this.props=p;this.state={}}setState(){}}
  const C=new Function('DCLogic',s.textContent+';return Component')(DCLogic),V={...P,...new C(P).renderVals()};
  const get=(e,o)=>e.trim().split('.').reduce((a,k)=>a?.[k],o),css=o=>Object.entries(o).map(([k,v])=>k.replace(/[A-Z]/g,c=>'-'+c.toLowerCase())+':'+(typeof v==='number'&&!/opacity|weight|height|flex|index|order/i.test(k)?v+'px':v)).join(';');
  const put=(t,o)=>{const m=/^\{\{([^}]*)\}\}$/.exec(t.trim());if(m){const v=get(m[1],o);if(v&&typeof v==='object')return css(v)}return t.replace(/\{\{([^}]*)\}\}/g,(_,e)=>get(e,o)??'')};
  const walk=(n,o)=>{if(n.nodeType===3){if(n.data.includes('{{'))n.data=put(n.data,o);return}if(n.nodeType!==1||n.tagName==='SCRIPT')return;const t=n.tagName.toLowerCase();
    if(t==='sc-for'){const l=get(n.getAttribute('list').replace(/[{}]/g,''),o)||[],as=n.getAttribute('as')||'item',f=document.createDocumentFragment();l.forEach((x,i)=>{for(const c of n.childNodes){const k=c.cloneNode(true),w=document.createDocumentFragment();w.append(k);for(const z of[...w.childNodes])walk(z,{...o,[as]:x,$index:i});f.append(w)}});n.replaceWith(f);return}
    if(t==='sc-if'){const on=get((n.getAttribute('value')||n.getAttribute('test')||'').replace(/[{}]/g,''),o);for(const c of[...n.childNodes])walk(c,o);n.replaceWith(...(on?n.childNodes:[]));return}
    for(const a of[...n.attributes])if(a.value.includes('{{'))n.setAttribute(a.name,put(a.value,o));for(const c of[...n.childNodes])walk(c,o)};
  walk(document.body,V)}"""
def draw(box,names):
    from playwright.sync_api import sync_playwright
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(s,*a): pass
        def end_headers(s): s.send_header('Access-Control-Allow-Origin','*'); super().end_headers()
    up=lambda d:http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=d)); a,b=up(box),up(NM)
    for s in (a,b): threading.Thread(target=s.serve_forever,daemon=True).start()
    css='\n'.join(open(f'{NM}/{p}/{w}.css',encoding='utf-8').read().replace('url(./files/',f'url(http://127.0.0.1:{b.server_port}/{p}/files/').replace('Display Variable','Display') for p,ws in FONTS.items() for w in ws).replace('font-display: swap','font-display: block')
    out={}; bad=[]
    with sync_playwright() as p:
        br=p.chromium.launch(args=['--font-render-hinting=none','--force-color-profile=srgb']); c=br.new_context(viewport={'width':2160,'height':2700},device_scale_factor=2)
        def rt(r):
            u=r.request.url; o={'Access-Control-Allow-Origin':'*'}
            if 'fonts.googleapis' in u: return r.fulfill(status=200,content_type='text/css',body=css,headers=o)
            if 'react-dom' in u: return r.fulfill(path=NM+'/react-dom/umd/react-dom.production.min.js',content_type='text/javascript',headers=o)
            if '/react@' in u: return r.fulfill(path=NM+'/react/umd/react.production.min.js',content_type='text/javascript',headers=o)
            if '/_blob/' in u:
                f=box+'/_blob/'+u.split('/')[-1].split('?')[0]; f=f.replace('/_blob/','/_hd/') if os.path.exists(f.replace('/_blob/','/_hd/')) else f
                if os.path.exists(f): return r.fulfill(path=f,content_type='image/jpeg')
                bad.append('missing picture '+f); return r.abort()
            return r.continue_() if u.startswith('http://127.0.0.1') else r.abort()
        c.route('**/*',rt)
        for n in names:
            h=fill(f'{box}/{n}.dc.html'); lists=h is None
            if lists: h=re.sub(r'<script src="[^"]*support\.js"></script>','',open(f'{box}/{n}.dc.html',encoding='utf-8').read())
            open(f'{box}/_draw.html','w',encoding='utf-8').write(h); g=c.new_page(); er=[]; g.on('requestfailed',lambda r:er.append('not loaded '+r.url) if r.resource_type=='font' else 0); g.on('pageerror',lambda e:er.append(str(e)[:120])); g.goto(f'http://127.0.0.1:{a.server_port}/_draw.html')
            if lists: g.evaluate(EXPAND)
            g.wait_for_selector('[data-scale2x]',timeout=15000); g.evaluate('document.fonts.ready.then(()=>Promise.all([...document.images].map(i=>i.decode().catch(()=>0))))'); g.wait_for_timeout(200)
            t=g.evaluate("document.querySelector('[data-scale2x]').innerText"); q=g.evaluate("(()=>{const r=document.querySelector('[data-scale2x]').getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()")
            miss=g.evaluate("""()=>{const have=new Set([...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family.replace(/["']/g,''))),own=new Set([...document.fonts].map(f=>f.family.replace(/["']/g,''))),bad=new Set();
              for(const e of document.querySelectorAll('[data-scale2x] *')){if(/SCRIPT|STYLE/.test(e.tagName)||![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))continue;const f=getComputedStyle(e).fontFamily.split(',')[0].replace(/["']/g,'').trim();if(!own.has(f)||!have.has(f))bad.add(f)}return [...bad]}""")
            if miss: er.append(f'fonts missing: {miss}')
            if er or '{{' in t or q[2:]!=[2160,2700]: bad.append(f'{n}: {er} {q}')
            g.screenshot(path=f'{box}/{n}.png',clip={'x':q[0],'y':q[1],'width':2160,'height':2700}); out[n]=[x.strip() for x in t.split('\n') if x.strip()]; g.close()
        br.close()
    if bad: sys.exit('stopped: '+'; '.join(bad))
    return out
cmd=sys.argv[1]
if cmd=='setup':
    os.makedirs(C,exist_ok=True); subprocess.run(['npm','i','--silent','--no-audit','--no-fund','--ignore-scripts','--prefix',C,*PK],check=True)
    subprocess.run([sys.executable,'-m','pip','install','-q','--break-system-packages','ncnn'],check=True); W=C+'/wheel'
    if not glob.glob(C+'/model/*x4plus.bin'):                  # the painting model travels inside this package; only the model is used
        import zipfile; subprocess.run([sys.executable,'-m','pip','download','-q','--no-deps','--only-binary=:all:','--python-version','312','--platform','manylinux1_x86_64','--platform','manylinux2014_x86_64','-d',W,'realesrgan-ncnn-py==2.0.0'],check=True); os.makedirs(C+'/model',exist_ok=True)
        with zipfile.ZipFile(glob.glob(W+'/*.whl')[0]) as z:
            for f in z.namelist():
                if re.search(r'x4plus\.(param|bin)$',f): open(C+'/model/'+os.path.basename(f),'wb').write(z.read(f))
    print('ready')
    sys.exit()
D,K,B=[os.path.abspath(sys.argv[2]),sys.argv[3],os.path.abspath(sys.argv[4])]; S=sync(D); F=S['boards'][K]['files']
if cmd=='scan':
    known=set(F.values()); n=0
    for f in sorted(glob.glob(B+'/**/*.html',recursive=True)):
        h=sha(f); n+=1
        if h not in known: print('NEW OR CHANGED',h[:12],f)
    print(n,'files checked; match each sha to its name in the read_file summary')
elif cmd=='make':
    cv=json.load(open(B+'/canvas.json',encoding='utf-8'))['boards']; lib={i['id']:i for i in json.load(open(D+'/library.json',encoding='utf-8'))['items']}; more=json.load(open(D+'/more.json',encoding='utf-8'))
    names=[n for n in sorted(os.path.basename(f)[:-8] for f in glob.glob(B+'/*.dc.html')) if n+'.dc.html' in cv]
    skip=[n for n in names if re.search(r'\b(temp|draft|trial|test|withdrawn|old)\b',cv[n+'.dc.html'].get('title',''),re.I)]; names=[n for n in names if n not in skip]
    if skip: print('NOTE left out, marked as drafts:',skip)
    if K=='poster':
        from PIL import Image
        for f in sorted({f for n in names for f in re.findall(r'/_blob/([\w-]+)',open(f'{B}/{n}.dc.html',encoding='utf-8').read())}):
            a,b=f'{B}/_blob/{f}',f'{B}/_hd/{f}'
            if os.path.exists(b) or not os.path.exists(a) or Image.open(a).width>=4320: continue
            os.makedirs(B+'/_hd',exist_ok=True); print('upscaling painting',f,flush=True); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from upscale import upscale; upscale(a,b+'.jpg'); os.rename(b+'.jpg',b)
    T=draw(B,names); names=[n for n in names if n in T]; spec=[]
    for n in names:
        ls=T[n]; i=('p-' if K=='poster' else 'i-')+slug(n); old=lib.get(i,{}); p=cv[n+'.dc.html']['title'].split(' · '); f=f'{B}/captions/{n}.md'
        cap=open(f,encoding='utf-8').read().strip() if os.path.exists(f) else more.get(i,{}).get('cap','')
        if not cap: print('NEEDS A CAPTION',n)
        e=dict(kind=K,id=slug(n),title=old.get('t') or p[0],ref=old.get('ref') or ' · '.join(p[1:]),src=foot(ls),image=f'{B}/{n}.png',caption=cap,text=' '.join(ls)[:1600])
        if K=='info':
            lab=next((x.split('·')[0].strip() for x in ls[:4] if x.split('·')[0].strip() in CAT),ls[0]); e['cat']=old.get('c') or CAT.get(lab) or 'studies'
            if lab not in CAT: print('NOTE new topic label',lab,'on',n,': check its cat in spec.json')
        new=re.sub(r'\s*\(.*?\)$','',p[0])
        if old and slug(new)!=slug(old['t']): print(f"NOTE {n}: the canvas calls it \"{p[0]}\", the library \"{old['t']}\". Use the canvas title if the board's own heading changed")
        spec.append(e); print(n,'|',e['title'],'|',e['ref'],'|',e.get('cat',''),'|',e['src'][:150])
    json.dump(spec,open(B+'/spec.json','w',encoding='utf-8'),ensure_ascii=False,indent=1); print(len(spec),'in spec.json; look at every PNG before adding')
elif cmd=='record':
    done={x['id'] for x in json.load(open(B+'/spec.json',encoding='utf-8'))}; pre='p-' if K=='poster' else 'i-'; st=set(S['stand_in_captions'])
    for f in glob.glob(B+'/*.dc.html'):
        n=os.path.basename(f)[:-8]
        if slug(n) in done: F[n]=sha(f)
        if os.path.exists(f'{B}/captions/{n}.md'): st.discard(pre+slug(n))
    st|={pre+slug(n) for n in sys.argv[6:]}; S['stand_in_captions']=sorted(st); S['boards'][K]['version']=sys.argv[5]; save(D,S); print(len(F),'boards on record')
