// AIlustor library, offline support: the app always asks for the newest version first, and falls back to what this device has kept
const APP='app-2',PICS='pics-1',KEEP=90,ROOT=new URL('./',self.location).pathname,
  MEDIA=/^\/AIlustor-(?:posters|infographics|reels|cards)-\d+\//;      // the repositories that hold the heavy files, next to this one: -1, -2 and so on
const START=['./','manifest.webmanifest','icon-192.png','w/readex-pro-latin-400-normal.woff2','w/readex-pro-latin-ext-400-normal.woff2','w/readex-pro-latin-500-normal.woff2','w/readex-pro-latin-ext-500-normal.woff2','w/amiri-arabic-400-normal.woff2'];
self.addEventListener('install',e=>e.waitUntil(caches.open(APP).then(c=>c.addAll(START)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>![APP,PICS,'keep-1','reels-1'].includes(n)).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
const put=async(name,key,res)=>{if(!res||!res.ok||res.type!=='basic')return;try{const c=await caches.open(name);await c.put(key,res)}catch{}};
// what this device kept. A file that has moved to its own repository may still be here under its old address
const had=async(q,u)=>await caches.match(q)||(MEDIA.test(u.pathname)?caches.match(ROOT+u.pathname.replace(MEDIA,'')+u.search):undefined);
// newest first, kept copy if the network fails, returns 5xx, or takes too long
async function newest(e,req,key,wait){
  const net=fetch(req,{cache:'no-cache'}).then(r=>{if(r.status>=500)throw 0;return r});
  e.waitUntil(net.then(r=>put(APP,key,r.clone())).catch(()=>{}));     // asked for now, not when a slow answer lands: by then the browser may have closed the event
  const kept=()=>caches.match(key);
  try{return await Promise.race([net,new Promise((_,no)=>setTimeout(()=>no(0),wait))])}
  catch{return await kept()||net}
}
// kept copy first; a changed file has a new address, so the old one is dropped
async function keptFirst(e,req,url){
  const hit=await had(req,url);if(hit)return hit;
  const r=await fetch(req);
  if(r.ok){const copy=r.clone();e.waitUntil((async()=>{try{const c=await caches.open(PICS);for(const k of await c.keys(url.pathname,{ignoreSearch:true}))await c.delete(k);if(MEDIA.test(url.pathname))await c.delete(ROOT+url.pathname.replace(MEDIA,''),{ignoreSearch:true});await c.put(req,copy);
    if(url.pathname.includes('/i/')){const big=(await c.keys()).filter(k=>k.url.includes('/i/'));for(const k of big.slice(0,Math.max(0,big.length-KEEP)))await c.delete(k)}}catch{}})())}
  return r;
}
// the captions carry the library's version in their address: the kept copy answers only for that same version, or when there is no connection
async function versioned(e,req,url){
  const hit=await caches.match(req);if(hit)return hit;
  try{const r=await fetch(req);if(r.status>=500)throw 0;
    if(r.ok){const copy=r.clone();e.waitUntil((async()=>{try{const c=await caches.open(APP);for(const k of await c.keys(url.pathname,{ignoreSearch:true}))await c.delete(k);await c.put(req,copy)}catch{}})())}return r}
  catch(x){const old=await caches.match(req,{ignoreSearch:true});if(old)return old;throw x}
}
async function both(e,req){const net=fetch(req).then(r=>{if(r.status>=500)throw 0;return r});e.waitUntil(net.then(r=>put(APP,req,r.clone())).catch(()=>{}));return await caches.match(req)||net}
// a reel's sound or a card's film that was kept on this device, in the pieces a player asks for
async function sound(q,type){
  const k=await had(q.url,new URL(q.url));if(!k)return fetch(q);const r=/bytes=(\d+)-(\d*)/.exec(q.headers.get('range')||'');if(!r)return k;
  const b=await k.blob(),a=+r[1],z=r[2]?Math.min(+r[2],b.size-1):b.size-1;if(a>=b.size)return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+b.size}});
  return new Response(b.slice(a,z+1,type),{status:206,headers:{'Content-Type':type,'Content-Range':`bytes ${a}-${z}/${b.size}`,'Content-Length':String(z-a+1),'Accept-Ranges':'bytes'}});
}
// the page that plays reels is one file, whichever reel it is asked for
async function frame(e,q,key){const k=await caches.match(key);if(k)return k;const r=await fetch(q);e.waitUntil(put(PICS,key,r.clone()));return r}
self.addEventListener('fetch',e=>{
  const q=e.request,u=new URL(q.url);if(q.method!=='GET'||u.origin!==location.origin||!u.pathname.startsWith(ROOT)&&!MEDIA.test(u.pathname)||q.headers.has('x-keep'))return;
  const p=MEDIA.test(u.pathname)?u.pathname.replace(MEDIA,''):u.pathname.slice(ROOT.length);
  if(/\.mp[34]$/.test(p)&&(self.navigator.onLine===false||!q.headers.has('range')))return e.respondWith(sound(q,p.endsWith('4')?'video/mp4':'audio/mpeg'));
  if(q.headers.has('range'))return;
  if(q.mode==='navigate'&&(p===''||p==='index.html'))return e.respondWith(newest(e,q,ROOT,3500));
  if(p==='library.json')return e.respondWith(newest(e,q,ROOT+p,6000));
  if(p==='more.json')return e.respondWith(versioned(e,q,u));
  if(p==='r/p.html'&&u.search)return e.respondWith(frame(e,q,u.pathname+'?p='+u.searchParams.get('p')));
  if(p.startsWith('p/')||p.startsWith('o/'))return;
  if(u.search&&/^(i|t|m|r)\//.test(p)||p.startsWith('f/')||p.startsWith('w/'))return e.respondWith(keptFirst(e,q,u));
  if(/^(x|x-aac)\.js$|^r\/p\.html$|^m\/(sky|dawn)\.jpg$|^(icon|maskable|apple).*\.png$|^manifest/.test(p))return e.respondWith(both(e,q));
});
