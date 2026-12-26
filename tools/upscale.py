#!/usr/bin/env python3
"""Make a poster's painting four times larger with Real-ESRGAN x4plus, so it stays clear when zoomed.
  upscale.py PICTURE OUT.jpg      a 4:5 painting of about 1080 to 2160 px in, 4320 x 5400 out; about 10 minutes on two processor cores
boards.py calls this by itself for posters. "boards.py setup" fetches the model."""
import glob,os,sys,time
import numpy as np
from PIL import Image
C=os.path.expanduser('~/.cache/ailustor')
def upscale(src,dst,W=4320,H=5400,base=1250,tile=200,pad=12):
    import ncnn
    m=[f for f in glob.glob(C+'/model/**/*x4plus.param',recursive=True) if 'anime' not in f]
    if not m: sys.exit('the painting model is missing: run boards.py setup')
    net=ncnn.Net(); net.opt.num_threads=os.cpu_count() or 2; net.load_param(m[0]); net.load_model(m[0][:-5]+'bin')
    im=Image.open(src).convert('RGB'); im=im.resize((base,round(base*H/W)),Image.LANCZOS) if im.width>base else im     # the paintings are about 1250 px wide to begin with; a larger file is only an enlargement
    a=np.pad(np.asarray(im),((pad,pad),(pad,pad),(0,0)),'reflect'); w,h=im.size; out=np.zeros((h*4,w*4,3),np.uint8); t=time.time()
    for y in range(0,h,tile):
        for x in range(0,w,tile):
            th,tw=min(tile,h-y),min(tile,w-x); p=np.ascontiguousarray(a[y:y+th+2*pad,x:x+tw+2*pad]); q=ncnn.Mat.from_pixels(p,ncnn.Mat.PixelType.PIXEL_RGB,p.shape[1],p.shape[0]); q.substract_mean_normalize([],[1/255]*3)
            e=net.create_extractor(); e.input('data',q); _,r=e.extract('output'); r=np.array(r)[:,pad*4:(pad+th)*4,pad*4:(pad+tw)*4]
            out[y*4:(y+th)*4,x*4:(x+tw)*4]=(r.transpose(1,2,0).clip(0,1)*255+.5).astype(np.uint8)
        print(f'  {min(100,round((y+tile)/h*100))}% in {round(time.time()-t)} s',flush=True)
    r=Image.fromarray(out).resize((W,H),Image.LANCZOS); lo=(216,270)     # keep the painting's own colours: only the detail is new
    d=np.asarray(im.resize(lo,Image.BOX)).astype(np.float32)-np.asarray(r.resize(lo,Image.BOX)).astype(np.float32); d=np.stack([np.asarray(Image.fromarray(d[...,c]).resize((W,H),Image.BICUBIC)) for c in range(3)],2)
    Image.fromarray((np.asarray(r).astype(np.float32)+d).clip(0,255).astype(np.uint8)).save(dst,quality=95,subsampling=0)
if __name__=='__main__': upscale(sys.argv[1],sys.argv[2])
