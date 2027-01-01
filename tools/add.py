#!/usr/bin/env python3
"""Add finished pieces to the AIlustor library.
  add.py DIR SPEC.json
DIR holds the live copies of library.json, more.json, f/fonts.css, and, when they exist, the reel bundles
(r/<series>-<ep//10>.json) and the newest thumbnail sheet (t/<n>.webp) that SKILL.md says to fetch.
Writes the changed files into DIR and prints the list to publish. Nothing is uploaded from here.
Pictures (h/, i/), reel sound and the films of daily cards go into the media repositories beside DIR: run "media.py open DIR" first and "media.py push DIR" after (see media.py)."""
import base64,colorsys,datetime,hashlib,html,io,json,os,re,subprocess,sys,threading,http.server,functools
from PIL import Image
D=os.path.abspath(sys.argv[1])+'/'; W,H=600,750
def rd(p):
    with open(p,encoding='utf-8') as f: return f.read()
def wr(p,b):
    with open(p,'wb') as f: f.write(b if isinstance(b,bytes) else b.encode('utf-8'))
spec=json.loads(rd(sys.argv[2]))
SER={'qp':('Qur’an patterns',.168),'ramadan':('100 days till Ramadan',.15),'rooted':('Rooted',.14)}
CATS={'science','studies','patterns','morale','dua','sunnah','ramadan'}
LANES={'dhikr','reminder','dua'}      # a daily card: kind "card", n (its number in the series), day (2027-01-01), lane, title, ref, src, text, caption, image (3:4, 4320 x 5760), film (2160 x 2880, H.264 with its sound), colour (the card's own accent, such as #17595b: flat colours average to mud)
KNOWN={'2b0c24d310':'../m/dawn.jpg','49f27ee23b':'../m/sky.jpg'}            # the shared backgrounds, already in the library at 2x
lib=json.loads(rd(D+'library.json')); more=json.loads(rd(D+'more.json')); L=lib['items']; by={i['id']:i for i in L}; out=[]; warn=[]; at={}
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import media
def heavy(i,k,f):
    """where a picture or a sound is written: the media repository of its piece, or DIR itself in a copy that has none"""
    if not lib.get('homes'): return D+f
    q=at.setdefault(i,by[i]['q'] if i in by and 'q' in by[i] else media.place(lib,k)); d=media.folder(D,lib['homes'][q])
    if not os.path.isdir(d): sys.exit(f'{d} is not here: run media.py open first')
    os.makedirs(os.path.dirname(f'{d}/{f}'),exist_ok=True); return f'{d}/{f}'
for d in 'imrtf': os.makedirs(D+d,exist_ok=True)
def film(src,i):
    """the moving card: the full one as it is, and a 1080 x 1440 one that any phone plays smoothly"""
    j=json.loads(subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',src],check=True,capture_output=True,text=True).stdout); s={x['codec_type']:x for x in j['streams']}; vid=s.get('video',{})
    if (vid.get('codec_name'),vid.get('pix_fmt'),vid.get('width'),vid.get('height'))!=('h264','yuv420p',2160,2880) or s.get('audio',{}).get('codec_name')!='aac': sys.exit(f'{i}: the film must be H.264 yuv420p, 2160 x 2880, with AAC sound')
    hd,sd=heavy(i,'card',f'm/{i}-hd.mp4'),heavy(i,'card',f'm/{i}.mp4')
    subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-c','copy','-movflags','+faststart',hd],check=True)
    subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-vf','scale=1080:1440:flags=lanczos','-c:v','libx264','-profile:v','high','-level','4.0','-crf','18','-preset','slow','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',sd],check=True)
    out.extend([f'm/{i}-hd.mp4',f'm/{i}.mp4']); return round(float(j['format']['duration']),2),os.path.getsize(sd),os.path.getsize(hd)
def tint(im):
    z=im.convert('RGB').resize((48,60),Image.BOX).tobytes(); px=[z[k:k+3] for k in range(0,len(z),3)]; a=[0,0,0]; w=0
    for p in px:
        p=[v/255 for v in p]; mx,mn=max(p),min(p); k=((mx-mn)/(mx+1e-6))**1.5*mx+1e-4; w+=k
        for c in range(3): a[c]+=p[c]*k
    return calm([v/w for v in a])
def calm(rgb):                                                   # the page behind a piece takes this colour: never too bright, too dark or too strong
    h,l,s=colorsys.rgb_to_hls(*rgb); return '#%02x%02x%02x'%tuple(round(v*255) for v in colorsys.hls_to_rgb(h,min(max(l,.30),.42),min(max(s,.22),.55)))
def slim(p,i):
    """a full reel page -> a light one that shares the library's fonts and backgrounds, and takes its clock from the player"""
    h=rd(p['html']); css=rd(D+'f/fonts.css') if os.path.exists(D+'f/fonts.css') else ''
    norm=lambda b:tuple((re.search(k+r'\s*:\s*([^;}]+)',b) or [0,''])[1].replace('"',"'").replace(' ','').strip("'").upper() for k in('font-family','font-style','font-weight','unicode-range'))
    have={norm(b) for b in re.findall(r'@font-face\s*\{.*?\}',css,re.S)}; add=[]
    for b in re.findall(r'@font-face\s*\{.*?\}',h,re.S):
        if norm(b) in have: continue
        have.add(norm(b)); m=re.search(r'base64,([A-Za-z0-9+/=]+)',b)
        if not m: continue
        n=1+max([int(x) for x in re.findall(r'url\((\d+)\.woff2\)',css+''.join(add))] or [-1]); wr(D+f'f/{n:02d}.woff2',base64.b64decode(m[1])); out.append(f'f/{n:02d}.woff2'); add.append(re.sub(r'url\([^)]*\)',f'url({n:02d}.woff2)',re.sub(r'\s+',' ',b)))
    if add: wr(D+'f/fonts.css',css+'\n'+'\n'.join(add)); out.append('f/fonts.css')
    h=re.sub(r'@font-face\s*\{.*?\}\s*','',h,flags=re.S); n=[0]
    m=re.search(r'data:audio/[a-z0-9.+-]+;base64,([A-Za-z0-9+/=]+)',h)
    if p.get('mp3'):
        with open(p['mp3'],'rb') as f: b=f.read()
    elif m: b=base64.b64decode(m[1])
    else: sys.exit(f"{i}: no sound found; give \"mp3\"")
    if not(b[:3]==b'ID3' or b[0]==255 and b[1]>=224): sys.exit(f'{i}: the sound must be an MP3 (convert with ffmpeg -b:a 192k)')
    wr(heavy(i,'reel',f'm/{i}.mp3'),b); out.append(f'm/{i}.mp3'); h=re.sub(r'new Audio\((["\'])data:audio/[^"\']*\1\)','new Audio()',h); h=re.sub(r'data:audio/[a-z0-9.+-]+;base64,[A-Za-z0-9+/=]+','',h)
    def img(m):
        b=base64.b64decode(m[2]); k=hashlib.sha1(b).hexdigest()[:10]
        if k in KNOWN: return KNOWN[k]
        n[0]+=1; f=f'm/{i}-{n[0]}.'+{'jpeg':'jpg'}.get(m[1],m[1]); wr(D+f,b); out.append(f); return '../'+f
    h=re.sub(r'data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=]+)',img,h)
    h=re.sub(r"ui\.addEventListener\('click', ?play\);",'',h); h=re.sub(r"addEventListener\('keydown'[^\n]*\n",'\n',h)
    if 'renderAt' not in h or not re.search(r'const DURATION\s*=\s*[\d.]+',h): sys.exit(f'{i}: not a renderAt(t) reel page with a DURATION')
    pre='''<script>/* sharp canvases: draw at the screen's own resolution */
for(const c of document.querySelectorAll('canvas[width="1080"]')){const k=Math.min(2,Math.max(1,Math.min(innerWidth/1080,innerHeight/1920)*devicePixelRatio));c.style.width='1080px';c.style.height='1920px';c.width=1080*k;c.height=1920*k;c.getContext('2d').scale(k,k)}</script>
'''
    post='''<script>/* the library player drives the clock */
addEventListener('message',e=>{const m=e.data||{};if(typeof m.t==='number')renderAt(Math.min(m.t,DURATION));if(m.x&&e.source===parent){const s=document.createElement('script');s.src='../x.js';document.head.append(s)}});
Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,4000))]).then(()=>{renderAt(.01);parent.postMessage({reel:document.documentElement.dataset.id,d:DURATION},'*')});</script>
'''
    j=h.rfind('<script'); h=h[:j]+pre+h[j:]; h=h.replace('</body>',post+'</body>').replace('<style>','<link rel="stylesheet" href="../f/fonts.css">\n<style>#ui{display:none!important}',1); h=re.sub(r'<html[^>]*>',f'<html lang="en" data-id="{i}">',h,count=1)
    b=h[h.find('<body'):h.rfind('<script>/* sharp')]; b=re.sub(r'<svg[\s\S]*?</svg>','',b); b=re.sub(r'<br\s*/?>',' ',b); b=re.sub(r'</?(span|i|b|em|strong)\b[^>]*>','',b); t=[re.sub(r'\s+',' ',x).strip() for x in html.unescape(re.sub(r'<[^>]+>','\n',b)).split('\n')]
    return h,float(re.search(r'const DURATION\s*=\s*([\d.]+)',h)[1]),' '.join(dict.fromkeys(x for x in t if x and not x.startswith(('Tap to play','Space ='))))[:1600]
def cover(i,s,full):
    """the hook as it stands just before it leaves, cut 4:5 for the thumbnail; also checks the page runs clean"""
    from playwright.sync_api import sync_playwright
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(s,*a): pass
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D)); threading.Thread(target=srv.serve_forever,daemon=True).start()
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--force-color-profile=srgb']); g=b.new_context(viewport={'width':540,'height':960},device_scale_factor=2).new_page(); er=[]
        g.on('pageerror',lambda e:er.append(str(e)[:160])); g.on('response',lambda r:er.append(r.url) if r.status>=400 and 'favicon' not in r.url and not re.search(r'/m/(sky|dawn)\.jpg|/f/',r.url) else 0)
        g.goto(f'http://127.0.0.1:{srv.server_port}/r/_.html'); g.evaluate('document.fonts.ready'); g.wait_for_timeout(700)
        g.goto('file://'+full); g.add_style_tag(content='#ui{display:none!important}'); g.evaluate('document.fonts.ready.then(()=>Promise.all([...document.images].map(i=>i.decode().catch(()=>0))))'); g.wait_for_timeout(300)   # the full page has its fonts inside, so the thumbnail is set in the right type
        t=g.evaluate("(()=>{const a=[...document.querySelectorAll('.a[data-out]')].map(e=>+e.dataset.out).filter(Number.isFinite);return a.length?Math.min(...a)-.35:1.5})()"); g.evaluate(f'renderAt({t})'); g.wait_for_timeout(150); im=Image.open(io.BytesIO(g.screenshot())).convert('RGB')
        odd=g.evaluate("[...document.querySelectorAll('#stage *')].filter(e=>getComputedStyle(e).display!=='none'&&!e.closest('.a')&&!e.querySelector('.a')&&!e.matches('canvas,img,#glow,#shade')).map(e=>e.tagName+'#'+e.id+'.'+e.className).slice(0,5)"); b.close(); srv.shutdown()
    if er: sys.exit(f'{i}: the page has errors: {er[:3]}')
    if odd: warn.append(f'{i}: these layers are not .a, canvas, img, #glow or #shade, so MP4 export would miss them: {odd}')
    w,h=im.size; cw=.874*w; y=SER[s][1]*h; return im.crop((round((w-cw)/2),round(y),round((w+cw)/2),round(y+cw*1.25))),round(t,2)
tiles=[]
for p in spec:
    k=p['kind']; i=f"{p['series']}-{int(p['ep'])}" if k=='reel' else f"c-{int(p['n'])}" if k=='card' else ('p-' if k=='poster' else 'i-')+re.sub(r'[^a-z0-9]+','-',p['id'].lower()).strip('-'); was=by.get(i)
    if was:                                                    # a changed piece: whatever the spec leaves out stays as it was
        q=dict(title=was['t'],src=was.get('src',''),ref=was.get('ref',''),cat=was.get('c',''),caption=more.get(i,{}).get('cap',''),text=more.get(i,{}).get('x',''))
        if p.get('src') and p['src']!=q['src'] and p.get('caption',q['caption'])==q['caption']: warn.append(f"{i}: its sources changed but its caption did not, check the caption. Sources were {q['src']}, now {p['src']}")
        p={**q,**{a:b for a,b in p.items() if b not in('',None)}}
    t=p['title'].replace("'",'’')
    if k=='reel':
        s,n=p['series'],int(p['ep']); assert s in SER,s
        h,d,x=slim(p,i)
        tmp_html=D+'r/_.html'
        try:
            with open(tmp_html,'w',encoding='utf-8') as fh: fh.write(h)
            im,c=cover(i,s,os.path.abspath(p['html']))
        finally:
            if os.path.exists(tmp_html): os.remove(tmp_html)
        f=f'r/{s}-{n//10}.json'
        if os.path.exists(D+f):
            with open(D+f,encoding='utf-8') as fh: B=json.load(fh)
        else: B={}
        if not B and any(q['k']=='reel' and q['s']==s and q['n']//10==n//10 and q['id']!=i for q in L): sys.exit(f'fetch {f} from the artifact first, or its other episodes would be lost')
        B[i]=h
        with open(D+f,'w',encoding='utf-8') as fh: fh.write('{\n'+',\n'.join(json.dumps(a)+':'+json.dumps(b,ensure_ascii=False) for a,b in B.items())+'\n}')
        out.append(f)
        it=dict(id=i,k=k,s=s,n=n,t=t,d=d,au=i,src=p.get('src',''),a=tint(im),p=c)
    else:
        assert k in('poster','info','card'),k; tall=5760 if k=='card' else 5400; q_=95 if k=='card' else 90      # flat colour and thin type show JPEG marks sooner than paint does
        if k=='card':                                           # checked before anything is written
            for x in('image','film','ref'):
                if not p.get(x): sys.exit(f'{i}: a card needs its {x}'+(' again: picture and film are replaced together' if was and x!='ref' else ''))
        im=Image.open(p['image']).convert('RGB')
        if abs(im.width/im.height-4320/tall)>.004: sys.exit(f"{i}: the image must be {'3:4' if k=='card' else '4:5'}, this is {im.size}")
        if im.width<4320: warn.append(f'{i}: only {im.width}px wide, so it has no full-resolution version for zooming; draw it at 4320 x {tall}')
        hb=0; hf=heavy(i,k,f'h/{i}.jpg')
        if im.width>=4320:                                     # the version for zooming in and for downloads
            os.makedirs(os.path.dirname(hf),exist_ok=True); (im if im.size==(4320,tall) else im.resize((4320,tall),Image.LANCZOS)).save(hf,quality=q_,subsampling=0,progressive=True,optimize=True); hb=os.path.getsize(hf); out.append(f'h/{i}.jpg')
        elif os.path.exists(hf): os.remove(hf)                 # never leave the old picture behind a corrected one
        if im.size!=(2160,tall//2): im=im.resize((2160,tall//2),Image.LANCZOS)
        wf=heavy(i,k,f'i/{i}.jpg'); im.save(wf,quality=q_,subsampling=0,progressive=True,optimize=True); out.append(f'i/{i}.jpg')
        old=by.get(i); it=dict(id=i,k=k,n=old['n'] if old else 1+max([q['n'] for q in L if q['k']==k] or [0]),t=t,ref=p.get('ref',''),src=p.get('src',''),a=tint(im),b=os.path.getsize(wf)); x=p.get('text','')
        if hb: it['hb']=hb
        if k=='info': assert p['cat'] in CATS,p['cat']; it['c']=p['cat']
        if k=='card':
            c=p.get('lane') or p.get('cat'); assert c in LANES,c; day=p.get('day') or was['y']; datetime.date.fromisoformat(day); d,f,fh=film(p['film'],i); it.update(n=int(p['n']),c=c,y=day,d=d,f=f,fh=fh)
            if p.get('colour'): it['a']=calm([int(p['colour'][q:q+2],16)/255 for q in(1,3,5)])
            elif was: it['a']=was['a']
    if i in at: it['q']=at[i]
    if not it['src']: warn.append(f'{i}: no sources given')
    if i in by: warn.append(f'{i} was already in the library: replaced'); it['h']=by[i]['h']; L[L.index(by[i])]=it
    else: L.append(it)
    by[i]=it; tiles.append((it,im.resize((W,800 if k=='card' else H),Image.LANCZOS))); more[i]={q:v for q,v in(('x',x),('cap',p.get('caption','').strip())) if v}
# thumbnails: six to a sheet; fill the newest sheet first. Cards are taller, so they have sheets of their own
used={}; tall={}
for q in L:
    if q.get('h'): used.setdefault(q['h'][0],set()).add(q['h'][1]); tall[q['h'][0]]=q['k']=='card'
S={}
def sheet(n,z=H):
    if n not in S:
        f=D+f't/{n}.webp'
        if n in used and not os.path.exists(f): sys.exit(f'fetch t/{n}.webp from the artifact first')
        S[n]=Image.open(f).convert('RGB') if n in used else Image.new('RGB',(W*3,z*2))
    return S[n]
for it,im in tiles:
    z=im.height
    if not it.get('h'):
        c=it['k']=='card'; last=max([n for n in used if tall[n]==c],default=None); free=[k for k in range(6) if k not in used.get(last,set())] if last is not None else []
        if not free: last=max(used,default=0)+1; tall[last]=c; free=[0]
        sheet(last,z); it['h']=[last,free[0]]; used.setdefault(last,set()).add(free[0])
    n,k=it['h']; sheet(n,z).paste(im,((k%3)*W,(k//3)*z))
for n,im in S.items(): im.save(D+f't/{n}.webp',quality=86,method=5); out.append(f't/{n}.webp')
lib['updated']=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
with open(D+'library.json','w',encoding='utf-8') as fh:
    fh.write('{"updated":"%s",'%lib['updated']+('"homes":'+json.dumps(lib['homes'],separators=(',',':'))+',' if lib.get('homes') else '')+('"v":'+json.dumps(lib['v'],separators=(',',':'))+',' if lib.get('homes') and lib.get('v') else '')+'"items":[\n'+',\n'.join(json.dumps({a:b for a,b in x.items() if b!=''},ensure_ascii=False,separators=(',',':')) for x in L)+'\n]}')
with open(D+'more.json','w',encoding='utf-8') as fh:
    fh.write('{\n'+',\n'.join(json.dumps(k)+':'+json.dumps(v,ensure_ascii=False,separators=(',',':')) for k,v in more.items())+'\n}')
out=list(dict.fromkeys(out))+['library.json','more.json']
for w in warn: print('NOTE',w)
print(len(L),'pieces'); where=media.where(lib) if lib.get('homes') else {}
print(json.dumps([{'as':f,'path':f'{media.folder(D,where[f])}/{f}' if f in where else D+f} for f in out]))
if where: print('Now: finish.py, then media.py push, and only then push this repository')
