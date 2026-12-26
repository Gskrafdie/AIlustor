#!/usr/bin/env python3
"""Name the source beside every verse number in a caption: "(2:144)" becomes "(Qur'an, al-Baqarah 2:144)". Nothing else is touched.
  refs.py DIR [--check]    show what would change in DIR/more.json; with --check, fail if anything would
finish.py does this by itself for every caption, whichever way it came in. The "Sources:" list and everything after it stay as they are.
Left alone: verses already named, clock times, ratios, and numbers of other books (Tafsīr Ibn Kathīr 20:2, Muwaṭṭaʾ Mālik 21:6)."""
import json,os,re,sys,unicodedata
S='Al-Fātiḥah,Al-Baqarah,Āl ʿImrān,An-Nisāʾ,Al-Māʾidah,Al-Anʿām,Al-Aʿrāf,Al-Anfāl,At-Tawbah,Yūnus,Hūd,Yūsuf,Ar-Raʿd,Ibrāhīm,Al-Ḥijr,An-Naḥl,Al-Isrāʾ,Al-Kahf,Maryam,Ṭā Hā,Al-Anbiyāʾ,Al-Ḥajj,Al-Muʾminūn,An-Nūr,Al-Furqān,Ash-Shuʿarāʾ,An-Naml,Al-Qaṣaṣ,Al-ʿAnkabūt,Ar-Rūm,Luqmān,As-Sajdah,Al-Aḥzāb,Sabaʾ,Fāṭir,Yā Sīn,Aṣ-Ṣāffāt,Ṣād,Az-Zumar,Ghāfir,Fuṣṣilat,Ash-Shūrā,Az-Zukhruf,Ad-Dukhān,Al-Jāthiyah,Al-Aḥqāf,Muḥammad,Al-Fatḥ,Al-Ḥujurāt,Qāf,Adh-Dhāriyāt,Aṭ-Ṭūr,An-Najm,Al-Qamar,Ar-Raḥmān,Al-Wāqiʿah,Al-Ḥadīd,Al-Mujādilah,Al-Ḥashr,Al-Mumtaḥanah,Aṣ-Ṣaff,Al-Jumuʿah,Al-Munāfiqūn,At-Taghābun,Aṭ-Ṭalāq,At-Taḥrīm,Al-Mulk,Al-Qalam,Al-Ḥāqqah,Al-Maʿārij,Nūḥ,Al-Jinn,Al-Muzzammil,Al-Muddaththir,Al-Qiyāmah,Al-Insān,Al-Mursalāt,An-Nabaʾ,An-Nāziʿāt,ʿAbasa,At-Takwīr,Al-Infiṭār,Al-Muṭaffifīn,Al-Inshiqāq,Al-Burūj,Aṭ-Ṭāriq,Al-Aʿlā,Al-Ghāshiyah,Al-Fajr,Al-Balad,Ash-Shams,Al-Layl,Aḍ-Ḍuḥā,Ash-Sharḥ,At-Tīn,Al-ʿAlaq,Al-Qadr,Al-Bayyinah,Az-Zalzalah,Al-ʿĀdiyāt,Al-Qāriʿah,At-Takāthur,Al-ʿAṣr,Al-Humazah,Al-Fīl,Quraysh,Al-Māʿūn,Al-Kawthar,Al-Kāfirūn,An-Naṣr,Al-Masad,Al-Ikhlāṣ,Al-Falaq,An-Nās'.split(',')
N=[7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,89,59,37,35,38,29,18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,12,30,52,52,44,28,28,20,56,40,31,50,40,46,42,29,19,36,25,22,17,19,26,30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6]   # verses in each sūrah
assert len(S)==len(N)==114
REF=re.compile(r'(?<![\d:.,])(\d{1,3}):(\d{1,3})(?:[–-](\d{1,3}))?(?!\d|:\d)((?:, \d{1,3}(?:[–-]\d{1,3})?(?!\d|[:–-]\d))*)')
LIMIT=2200; size=lambda t:len(t.encode('utf-16-le'))//2         # as Instagram counts
low=lambda n:re.sub(r'^A(?=[^\s-]{1,2}-)','a',n)
fold=lambda t:re.sub(r'[^a-z]','',unicodedata.normalize('NFD',t).lower())
OTHER=re.compile(r"(Tafs[īi]r|Kath[īi]r|Muwa[ṭt]{2}a[ʾ’']?|M[āa]lik|Fat[ḥh]|Book|vol\.?)[^()\n;·]{0,24}$",re.I)
CLOCK=re.compile(r"(about|around|until|till|≈|~|clock|time|ratio|scale|score|a\.?m\.?|p\.?m\.?) ?$",re.I)
def fix(cap):
    """the caption with its verse numbers named, the list of changes, and whether it is too long to take them.
    If the names would pass Instagram's limit, only the first one says Qur'an. If that is still too long, the caption comes back as it was"""
    c,log=name(cap)
    if log and size(c)>LIMIT: c,log=name(cap,True)
    return (cap,log,size(c)) if log and size(c)>LIMIT else (c,log,0)
def name(cap,short=False):
    k=cap.find('\nSources:'); body,rest=(cap,'') if k<0 else (cap[:k],cap[k:]); q='’' if 'Qur’an' in body and "Qur'an" not in body else "'"; out=[]; log=[]; at=0; prev=None
    for m in REF.finditer(body):
        s,a,b=int(m[1]),int(m[2]),int(m[3] or m[2]); pre=body[:m.start()]; line=pre[pre.rfind('\n')+1:]; post=body[m.end():]
        o=line.rfind('('); group=(pre.rfind('('),) if o>line.rfind(')') else None      # inside brackets, or not
        same=group and prev==(group,s); prev=(group,s)
        if not(1<=s<=114 and 1<=a<=b<=N[s-1]) or same: continue
        if fold(line[-30:]).endswith(fold(S[s-1])) or re.match(r'\s*\[',post): continue   # named before it, or after it as in "2:143 [Al-Baqarah]"
        if OTHER.search(line) or CLOCK.search(line) or re.match(r' ?([ap]\.?m\b|o.clock|on \d)',post,re.I): continue
        n=low(S[s-1])
        if group and not line[o+1:].strip(): n=n if short and re.search("Qur['’]an, ",body[:m.start()]+''.join(out)) else f'Qur{q}an, {n}'
        elif not group and re.search(r"(^|[.!?:]\s|[•⏎]\s*)$",line) and not re.search(r':\s$',line): n=S[s-1]
        out.append(body[at:m.start()]+n+' '); at=m.start(); log.append((body[max(0,m.start()-24):m.end()+12].replace('\n',' '),n+' '+m[0]))
    return ''.join(out)+body[at:]+rest,log
if __name__=='__main__':
    with open(sys.argv[1]+'/more.json',encoding='utf-8') as fh: M=json.load(fh)
    left=0
    for i,m in M.items():
        c,log,long=fix(m['cap'])
        for a,b in log: print(i,'|',a,'|',b)
        if long: print('NOTE',i,f'needs {long-LIMIT} characters fewer before its verses can be named')
        left+=bool(log and not long)
    print(left,'captions with bare verse numbers'); sys.exit(1 if left and '--check' in sys.argv else 0)
