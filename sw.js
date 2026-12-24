// AIlustor library, offline support: the app always asks for the newest version first, and falls back to what this device has kept
const APP='app-1',PICS='pics-1',KEEP=90,ROOT=new URL('./',self.location).pathname;
const START=['./','manifest.webmanifest','icon-192.png','library.json','more.json','w/readex-pro-latin-400-normal.woff2','w/readex-pro-latin-ext-400-normal.woff2','w/readex-pro-latin-500-normal.woff2','w/readex-pro-latin-ext-500-normal.woff2','w/amiri-arabic-400-normal.woff2'];
self.addEventListener('install',e=>e.waitUntil(caches.open(APP).then(c=>c.addAll(START)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n!==APP&&n!==PICS).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
const put=async(name,key,res)=>{if(!res||!res.ok||res.type!=='basic')return;try{const c=await caches.open(name);await c.put(key,res)}catch{}};
// newest first, kept copy if the network fails or takes too long
async function newest(req,key,wait){
  const net=fetch(req,{cache:'no-cache'}).then(r=>{put(APP,key,r.clone());return r});
  const kept=()=>caches.match(key);
  try{return await Promise.race([net,new Promise((_,no)=>setTimeout(()=>no(0),wait))])}
  catch{return await kept()||net}
}
// kept copy first; a changed file has a new address, so the old one is dropped
async function keptFirst(req,url){
  const hit=await caches.match(req);if(hit)return hit;
  const r=await fetch(req);
  if(r.ok){const c=await caches.open(PICS),copy=r.clone();(async()=>{try{for(const k of await c.keys(url.pathname,{ignoreSearch:true}))await c.delete(k);await c.put(req,copy);
    if(url.pathname.includes('/i/')){const big=(await c.keys()).filter(k=>k.url.includes('/i/'));for(const k of big.slice(0,Math.max(0,big.length-KEEP)))await c.delete(k)}}catch{}})()}
  return r;
}
async function both(req){const hit=await caches.match(req),net=fetch(req).then(r=>{put(APP,req,r.clone());return r});if(hit){net.catch(()=>{});return hit}return net}
self.addEventListener('fetch',e=>{
  const q=e.request,u=new URL(q.url);if(q.method!=='GET'||u.origin!==location.origin||!u.pathname.startsWith(ROOT)||q.headers.has('range'))return;
  const p=u.pathname.slice(ROOT.length);
  if(q.mode==='navigate'&&(p===''||p==='index.html'))return e.respondWith(newest(q,ROOT,3500));
  if(p==='library.json'||p==='more.json')return e.respondWith(newest(q,ROOT+p,6000));
  if(p.endsWith('.mp3')||p.startsWith('p/')||p.startsWith('o/'))return;
  if(u.search&&/^(i|t|m|r)\//.test(p)||p.startsWith('f/')||p.startsWith('w/'))return e.respondWith(keptFirst(q,u));
  if(/^(x|x-aac)\.js$|^r\/p\.html$|^(icon|maskable|apple).*\.png$|^manifest/.test(p))return e.respondWith(both(q));
});
