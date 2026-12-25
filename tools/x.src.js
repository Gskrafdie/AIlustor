// Draws this reel to a canvas frame by frame: writes an MP4, or returns a single still.
import {Output,Mp4OutputFormat,BufferTarget,VideoSampleSource,VideoSample,AudioBufferSource,Quality,canEncodeVideo,canEncodeAudio,CustomAudioEncoder,registerEncoder,EncodedPacket,AudioSample,Logging} from 'mediabunny';
const W=1080,H=1920,B64=b=>new Promise((r,x)=>{const f=new FileReader();f.onload=()=>r(f.result);f.onerror=x;f.readAsDataURL(b)});
const ch=new MessageChannel(),turns=[];ch.port1.onmessage=()=>turns.shift()?.();const turn=()=>new Promise(r=>{turns.push(r);ch.port2.postMessage(0)});   // give way for a moment; unlike a timer, not slowed down in a hidden tab
const say=(m,t)=>parent.postMessage({x:m,...t},'*');
let stop=false,gentle=false,layers=null,scaleNow=0;

// only the font files this reel really uses, inlined, because an SVG picture cannot load anything from outside
async function fontCss(){
  const css=await(await fetch('../f/fonts.css')).text(),used=new Set();
  await document.fonts.ready;const rg=r=>r.toUpperCase().replace(/\s/g,'').replace(/(U\+|-)0+(?=[0-9A-F])/g,'$1'),nm=f=>f.replace(/["']/g,'').trim();
  document.fonts.forEach(f=>f.status==='loaded'&&used.add([nm(f.family),f.style,f.weight,rg(f.unicodeRange)].join('|')));
  const out=[];
  for(const m of css.match(/@font-face\s*{[^}]*}/g)||[]){
    const g=(k,d='')=>(m.match(new RegExp(k+'\\s*:\\s*([^;}]+)'))||[,d])[1].trim();
    if(!used.has([nm(g('font-family')),g('font-style','normal'),g('font-weight','400'),rg(g('unicode-range','U+0-10FFFF'))].join('|')))continue;
    const u=m.match(/url\(["']?([^"')]+)["']?\)/)[1];
    out.push(m.replace(/url\([^)]*\)/,`url(${await B64(await(await fetch(new URL(u,new URL('../f/fonts.css',location.href)))).blob())})`));
  }
  return out.join('\n');
}
const loadImg=s=>new Promise((r,x)=>{const i=new Image();i.onload=()=>i.decode().then(()=>r(i),()=>r(i));i.onerror=()=>x(Error('layer'));i.src=s});

async function prepare(S){
  if(layers&&scaleNow===S)return layers;
  const stage=document.getElementById('stage');await document.fonts.ready;
  await Promise.all([...stage.querySelectorAll('img')].map(i=>i.decode().catch(()=>0)));
  for(const c of stage.querySelectorAll('canvas')){c.width=W*S;c.height=H*S;c.getContext('2d').scale(S,S)}   // redraw stars, trees and sparks at the export size
  // measure with nothing moved
  renderAt(0);const els=[...stage.querySelectorAll('canvas,img,#glow,#shade,.a')].filter(e=>getComputedStyle(e).display!=='none'&&(e.classList.contains('a')||!e.closest('.a')));
  const keep=els.map(e=>[e,e.style.cssText]);els.forEach(e=>{if(e.tagName!=='CANVAS'){e.style.transform='none';e.style.filter='';e.style.opacity=''}});
  const sr=stage.getBoundingClientRect(),k=W/sr.width,box=els.map(e=>{const r=e.getBoundingClientRect();return{x:(r.left-sr.left)*k,y:(r.top-sr.top)*k,w:r.width*k,h:r.height*k}});
  keep.forEach(([e,c])=>e.style.cssText=c);
  const css=await fontCss()+'\n'+[...document.querySelectorAll('style')].map(s=>s.textContent).join('\n'),out=[];
  els.forEach((e,i)=>e.dataset.xl=i);const base=stage.cloneNode(true);els.forEach(e=>delete e.dataset.xl);
  base.querySelectorAll('img,canvas').forEach(e=>{const d=document.createElement('div');d.id=e.id;d.className=e.className;d.dataset.xl=e.dataset.xl;e.replaceWith(d)});
  const ser=new XMLSerializer(),styl=ser.serializeToString(Object.assign(document.createElement('style'),{textContent:css+`\n#stage{position:absolute!important;left:0!important;top:0!important;transform:none!important;background:none!important;overflow:visible!important}#stage *{visibility:hidden!important}#stage .xl,#stage .xl *{visibility:visible!important}#stage .xl{opacity:1!important;transform:none!important}`}));
  for(let i=0;i<els.length;i++){
    const e=els[i],b=box[i];if(stop)throw Error('stopped');
    if(e.tagName==='CANVAS'){out.push({e,k:'canvas'});continue}
    if(e.tagName==='IMG'){out.push({e,k:'img',b,cx:b.x+b.w/2,cy:b.y+b.h/2});continue}
    const p=e.classList.contains('a')?70:0,x=Math.floor(b.x-p),y=Math.floor(b.y-p),w=Math.ceil(b.w+2*p+1),h=Math.ceil(b.h+2*p+1);
    base.querySelectorAll('.xl').forEach(q=>q.classList.remove('xl'));const t=base.querySelector(`[data-xl="${i}"]`);t.classList.add('xl');t.style.filter='';
    const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${w*S}" height="${h*S}" viewBox="${x} ${y} ${w} ${h}"><foreignObject x="0" y="0" width="${W}" height="${H}">${styl}${ser.serializeToString(base)}</foreignObject></svg>`;
    const im=await loadImg('data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg)),c=document.createElement('canvas');c.width=w*S;c.height=h*S;
    const g=c.getContext('2d');g.drawImage(im,0,0);if(i<3){await new Promise(r=>setTimeout(r,60));g.clearRect(0,0,c.width,c.height);g.drawImage(im,0,0)}
    out.push({e,k:'pic',c,x,y,w,h,cx:b.x+b.w/2,cy:b.y+b.h/2,ox:e.classList.contains('a')});
    say('prep',{p:(i+1)/els.length});
  }
  out.bg=getComputedStyle(stage).backgroundColor;scaleNow=S;return layers=out;
}
const blurOf=e=>+(e.style.filter.match(/blur\(([\d.]+)px\)/)||[,0])[1];
function draw(g,S,t){
  renderAt(t);g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.filter='none';g.fillStyle=/, 0\)$/.test(layers.bg)?'#000':layers.bg;g.fillRect(0,0,W*S,H*S);
  for(const l of layers){
    if(l.k==='canvas'){g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.drawImage(l.e,0,0);continue}
    const o=l.ox?+l.e.style.opacity:1;if(!(o>.002))continue;
    const m=new DOMMatrix(l.e.style.transform||'none');
    g.globalAlpha=Math.min(1,o);g.setTransform(new DOMMatrix([S,0,0,S,0,0]).translate(l.cx,l.cy).multiply(m).translate(-l.cx,-l.cy));
    const r=l.ox?blurOf(l.e):0;if(r>.05)g.filter=`blur(${r*S}px)`;
    if(l.k==='img')g.drawImage(l.e,l.b.x,l.b.y,l.b.w,l.b.h);else g.drawImage(l.c,l.x,l.y,l.w,l.h);
    if(r>.05)g.filter='none';
  }
}
const canvas=S=>{const c=document.createElement('canvas');c.width=W*S;c.height=H*S;return[c,c.getContext('2d',{alpha:false})]};

// broadcast colours (BT.709, limited range, NV12), the same as the finished reels, with a whisper of dither so dark skies don't band
function toNV12(c){
  if(typeof OffscreenCanvas==='undefined')return null;
  const w=c.width,h=c.height,k=new OffscreenCanvas(w/4,h*1.5),gl=k.getContext('webgl2',{antialias:false,preserveDrawingBuffer:true});if(!gl)return null;
  const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);return o},pr=gl.createProgram();
  gl.attachShader(pr,sh(gl.VERTEX_SHADER,`#version 300 es
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}`));
  gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;precision highp int;uniform highp sampler2D s;uniform int H;out vec4 o;const vec3 L=vec3(.2126,.7152,.0722);
vec3 at(ivec2 p){return texelFetch(s,clamp(p,ivec2(0),textureSize(s,0)-1),0).rgb;}
float Y(ivec2 p){float d=fract(52.9829189*fract(dot(vec2(p),vec2(.06711056,.00583715))))-.5;return(16.+219.*dot(at(p),L)+d)/255.;}
vec2 C(ivec2 p){vec3 c=(at(p+ivec2(-1,0))+2.*at(p)+at(p+ivec2(1,0))+at(p+ivec2(-1,1))+2.*at(p+ivec2(0,1))+at(p+ivec2(1,1)))/8.;float y=dot(c,L);return(128.+224.*vec2((c.b-y)/1.8556,(c.r-y)/1.5748))/255.;}
void main(){ivec2 p=ivec2(gl_FragCoord.xy);if(p.y<H){int x=p.x*4;o=vec4(Y(ivec2(x,p.y)),Y(ivec2(x+1,p.y)),Y(ivec2(x+2,p.y)),Y(ivec2(x+3,p.y)));}else{int y=(p.y-H)*2,x=p.x*4;o=vec4(C(ivec2(x,y)),C(ivec2(x+2,y)));}}`));
  gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS)){gl.getExtension('WEBGL_lose_context')?.loseContext();return null}gl.useProgram(pr);gl.uniform1i(gl.getUniformLocation(pr,'H'),h);
  gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());for(const q of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,q,gl.NEAREST);gl.viewport(0,0,k.width,k.height);
  const u=new Uint8Array(w*h*1.5);
  const fn=t=>{gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,c);gl.drawArrays(gl.TRIANGLES,0,3);gl.readPixels(0,0,k.width,k.height,gl.RGBA,gl.UNSIGNED_BYTE,u);if(gl.isContextLost())throw Error('gpu');
    return new VideoSample(u,{format:'NV12',codedWidth:w,codedHeight:h,timestamp:t.timestamp,duration:t.duration,colorSpace:{primaries:'bt709',transfer:'bt709',matrix:'bt709',fullRange:false}})};
  fn.free=()=>gl.getExtension('WEBGL_lose_context')?.loseContext();
  return fn;
}

// sound: decoded once, cut to the reel's length, encoded as AAC by the browser, or by the bundled encoder where the browser has none
async function sound(blob,dur){
  if(!await canEncodeAudio('aac',{numberOfChannels:2,sampleRate:48000,quality:new Quality({bitrate:256e3})})){
    window.Mediabunny={CustomAudioEncoder,registerEncoder,EncodedPacket,AudioSample,Logging};
    await new Promise((r,x)=>{const s=document.createElement('script');s.src='../x-aac.js';s.onload=r;s.onerror=()=>x(Error('aac'));document.head.append(s)});window.MediabunnyAacEncoder.registerAacEncoder();
  }
  const o=new OfflineAudioContext(2,48000,48000),b=await o.decodeAudioData(await blob.arrayBuffer());return b.duration>dur?slice(b,0,Math.floor(dur*48000)):b;
}
function slice(b,f,t){t=Math.min(t,b.length);const o=new AudioBuffer({length:t-f,numberOfChannels:2,sampleRate:b.sampleRate});for(let c=0;c<2;c++)o.copyToChannel(b.getChannelData(Math.min(c,b.numberOfChannels-1)).subarray(f,t),c);return o}

async function still({S=2,t}){await prepare(S);const[c,g]=canvas(S);draw(g,S,t);return new Promise(r=>c.toBlob(r,'image/jpeg',.93))}
async function film({S=1,fps=30,audio,end}){
  const dur=Math.min(DURATION,end||1e9),rate=Math.round(Math.min(S===1?14e6:34e6,185*8*2**20/dur-224e3));
  const opt={quality:new Quality({bitrate:rate,...(S===1&&{quantizer:18})}),keyFrameInterval:2,latencyMode:'quality',fullCodecString:S===1?'avc1.64002a':'avc1.640033'};
  if(!await canEncodeVideo('avc',{width:W*S,height:H*S,frameRate:fps,...opt})){delete opt.fullCodecString;if(!await canEncodeVideo('avc',{width:W*S,height:H*S,frameRate:fps,...opt}))throw Error('noenc')}
  const pcm=await sound(audio,dur);await prepare(S);const[c,g]=canvas(S),out=new Output({format:new Mp4OutputFormat({fastStart:'in-memory'}),target:new BufferTarget()}),vs=new VideoSampleSource({codec:'avc',...opt}),yuv=toNV12(c),as=new AudioBufferSource({codec:'aac',quality:new Quality({bitrate:256e3})});
  out.addVideoTrack(vs,{frameRate:fps});out.addAudioTrack(as);await out.start();
  let q=0;const n=Math.round(dur*fps);let shown=0;
  try{
    for(let f=0;f<n;f++){
      if(stop){await out.cancel();throw Error('stopped')}
      const t=f/fps,t0=performance.now();draw(g,S,t);const at={timestamp:t,duration:1/fps},v=yuv?yuv(at):new VideoSample(c,at);await vs.add(v);v.close();
      while(q<pcm.length&&q<=(t+1)*pcm.sampleRate)await as.add(slice(pcm,q,q+=pcm.sampleRate/2));
      const now=performance.now();if(now-shown>120){shown=now;say('film',{p:f/n});await turn()}
      else if(gentle&&!document.hidden)await new Promise(r=>setTimeout(r,Math.min(60,performance.now()-t0)));
    }
    await out.finalize();return new Blob([out.target.buffer],{type:'video/mp4'});
  }finally{yuv?.free?.()}
}
addEventListener('message',async e=>{if(e.source!==parent)return;const m=e.data?.xq;if(!m)return;if(m.stop){stop=true;return}if('gentle' in m){gentle=m.gentle;return}
  stop=false;try{const b=await(m.do==='still'?still(m):film(m));say('done',{b})}catch(x){say('fail',{m:String(x?.message||x)})}});
say('up',{g:1});
