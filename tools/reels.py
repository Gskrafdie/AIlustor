#!/usr/bin/env python3
"""Which reels in Google Drive are new or were corrected since they were last looked at.
  reels.py scan   SITE FILE...    FILEs are saved results of the Drive search for the three reel names (metadata only)
  reels.py record SITE FILE...    after the pieces are in the library: remembers every file as seen
"""
import json,os,re,sys
P=[(r'quran-patterns-ep(\d+)','qp'),(r'ramadan-100days-ep(\d+)','ramadan'),(r'rooted-ep(\d+)','rooted')]
cmd,D=sys.argv[1],os.path.abspath(sys.argv[2]); F=D+'/tools/sync.json'; S=json.load(open(F,encoding='utf-8')); seen=S.setdefault('drive_reels',{}); lib={i['id'] for i in json.load(open(D+'/library.json',encoding='utf-8'))['items']}
fs={}
for f in sys.argv[3:]:
    for x in json.load(open(f,encoding='utf-8')).get('files',[]):
        m=next(((s,int(q[1])) for r,s in P if (q:=re.match(r,x['title']))),None)
        if m and not x.get('trashed'): fs[x['id']]=(f'{m[0]}-{m[1]}',x['title'],x['modifiedTime'])
if cmd=='record':
    for k,(i,t,m) in fs.items(): seen[k]=[i,m]
    json.dump(S,open(F,'w',encoding='utf-8'),ensure_ascii=False,indent=1,sort_keys=True); print(len(seen),'reel files on record'); sys.exit()
known={v[0] for v in seen.values()}; n=0
for k,(i,t,m) in sorted(fs.items(),key=lambda a:a[1][2]):
    if seen.get(k,[0,0])[1]==m: continue
    n+=1; page=t.lower().endswith(('.html','.htm'))
    if re.search(r'\b(temp|draft|trial|test|withdrawn|old)\b',t,re.I): w='SKIP (draft)'
    elif not page: w='VIDEO ONLY (cannot be used, tell the user)' if i not in lib else 'VIDEO ONLY (tell the user if no page of it changed too)'
    elif i not in lib: w='NEW'
    elif i in known: w='CORRECTED (replace it in the library)'
    else: w='FIRST SEEN (already in the library: compare, see the task)'
    print(w,'|',i,'|',t,'|',m,'|',k)
print(len(fs),'files checked,',n,'to look at')
