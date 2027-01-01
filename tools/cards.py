"""The picture people see when a link to a piece is shared (1200 x 630). finish.py calls card() for every piece."""
import os,re
from PIL import Image,ImageDraw,ImageFilter,ImageFont
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts','')
_f={}
def font(n,s): return _f.setdefault((n,s),ImageFont.truetype(F+n+'.ttf',s))
MARK=Image.open(F+'mark.png').convert('RGBA')
SALAH='\ufdfa\ufdfb'
def tidy(s):                                                    # what these fonts can write: no emoji, no loose Arabic
    s=re.sub(r'[\u0600-\u06ff\u0750-\u077f]+',' ',s); s=re.sub(r'[\U00010000-\U0010ffff\u2600-\u27bf\u2b00-\u2bff\ufe0f\u200d]','',s)
    s=re.sub(r'(^|[\s(])"',r'\1“',s).replace('"','”'); s=re.sub(r"(\w)'",r'\1’',s)
    return re.sub(r'\s+([,.;:!?])',r'\1',re.sub(r'\s+',' ',s)).strip()
def bare(s): return re.sub(r'[^a-z0-9]','',s.lower())
def opening(cap,title):                                         # the caption's opening, as whole sentences: never the title again, a loose reference or a line that only introduces the next
    out=[]
    for p in cap.split('\n')[:4]:
        p=p.strip()
        if not p or re.match(r'[^A-Za-z]*[\u0600-\u06ff]',p) or re.match(r'(Sources|•|—|#|\d+ days till)',p): 
            if out: break
            continue
        p=re.sub(r'\s*\([^()]*\d+:?\d*[^()]*\)','',tidy(p))
        for q in re.findall(r'[^.!?]+(?:[.!?]+["”’\')]*|$)',p):
            q=q.strip()
            if q and not q.endswith(':'): out.append(q)
        if out: break
    rest=[q for q in out if bare(q)!=bare(title)]; return rest if len(' '.join(rest))>30 else out if len(out)>1 else []
def runs(s): return [x for x in re.split(f'([{SALAH}])',s) if x]
def width(s,w,z): return sum(font('salah' if x in SALAH else f'readex-{w}',z).getlength(x) for x in runs(s))
def write(d,x,y,s,w,z,fill):                                    # y is the baseline
    for r in runs(s):
        f=font('salah' if r in SALAH else f'readex-{w}',z); d.text((x,y),r,font=f,fill=fill,anchor='ls'); x+=f.getlength(r)
def wrap(s,w,z,W,balance=False):
    def go(W):
        out=[]; line=''
        for q in s.split(' '):
            t=(line+' '+q).strip()
            if line and width(t,w,z)>W: out.append(line); line=q
            else: line=t
        return out+[line]
    out=go(W)
    if balance and len(out)>1:                                  # even line lengths look better in a title
        lo=W*.45
        while lo<W and len(go(lo))>len(out): lo+=8
        out=go(lo)
    return out
def mix(a,b,k): return tuple(round(x*k+y*(1-k)) for x,y in zip(a,b))
def hexa(c): return tuple(int(c[i:i+2],16) for i in(1,3,5))
def ground(W,H,amb,cx,cy):
    G=(12,12,14); a=hexa(amb); s=Image.new('RGB',(1,64))
    for y in range(64):
        k=y/63; k=.80-.42*k/.5 if k<.5 else .38-.30*(k-.5)/.5; s.putpixel((0,y),mix(a,G,k))
    im=s.resize((W,H),Image.BICUBIC); g=Image.new('L',(W//8,H//8),0); ImageDraw.Draw(g).ellipse([(cx-430)//8,(cy-430)//8,(cx+430)//8,(cy+430)//8],fill=70)
    g=g.filter(ImageFilter.GaussianBlur(28)).resize((W,H),Image.BICUBIC); return Image.composite(Image.new('RGB',(W,H),mix(a,(255,255,255),.72)),im,g)
def place(im,art,x,y,w,h,r):
    art=art.resize((w,h),Image.LANCZOS); m=Image.new('L',(w*2,h*2),0); ImageDraw.Draw(m).rounded_rectangle([0,0,w*2-1,h*2-1],r*2,fill=255); m=m.resize((w,h),Image.LANCZOS)
    s=Image.new('L',im.size,0); s.paste(m.point(lambda v:v*150//255),(x,y+26)); s=s.filter(ImageFilter.GaussianBlur(30)); im.paste((0,0,0),(0,0),s); im.paste(art,(x,y),m)
def card(art,title,sub,cap,amb,length=None):
    W,H=1200,630; aw,ah=430,538
    if art.height/art.width>1.3: aw,ah=408,544                     # a daily card is a little taller
    ax,ay=W-aw-54,(H-ah)//2; im=ground(W,H,amb,ax+aw//2,H//2); place(im,art,ax,ay,aw,ah,26)
    d=ImageDraw.Draw(im,'RGBA'); X=64; TW=ax-X-56; ink=(245,242,236); soft=(245,242,236,190)
    if length:
        t=f'{int(length)//60}:{int(length)%60:02d}'; w=round(width(t,500,24))+66; d.rounded_rectangle([ax+18,ay+ah-64,ax+18+w,ay+ah-18],23,fill=(0,0,0,170)); d.polygon([(ax+36,ay+ah-51),(ax+36,ay+ah-31),(ax+53,ay+ah-41)],fill=(255,255,255)); write(d,ax+64,ay+ah-32,t,500,24,(255,255,255))
    im.paste(MARK.resize((54,54),Image.LANCZOS),(X,52),MARK.resize((54,54),Image.LANCZOS)); write(d,X+70,88,'AIlustor library',500,26,ink)
    title=tidy(title); z=64
    while z>38 and (len(wrap(title,500,z,TW))>(2 if z>50 else 3) or max(width(q,500,z) for q in title.split(' '))>TW): z-=2
    T=wrap(title,500,z,TW,True); room=3 if len(T)<3 else 2; Q=[]; s=''
    for q in opening(cap,title):                                # as many whole sentences as fit
        t=(s+' '+q).strip(); r=wrap(t,400,27,TW,True)
        if len(r)>room: break
        s,Q=t,r
    lh=round(z*1.16); full=len(T)*lh+44+(18+len(Q)*39 if Q else 0); y=max(136,(H-full)//2+6)+round(z*.8)
    for q in T: write(d,X,y,q,500,z,ink); y+=lh
    y+=round(44-z*.8*1); write(d,X,y,tidy(sub),400,27,(245,242,236,215)); y+=56
    for q in Q: write(d,X,y,q,400,27,soft); y+=39
    write(d,X,H-52,'@algo._.graphics',400,24,(245,242,236,150)); return im
