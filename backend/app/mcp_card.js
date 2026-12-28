(()=>{const VER='__V__',W=__W__,C=__C__,KIND='__K__',PAGE=__P__,root=document.getElementById('r'),V=document.getElementById('v');
// the older card that this one took the place of hands over what it knew
const boot=self.aiiq&&!self.aiiq.ver?self.aiiq:null;let dead=false,tried='',hc={},last=null;
let id=boot?boot.id:0,modes=[],mode='inline',maxH=0,can=PAGE?false:null,wide=false;const wait={};
const send=m=>parent.postMessage({jsonrpc:'2.0',...m},'*');
const ask=(method,params,ms=20000)=>new Promise((ok,no)=>{const i=++id;wait[i]=[ok,no];setTimeout(()=>{if(wait[i]){delete wait[i];no({timeout:1})}},ms);send({id:i,method,params})});
const dots=a=>a.filter(Boolean).map(x=>'\u2068'+x+'\u2069').join(' · ');
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
// The program gives the card as much height as the card asks for, up to its own limit (maxH), and cuts off the rest. So every
// change of the height is told again, also when only the width changed (2026-12-20: in a narrower window the lines broke
// anew, the card grew, nobody was told, and the files at its end were gone until the chat was opened again).
let sized='';const size=()=>{if(dead||PAGE||mode==='fullscreen')return;const a=V.hidden?root:V,w=document.documentElement.scrollWidth,h=Math.ceil(a.getBoundingClientRect().height);if(sized===w+'x'+h)return;sized=w+'x'+h;
 send({method:'ui/notifications/size-changed',params:{width:w,height:h}})};
// the card asks the app itself; a program that does not pass that on gets links instead
const call=async(name,args)=>{if(can===false)throw 0;try{const r=await ask('tools/call',{name,arguments:args});if(r&&r.isError)throw{gone:1};can=true;
 return r.structuredContent}catch(e){if(!e||!e.gone){if(can===null||e&&e.code===-32601)can=false}throw e}};
const svg=(d,c)=>{const x=document.createElementNS('http://www.w3.org/2000/svg','svg');x.setAttribute('viewBox','0 0 24 24');x.setAttribute('aria-hidden','true');if(c)x.setAttribute('class',c);
 const q=document.createElementNS(x.namespaceURI,'path');q.setAttribute('d',d);x.append(q);return x};
const icon=(b,d,label)=>{b.setAttribute('aria-label',label);b.title=label;b.replaceChildren(svg(d),el('span','',label));return b};
const OPEN='M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6',DOWN='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3',
 EYE='M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6',X='M18 6 6 18M6 6l12 12',OK='M20 6 9 17l-5-5',SPIN='M21 12a9 9 0 1 1-6.2-8.5',SIDE='M4 4h16a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1M14 4v16',LIVE='M12 8v4l3 2M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0';
// A page of this computer (http://127.0.0.1) is opened by the app itself where the program does not: Codex lets only https through
// and drops the rest without a word (2026-12-20: "Watch in the browser" did nothing there). A program that says no, and one where
// the same button is pressed again, is treated alike.
const own=async u=>{const m=/^http:\/\/[^/]+\/connect\/(live|file)\/([a-f0-9]{64})/.exec(u);if(!m)return false;
 try{return!!(await call(m[1]+'_view',{token:m[2],part:/[?&]dl=1/.test(u)?'save':'open'})).opened}catch(e){return false}};
let went={};const go=async u=>{if(PAGE)return void window.open(u,'_blank','noopener');
 const deaf=/chatgpt|codex/i.test(hc.host||''),twice=went.u===u&&Date.now()-went.t>1200&&Date.now()-went.t<60000;went={u,t:Date.now()};
 if((deaf||twice)&&await own(u))return;
 if(deaf&&!/^http:\/\/(127\.|localhost|\[)/i.test(u))u=u.replace(/^http:/i,'https:');
 try{const r=await ask('ui/open-link',{url:u});if(!(r&&r.isError))return}catch(e){if(e&&e.timeout)return}
 if(!await own(u))window.open(u,'_blank')};
const link=(b,u)=>{b.onclick=()=>go(u);return b};
const badge=ext=>{const k=C.kinds[ext]||C.none,b=el('span','badge');b.style.background=k[0];b.append(svg(C.signs[k[1]]),el('b','',ext.slice(0,5).toUpperCase()));return b};
const extOf=f=>(f.name.includes('.')?f.name.split('.').pop():f.name.length<11?f.name:'').toLowerCase();
const about=f=>dots([extOf(f).toUpperCase(),f.size,f.facts]);

// --- a file opened inside the card
let cur=null,ed=null; // ed: the code view of the open file
const part=(f,page,kind)=>call('file_view',{token:f.id,page,...(kind?{part:kind}:{})});
const keep=()=>{if(!(ed&&ed.dirty&&!ed.sure))return false;ed.sure=true;ed.say(W.unsaved,true);return true};
function shut(){if(!cur||keep())return;
 const back=mode==='fullscreen'&&wide;cur=null;ed=null;wide=false;V.hidden=true;V.replaceChildren();V.className='';V.style.height='';root.hidden=false;
 if(back)ask('ui/request-display-mode',{mode:'inline'}).then(r=>setMode((r&&r.mode)||'inline')).catch(()=>{});
 if(live&&live.state){drawLive(live.state);tick()}else size()}
// a page of a PDF, Word or PowerPoint file: its drawing comes in pieces, its words lie over it
const leafy=f=>/^(pdf|docx|pptx)$/.test(extOf(f));
async function leaf(f,n,p){const d=await part(f,n,'leaf');if(d.leaf==null)return d;let s=d.leaf;
 for(let i=1;i<d.pieces;i++)s+=(await part(f,n,'leaf'+i)).leaf;
 let bin=Uint8Array.from(atob(s),c=>c.charCodeAt(0));
 if(/svg/.test(d.kind)){if(!self.DecompressionStream)return part(f,n);bin=new Uint8Array(await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())}
 let t='';for(let i=0;i<bin.length;i+=32768)t+=String.fromCharCode.apply(null,bin.subarray(i,i+32768));
 const w=el('div','leaf'),i=el('img');w.style.setProperty('--r',d.ratio);i.alt='';i.src='data:'+d.kind+';base64,'+btoa(t);w.innerHTML=d.layer;w.prepend(i);return{...d,node:w}}
function pager(f,head,box,n){const bar=el('div','ebar'),g=el('div','pager'),num=el('span','num'),pct=el('span','num');let z=1,at=0;
 const mk=(d,l,fn)=>{const b=icon(el('button','tool'),d,l);b.onclick=fn;return b};
 const to=i=>{at=Math.max(0,Math.min(n-1,i));const p=box.children[at];box.scrollTop+=p.getBoundingClientRect().top-box.getBoundingClientRect().top-12;show()};
 const show=()=>{num.textContent=(at+1)+' / '+n;pct.textContent=Math.round(z*100)+'%'};
 const zoom=v=>{const k=(box.scrollTop+box.clientHeight/2)/box.scrollHeight;z=Math.max(.5,Math.min(4,v));box.style.setProperty('--z',z);box.scrollTop=k*box.scrollHeight-box.clientHeight/2;box.scrollLeft=(box.scrollWidth-box.clientWidth)/2;show()};
 g.append(mk(UP,W.page_prev,()=>to(at-1)),num,mk(DN,W.page_next,()=>to(at+1)),el('i'),mk('M5 12h14',W.zoom_out,()=>zoom(z/1.25)),pct,mk('M5 12h14M12 5v14',W.zoom_in,()=>zoom(z*1.25)));
 box.onscroll=()=>{const m=box.getBoundingClientRect().top+box.clientHeight/2;let k=0;[...box.children].forEach((p,i)=>{if(p.getBoundingClientRect().top<=m)k=i});if(k!==at){at=k;show()}};
 box.addEventListener('wheel',e=>{if(!e.ctrlKey)return;e.preventDefault();zoom(z*(e.deltaY<0?1.1:1/1.1))},{passive:false});
 bar.append(g);head.after(bar);show()}
async function page(f,box,n){const p=box.children[n];if(!p||p.dataset.s)return;p.dataset.s='1';
 try{const d=await(leafy(f)?leaf(f,n):part(f,n));if(cur!==f)return;fill(p,d)}catch(e){p.replaceChildren(el('div','mut',W.view_none))}}
const follow=p=>p.onclick=e=>{const a=e.target.closest('a[href]');if(!a)return;e.preventDefault();const u=a.getAttribute('href');if(/^(https?|mailto):/i.test(u))go(u)};
function fill(p,d){p.classList.remove('wait');if(d.node){p.replaceChildren(d.node);follow(p)}
 else if(d.src){const i=el('img');i.src=d.src;i.alt='';i.onload=size;p.replaceChildren(i)}
 else if(d.page!=null){const i=el('iframe','web');i.setAttribute('sandbox','');i.title=cur?cur.name:'';i.srcdoc=d.page;p.classList.add('whole');p.replaceChildren(i)}
 else if(d.html){p.innerHTML=d.html;const bk=p.firstElementChild;if(bk&&bk.className==='book')p.classList.add('whole');if(d.more)p.append(el('p','mut',W.more));follow(p)}
 else p.replaceChildren(el('div','mut',W.view_none))}
// list: the files it came with; a line of them over the open file leads from one to the next
async function look(f,list){if(can===false||!f.id){if(f.url)go(f.url);return}
 if(cur===f||cur&&keep())return;
 cur=f;ed=null;root.hidden=true;V.hidden=false;V.replaceChildren();V.className='';
 const head=el('div','vhead'),t=el('div','txt'),a=el('div','acts'),x=icon(el('button','btn sq'),X,W.close);x.onclick=shut;
 t.append(el('div','name',f.name),el('div','mut',about(f)));
 if(f.url)a.append(link(icon(el('button','btn'),OPEN,W.open_page),f.url),link(icon(el('button','btn main'),DOWN,W.download),f.url+'?dl=1'));
 a.append(x);head.append(badge(extOf(f)),t,a);const box=el('div','vbody'),first=el('div','pg wait');first.dataset.s='1';first.append(el('div','spin'));box.append(first);V.append(head,box);
 const all=(list||[]).filter(y=>y.id);if(all.length>1){const s=el('div','strip');s.setAttribute('role','tablist');let on=null;
  for(const y of all){const b=el('button','chip file');b.setAttribute('role','tab');b.setAttribute('aria-selected',y===f);b.title=y.name;b.append(badge(extOf(y)),el('span','one',y.name));b.onclick=()=>look(y,list);s.append(b);if(y===f)on=b}
  V.prepend(s);s.scrollLeft+=on.getBoundingClientRect().left-s.getBoundingClientRect().left-(s.clientWidth-on.offsetWidth)/2}
 if(modes.includes('fullscreen')&&mode!=='fullscreen'&&!wide){wide=true;ask('ui/request-display-mode',{mode:'fullscreen'}).then(r=>{if((r&&r.mode)==='fullscreen')setMode('fullscreen');else wide=false;fit()}).catch(()=>{wide=false;fit()})}
 fit();x.focus({preventScroll:true});
 try{const d=await(leafy(f)?leaf(f,0):part(f,0));if(cur!==f)return;
  if(d.both||d.text!=null){editor(f,head,box,first,d);return}
  fill(first,d);if(d.node){box.classList.add('leaves_');box.style.setProperty('--w',d.ratio>1?'1200px':'880px');pager(f,head,box,d.pages)}
  if(d.pages>1){const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){io.unobserve(e.target);page(f,box,[...box.children].indexOf(e.target))}}),{root:box,rootMargin:'500px'});
   for(let i=1;i<d.pages;i++){const p=el('div','pg wait');if(d.node){const l=el('div','leaf wait');l.style.setProperty('--r',d.ratio);l.append(el('div','spin'));p.append(l)}else p.append(el('div','spin'));box.append(p);io.observe(p)}}
  size()}
 catch(e){if(cur!==f)return;if(can===false&&f.url){shut();go(f.url)}else first.replaceChildren(el('div','mut',e&&e.gone?W.gone:W.view_none))}}
function fit(){if(!cur)return;const f=mode==='fullscreen';V.classList.toggle('full',f);V.style.height=f?'':Math.min(620,maxH>160?maxH-4:620)+'px';size()}

// --- the code view: Preview | Code, colours, find, wrap, copy, edit and save
const FIND='M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14M20 20l-4-4',WRAP='M4 6h16M4 12h13a3 3 0 0 1 0 6h-4M15 15.500 12.500 18l2.500 2.500M4 18h4',COPY='M9 9h11v11H9zM5 15H4V4h11v1',PEN='M4 20h4L19 9l-4-4L4 16zM13 7l4 4',SAVE='M5 4h11l3 3v13H5zM8 4v5h7V4M8 20v-6h8v6',
 UP='M6 15l6-6 6 6',DN='M6 9l6 6 6-6',PREV='M2 12s3.500-7 10-7 10 7 10 7-3.500 7-10 7S2 12 2 12M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6',CODE='M9 7l-5 5 5 5M15 7l5 5-5 5';
// the colours as pieces [text, class]; they survive typing: only the changed middle waits for new ones
const pieces=(text,runs)=>{const o=[];let i=0;for(const m of runs.matchAll(/(\d+)([a-z_])/g)){const n=+m[1];o.push([text.slice(i,i+n),m[2]]);i+=n}if(i<text.length)o.push([text.slice(i),'_']);return o};
const cutp=(ps,a,b)=>{const o=[];let i=0;for(const[t,c]of ps){const x=Math.max(a,i),y=Math.min(b,i+t.length);if(x<y)o.push([t.slice(x-i,y-i),c]);i+=t.length;if(i>=b)break}return o};
const toLines=ps=>{const o=[[]];for(const[t,c]of ps)t.split('\n').forEach((x,i)=>{if(i)o.push([]);if(x)o[o.length-1].push([x,c])});return o};
const lineEl=ps=>{const d=el('div','ln');for(const[t,c]of ps)d.append(c==='_'?document.createTextNode(t):el('i',c,t));if(!ps.length)d.append('\u200b');return d};
function editor(f,head,box,first,d){
 const bar=el('div','ebar'),foot=el('div','efoot'),code=el('div','code'),note=el('span','mut enote');code.dir='ltr';code.tabIndex=0;
 const me=ed={dirty:false,sure:false,say(x,warn){note.textContent=x||'';note.className='mut enote'+(warn?' warn':'')}};
 let text='',ps=[],pages=1,got=0,info=null,area=null,timer=0,wrap=/^(md|markdown|txt|text|rst)$/.test(extOf(f).toLowerCase()),look_el=null,hits=[],at=-1,now='';
 const mk=(d,l,fn,c)=>{const b=icon(el('button','tool'+(c||'')),d,l);b.onclick=fn;return b};
 const tabs=el('div','tabs');tabs.setAttribute('role','tablist');
 const tab=(id,d,l)=>{const b=icon(el('button','tab'),d,l);b.setAttribute('role','tab');b.dataset.t=id;b.onclick=()=>show(id);return b};
 if(d.both)tabs.append(tab('preview',PREV,W.preview),tab('code',CODE,W.code));
 const q=el('input','find');q.type='search';q.placeholder=W.find;q.setAttribute('aria-label',W.find);const cnt=el('span','mut cnt');
 const seek=el('div','seek');seek.hidden=true;seek.append(q,cnt,mk(UP,W.prev,()=>hop(-1)),mk(DN,W.next,()=>hop(1)),mk(X,W.close,()=>{q.value='';search();seek.hidden=true}));
 const bf=mk(FIND,W.find,()=>finder()),bw=mk(WRAP,W.wrap,()=>{wrap=!wrap;paintMode()}),bc=mk(COPY,W.copy,copy),be=mk(PEN,W.edit,edit,' word'),bs=mk(SAVE,W.save,save,' word main');
 const tools=el('div','tools');tools.append(note,bf,bw,bc,be,bs);bar.append(tabs,tools);be.hidden=bs.hidden=true;
 const st=el('span'),pos=el('span');foot.append(pos,el('span','gap'),st);head.after(bar,seek);V.append(foot);V.classList.add('ed');
 const gutter=()=>code.style.setProperty('--nw',String(((info&&info.lines)||1)+1).length+'ch');
 function paintMode(){code.classList.toggle('wrap',wrap&&!area);bw.classList.toggle('on',wrap);bw.hidden=!!area;be.hidden=!!area||!(info&&info.edit);bs.hidden=!area}
 function status(){if(!info)return;st.textContent=[info.lang,info.enc,info.eol].join('  ·  ');
  if(area){const b=area.value.slice(0,area.selectionStart).split('\n');pos.textContent=W.line.replace('{l}',b.length).replace('{c}',b[b.length-1].length+1)}else pos.textContent=W.lines.replace('{n}',info.lines)}
 async function more(){const r=await part(f,got,'code');if(cur!==f||ed!==me)throw 0;if(!got){info=r;pages=r.pages||1;gutter()}
  const add=pieces(r.text,r.runs);const g=document.createDocumentFragment();for(const l of toLines(add))g.append(lineEl(l));
  if(got){text+='\n';ps.push(['\n','_'])}text+=r.text;for(const p of add)ps.push(p);got++;code.append(g);paintMode();status();end.hidden=got>=pages}
 const end=el('div','pend');end.append(el('div','spin'));let busy=null;
 const load=()=>busy||(busy=more().finally(()=>{busy=null}));const all=async()=>{while(got<pages)await load()};
 const io=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting)&&got&&got<pages)load().then(()=>{io.unobserve(end);io.observe(end)}).catch(()=>{})},{root:box,rootMargin:'800px'});
 async function show(id){if(area&&id==='preview'){if(me.dirty&&!me.sure){me.sure=true;me.say(W.unsaved,true);return}leave(true)}
  now=id;for(const b of tabs.children)b.setAttribute('aria-selected',b.dataset.t===id);const c=id==='code';tools.classList.toggle('off',!c);foot.hidden=!c;if(!c)seek.hidden=true;box.classList.toggle('src',c);
  if(c){box.replaceChildren(code,end);if(!got)try{await load();io.observe(end)}catch(e){if(cur===f)box.replaceChildren(el('div','mut',W.view_none))}paintMode();status()}
  else{box.replaceChildren(first);if(look_el!==f){look_el=f;try{const r=await part(f,0);if(cur===f)fill(first,r)}catch(e){}}}size()}
 // find
 function finder(){seek.hidden=false;q.focus();q.select()}
 async function search(){const s=q.value.toLowerCase();hits=[];at=-1;if(self.CSS&&CSS.highlights){CSS.highlights.delete('hit');CSS.highlights.delete('here')}code.querySelectorAll('.at').forEach(x=>x.classList.remove('at'));
  if(!s){cnt.textContent='';return}if(got<pages)try{await all()}catch(e){return}if(q.value.toLowerCase()!==s)return;
  [...code.querySelectorAll('.ln')].some(l=>{const t=l.textContent.toLowerCase();for(let i=t.indexOf(s);i>=0;i=t.indexOf(s,i+s.length)){hits.push(span_of(l,i,i+s.length));if(hits.length>=2000)return true}});
  if(self.Highlight&&hits.length)CSS.highlights.set('hit',new Highlight(...hits));if(hits.length)hop(1);else cnt.textContent='0'}
 function span_of(l,a,b){const r=document.createRange(),w=document.createTreeWalker(l,4);let i=0,n;while(n=w.nextNode()){const e=i+n.length;if(a>=i&&a<e)r.setStart(n,a-i);if(b>i&&b<=e){r.setEnd(n,b-i);break}i=e}return r}
 function hop(k){if(!hits.length)return;at=(at+k+hits.length)%hits.length;const r=hits[at],l=r.startContainer.parentElement.closest('.ln');cnt.textContent=(at+1)+' / '+hits.length;
  code.querySelectorAll('.at').forEach(x=>x.classList.remove('at'));if(l){l.classList.add('at');const y=l.getBoundingClientRect(),b=box.getBoundingClientRect(),h=r.getBoundingClientRect();box.scrollTop+=y.top-b.top-b.height/3;if(h.right>b.right||h.left<b.left+60)box.scrollLeft+=h.left-b.left-b.width/2}
  if(self.Highlight)CSS.highlights.set('here',new Highlight(r))}
 let qt=0;q.oninput=()=>{clearTimeout(qt);qt=setTimeout(search,180)};q.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();hop(e.shiftKey?-1:1)}else if(e.key==='Escape'){e.stopPropagation();q.value='';search();seek.hidden=true}};
 async function copy(){try{await all();const t=area?area.value:text;try{await navigator.clipboard.writeText(t)}catch(e){const x=el('textarea');x.value=t;x.style.cssText='position:fixed;opacity:0';document.body.append(x);x.select();const ok=document.execCommand('copy');x.remove();if(!ok)throw e}me.say(W.copied)}catch(e){me.say(W.copy_no,true)}setTimeout(()=>{if(!me.sure)me.say('')},2200)}
 // edit: the typed text lies over the coloured one
 async function edit(){try{await all()}catch(e){return}if(area||cur!==f)return;area=el('textarea');area.value=text;area.spellcheck=false;area.wrap='off';area.setAttribute('aria-label',f.name);for(const k of['autocapitalize','autocomplete','autocorrect'])area.setAttribute(k,'off');
  code.append(area);code.classList.add('edit');paintMode();status();area.focus({preventScroll:true});area.setSelectionRange(0,0);
  area.oninput=typed;area.onkeydown=e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){e.preventDefault();e.stopPropagation();save()}
   else if(e.key==='Tab'&&!e.shiftKey){e.preventDefault();const tabbed=/^\t/m.test(area.value);if(!document.execCommand('insertText',false,tabbed?'\t':'  ')){area.setRangeText(tabbed?'\t':'  ',area.selectionStart,area.selectionEnd,'end');typed()}}};
  for(const n of['keyup','click'])area.addEventListener(n,status)}
 function typed(){const a=text,b=area.value;let i=0,j=0;const m=Math.min(a.length,b.length);while(i<m&&a[i]===b[i])i++;while(j<m-i&&a[a.length-1-j]===b[b.length-1-j])j++;
  const L=s=>s.split('\n').length-1,from=L(a.slice(0,i)),oldN=L(a.slice(i,a.length-j))+1,head=cutp(ps,0,i),tail=cutp(ps,a.length-j,a.length),mid=b.slice(i,b.length-j);
  ps=[...head,...(mid?[[mid,head.length?head[head.length-1][1]:'_']]:[]),...tail];text=b;
  const lines=toLines(ps).slice(from,from+L(mid)+1),rows=code.querySelectorAll('.ln');const ref=rows[from+oldN]||area;for(let k=from;k<from+oldN&&rows[k];k++)rows[k].remove();for(const l of lines)code.insertBefore(lineEl(l),ref);
  info.lines=L(b)+(b&&b.endsWith('\n')?0:1);gutter();me.dirty=true;me.sure=false;me.say(W.changed);status();clearTimeout(timer);timer=setTimeout(recolor,600)}
 async function recolor(){const t=text;try{const r=await call('file_color',{token:f.id,text:t});if(ed!==me||text!==t)return;ps=pieces(t,r.runs);redraw()}catch(e){}}
 function redraw(){const want=toLines(ps);code.querySelectorAll('.ln').forEach((o,i)=>{const n=lineEl(want[i]||[]);if(n.innerHTML!==o.innerHTML)o.replaceWith(n)})}
 async function save(){if(!area)return;if(!me.dirty){leave(false);return}bs.disabled=true;me.say(W.saving);
  try{const r=await call('file_save',{token:f.id,text,sha:info.sha});if(ed!==me)return;if(r.why){me.say(r.why==='changed'?W.save_changed:W.save_no,true);return}
   info.sha=r.sha;me.dirty=me.sure=false;look_el=null;leave(false);me.say(W.saved);setTimeout(()=>me.say(''),2500)}
  catch(e){me.say(W.save_no,true)}finally{bs.disabled=false}}
 function leave(drop){clearTimeout(timer);area.remove();area=null;code.classList.remove('edit');if(drop&&me.dirty){me.dirty=me.sure=false;me.say('');got=0;text='';ps=[];code.replaceChildren()}else recolor();paintMode();status()}
 me.keys=e=>{const k=e.key.toLowerCase();if((e.ctrlKey||e.metaKey)&&k==='f'&&now==='code'){e.preventDefault();finder();return true}return false};
 if(d.both){look_el=f;show('preview');fill(first,d)}else show('code')}
addEventListener('keydown',e=>{if(dead)return;if(ed&&ed.keys&&ed.keys(e))return;if(e.key==='Escape'&&cur)shut()});

// --- files
function fileRow(f,many,src,list){const ext=extOf(f),a=el('span','pic'),t=el('span','txt'),row=el('div','row'),opens=f.id&&can!==false||f.url;
 if(src&&many&&ext!=='pdf'){const i=el('img');i.src=src;i.alt='';a.append(i)}else a.append(badge(ext));
 t.append(el('span','name',f.name),el('span','mut',about(f)+(opens?'':' · '+W.on_pc+': '+f.path)));const pick=el(opens?'button':'div','pick');pick.append(a,t);row.append(pick);
 const g=el('div','acts');if(opens){pick.title=f.name;pick.setAttribute('aria-label',W.open+': '+f.name);pick.onclick=()=>look(f,list);const b=icon(el('button','btn eye'),can===false?OPEN:EYE,W.open);b.onclick=pick.onclick;g.append(b)}
 if(f.url)g.append(link(icon(el('button','btn main'),DOWN,W.download),f.url+'?dl=1'));if(g.children.length)row.append(g);return row}
function fromText(r){const out=[];for(const b of r.content||[]){if(b.type!=='text')continue;
 const re=/^- (.+?) \(([\d.]+ [KM]B)\): (.+)(?:\n  download: (\S+))?/gm;let m;while(m=re.exec(b.text))out.push({name:m[1],size:m[2],path:m[3],url:m[4]||'',id:((m[4]||'').match(/\/file\/([a-f0-9]{64})\//)||[])[1]||''})}return out}
function showFiles(r){const files=((r._meta||{})['aiiq/files'])||fromText(r);root.replaceChildren();
 if(!files.length){root.append(el('div','mut',W.none));size();return}
 const imgs=(r.content||[]).filter(b=>b.type==='image');let k=0;
 for(const f of files){const ext=extOf(f),c=el('div',files.length>1?'card many':'card');let src=f.thumb;
  if(!src&&/^(png|jpe?g|webp|gif)$/.test(ext)&&imgs[k]){src='data:'+imgs[k].mimeType+';base64,'+imgs[k].data;k++}
  if(src&&!src.startsWith('data:image/'))src='';
  if(files.length===1&&(src||f.text||f.html||f.later||(f.cells||[]).length)){ // one file: a real look at it above its name
   const can_open=f.url||f.id,lk=el(can_open?'button':'div',src||f.later?'look':(f.cells||[]).length?'look grid':'look words');if(can_open){lk.setAttribute('aria-label',W.open+': '+f.name);lk.onclick=()=>look(f)}
   if(!src&&(f.cells||[]).length){const t=el('table');for(const r of f.cells){const tr=el('tr');for(const x of r)tr.append(el('td','',x));t.append(tr)}lk.append(t)}
   else if(src||f.later){const i=el('img');if(src)i.src=src;else i.hidden=true,lk.append(el('div','spin mid'));if(!src)i.addEventListener('load',()=>{i.hidden=false;const s=lk.querySelector('.spin');if(s)s.remove()});i.alt='';i.onload=size;lk.append(i);if(f.id&&can!==false)call('file_view',{token:f.id,page:0}).then(d=>{if(d.src)i.src=d.src;else if(!src)lk.remove()}).catch(()=>{if(!src)lk.remove();if(can===false&&src)showFiles(r)});else if(!src)lk.remove()}
   else if(f.html){const d=el('div','mini');d.inert=true;d.innerHTML=f.html;lk.classList.add('paper');lk.append(d)}
   else lk.append(el('pre','',f.text));c.append(lk)}
  c.append(fileRow(f,files.length>1,src,files));root.append(c)}
 if(files.some(f=>f.url))root.append(el('div','mut note',W.expires));shrink();size();
 if(mode==='fullscreen'&&files.length===1&&!cur)look(files[0]);
 const v=(r._meta||{})['aiiq/card'];if(v&&v!==VER)renew('file_view',(files.find(f=>f.id)||{}).id,v)}

// the look above a file's name gets lower where the program gives less height
function shrink(){const l=root.querySelector('.look');if(!l)return;l.style.maxHeight='';if(mode==='fullscreen'||!maxH)return;const over=root.getBoundingClientRect().height-maxH;if(over>0)l.style.maxHeight=Math.max(72,l.offsetHeight-over)+'px'}

// --- the live card
let live=null,timer=0,open_steps=false,open_files=false,miss=0;
// how much it shows where the program limits the height: [steps, files, steps of a working model]
const LEVELS=[[6,4,3],[5,3,3],[4,3,2],[3,2,2],[2,2,1],[2,1,1],[1,1,1],[1,1,1,1],[1,1,0,1]];let level=0; // the last ones: models on one line, one button
const span=s=>s<60?Math.floor(s)+' '+W.sec:Math.floor(s/60)+' '+W.min+(s%60>=1?' '+Math.floor(s%60)+' '+W.sec:'');
const mark=s=>{const m=el('span','mk '+s);m.append(svg({ok:OK,bad:X,wait:LIVE,skip:'M6 12h12'}[s]||SPIN));return m};
const big=n=>n>=1e6?(n/1e6).toFixed(1)+'M':n>=1000?Math.round(n/1000)+'K':String(n);
// the new look is laid over the old one: what did not change stays as it is (2026-12-20: the whole card was drawn again every
// two seconds, so it flickered and its spinners jumped)
function lay(o,n){if(o.nodeType!==n.nodeType||o.nodeName!==n.nodeName||(o.dataset&&o.dataset.k)!==(n.dataset&&n.dataset.k)){o.replaceWith(n);return}
 if(o.nodeType===3){if(o.data!==n.data)o.data=n.data;return}if(o.nodeType!==1)return;
 for(const x of[...o.attributes])if(!n.hasAttribute(x.name))o.removeAttribute(x.name);for(const x of n.attributes)if(o.getAttribute(x.name)!==x.value)o.setAttribute(x.name,x.value);
 o.onclick=n.onclick;const want=[...n.childNodes],keys=new Map([...o.children].filter(c=>c.dataset.k).map(c=>[c.dataset.k,c]));
 want.forEach((w,i)=>{const k=w.dataset&&w.dataset.k,have=k&&keys.get(k),at=o.childNodes[i];
  if(have){if(have!==at)o.insertBefore(have,at||null);lay(have,w)}else if(!at||k||at.dataset&&at.dataset.k)o.insertBefore(w,at||null);else lay(at,w)});
 while(o.childNodes.length>want.length)o.lastChild.remove()}
// One clock for every view: what the app said, plus the time since it said so (2026-12-20: each new drawing, such as the one
// beside the chat, began again at the last answer, so the two views told different times).
let seen=0;const since=()=>live&&live.state&&live.state.state!=='done'&&!live.lost&&seen?(Date.now()-seen)/1000:0;
const news=s=>{live.state=s;seen=Date.now()};
const capped=()=>!PAGE&&maxH>120&&mode!=='fullscreen'&&at===window;
// tried out of sight, so that nothing on the card jumps: the fullest look that fits
function choose(s){level=0;root.classList.remove('cap');if(!capped())return;const p=el('div','probe');p.style.width=root.clientWidth+'px';document.body.append(p);
 let fits=false;for(level=0;level<LEVELS.length;level++){p.replaceChildren(paint(s));if(fits=p.getBoundingClientRect().height+4<=maxH)break}
 level=fits?level:open_steps||open_files?0:LEVELS.length-1;p.remove();root.classList.toggle('cap',!fits);root.style.setProperty('--cap',maxH-2+'px')}
function drawLive(s){choose(s);const c=paint(s),old=root.firstElementChild;if(old&&old.classList.contains('live')&&root.children.length===1)lay(old,c);else root.replaceChildren(c);size()}
// something was opened on the card: where it has no room for that, it goes on beside the chat
function more_(fn){fn();drawLive(live.state);if(root.classList.contains('cap')&&modes.includes('fullscreen'))beside()}
// between two answers the clocks go on by themselves
let at=window; // the window the live view is in: its own page, or the small one that stays on top
function clock(){if(!live||!live.state||cur||at.document.hidden||dead)return;const d=since();if(d<.2)return;
 for(const x of root.querySelectorAll('[data-s]')){const t=x.dataset.f?dots([x.dataset.f,span(+x.dataset.s+d)]):span(+x.dataset.s+d);if(x.textContent!==t)x.textContent=t}}
const beat=setInterval(clock,250);
// the card scrolls away with the chat: beside it, or in a small window above all others, it stays in sight
const side=()=>mode==='fullscreen'||at!==window;
const beside=()=>{const no=()=>{noside=true;if(live&&live.state)drawLive(live.state)};return ask('ui/request-display-mode',{mode:'fullscreen'}).then(r=>r&&r.mode==='fullscreen'?setMode(r.mode):no()).catch(no)};
// The page's small window (2026-12-23: "it does not work in the built-in browsers"). A real browser has one that stays above all
// others. The browsers inside programs (ChatGPT, Codex, Claude, VS Code) have none, or say they have and show nothing, and one
// of them calls itself Chrome - so it counts only when it really draws. Else a window of its own, else the app on this computer
// opens one (aiiq_connect.py _window), and when nothing did, the page says so and what helps.
const SMALL=PAGE&&/[?&]small=1/.test(location.search),pip=PAGE&&!SMALL&&self===top&&!(matchMedia('(pointer:coarse)').matches&&innerWidth<760);let noside=false,pip_no=false;
let stays='documentPictureInPicture'in window&&((navigator.userAgentData||{}).brands||[]).some(b=>!/chromium|not.*brand|webview|electron/i.test(b.brand))&&!/electron|codex|chatgpt|claude|vscode|cursor/i.test(navigator.userAgent);
const nap=ms=>new Promise(r=>setTimeout(r,ms));
const drawn=w=>Promise.race([new Promise(r=>w.requestAnimationFrame(()=>w.requestAnimationFrame(()=>r(w.innerWidth>0&&w.innerHeight>0)))),nap(1500).then(()=>false)]);
async function small(){pip_no=false;if(stays)try{return await above()}catch(e){stays=false}
 const u=location.origin+location.pathname.replace(/[a-f0-9]{64}$/,x=>live.token||x);let w=null;try{w=window.open(u+'?small=1','aiiq-live','popup,width=430,height=660')}catch(e){}
 if(w){await nap(700);let tab=false;try{tab=w.closed||w.innerWidth>900}catch(e){}if(!tab)return;try{w.close()}catch(e){}}
 try{if((await fetch(u+'/window',{method:'POST'})).ok)return}catch(e){}
 pip_no=true;if(live.state)drawLive(live.state)}
async function above(){const w=await new Promise((ok,no)=>{let late=false;const t=setTimeout(()=>{late=true;no()},2500);documentPictureInPicture.requestWindow({width:430,height:600}).then(x=>{clearTimeout(t);late?x.close():ok(x)},no)}),d=w.document;
 if(!await drawn(w)){try{w.close()}catch(e){}throw 0}
 d.documentElement.lang=document.documentElement.lang;d.documentElement.dir=document.documentElement.dir;d.documentElement.className='side';d.title=document.title;
 for(const s of document.querySelectorAll('style'))d.head.append(s.cloneNode(true));d.body.append(root,V);const move=to=>{clearTimeout(timer);at.clearTimeout(timer);at=to;if(live.state)drawLive(live.state);tick()};
 // a window that ends without saying so (a crash, a browser that ends) must not take the view with it
 w.setInterval(clock,250);let back=()=>{back=()=>{};clearInterval(eye);document.body.prepend(root,V);move(window)};const eye=setInterval(()=>w.closed&&back(),1000);w.addEventListener('pagehide',()=>back());move(w)}
// the pages a step found, as in the app's own chat: a line of sites, opened it shows a card for each
const shown=new Set(),hostOf=u=>{try{return new URL(u).hostname.replace(/^www\./,'')}catch(e){return u}};
const site=h=>{const i=el('span','site',h[0].toUpperCase());let n=0;for(const c of h)n=(n*31+c.charCodeAt(0))%360;i.style.background='hsl('+n+' 48% 42%)';i.title=h;return i};
function pagesOf(x,inner){x={...x,web:x.web.slice().reverse()};const w=el(inner?'span':'div','web'),on=shown.has(x.id),hosts=[...new Set(x.web.map(p=>hostOf(p.url)))],b=el('button','sites');w.dataset.k='web';b.setAttribute('aria-expanded',on);
 for(const h of hosts.slice(0,5))b.append(site(h));b.append(el('span','lg',W.sources.replace('{n}',x.web.length)),el('span','sm',W.pages.replace('{n}',x.web.length)),svg(on?UP:DN));b.onclick=()=>more_(()=>on?shown.delete(x.id):shown.add(x.id));w.append(b);
 if(on){const g=el('div','found');for(const p of x.web){const c=el('button','src'),h=el('span','sh');h.append(site(hostOf(p.url)),el('span','mut',hostOf(p.url)));if(p.read)h.append(el('span','read',W.read));
  c.append(h,el('b','',p.title||p.url));if(p.text)c.append(el('span','mut two',p.text));c.onclick=()=>go(p.url);g.append(c)}if(inner)w.grid=g;else w.append(g)}return w}
// one model at work: what it does now, its last steps (all of them when opened), the pages it found and the files it wrote
function modelOf(m,id,s){const r=el('div','sub '+m.state),st=m.state,busy=st==='busy',all=shown.has(id+'t'),tr=m.trail||[],w=el('div','txt'),h=el('div','sh2'),tm=el('span','mut t',m.secs?span(m.secs+(busy?since():0)):'');r.dataset.k=id;
 if(busy&&m.secs)tm.dataset.s=m.secs;h.append(el('b','',m.model||m.name));if(m.name&&m.model&&m.name!==m.model)h.append(el('span','mut one',m.name));h.append(tm);w.append(h);
 const tg=el('div','tags');if(m.kind)tg.append(el('span','tag',m.kind));if(m.reporting)tg.append(el('span','tag hot',W.reporting));if(m.tokens)tg.append(el('span','mut',W.tokens.replace('{n}',big(m.tokens))));if(tg.children.length&&!LEVELS[level][3])w.append(tg);
 if(st==='wait'&&m.after&&m.after.length)w.append(el('span','mut one',W.waits.replace('{list}',m.after.join(', '))));if(m.why){const y=el('span','mut two',m.why);y.title=m.why;w.append(y)}
 if(!tr.length&&(m.now||m.steps))w.append(el('span','mut one',dots([m.now,m.steps?W.steps.replace('{n}',m.steps):''])));
 const rows=(all?tr:busy&&LEVELS[level][2]?tr.slice(-LEVELS[level][2]):[]).slice().reverse();if(rows.length){const o=el('ul','trail');o.dataset.k='trail';rows.forEach((t,i)=>{const l=el('li');const q=el('span','mut one',short(t.what));q.title=t.what;l.append(mark(t.state),el('b','',t.label),q);o.append(l)});w.append(o)}
 if(busy&&m.mind&&LEVELS[level][2]&&!LEVELS[level][3]){const mk=id+'mind',on=shown.has(mk),b=el('button','mind'),h=el('b','',W.thoughts),f=el('span','flow');b.dataset.k='mind';b.setAttribute('aria-expanded',on);b.style.setProperty('--n',LEVELS[level][2]>2?3:LEVELS[level][2]);h.append(svg(on?UP:DN));f.append(el('span','',m.mind));b.append(h,f);b.onclick=()=>more_(()=>on?shown.delete(mk):shown.add(mk));w.append(b)}
 const bar=el('div','chips');bar.dataset.k='chips';let grid=null;
 if(tr.length){const b=el('button','chip');b.dataset.k='st';b.setAttribute('aria-expanded',all);b.append(el('span','',W.steps.replace('{n}',Math.max(m.steps||0,tr.length))),svg(all?UP:DN));b.onclick=()=>more_(()=>all?shown.delete(id+'t'):shown.add(id+'t'));bar.append(b)}
 if(m.web&&m.web.length){const p=pagesOf({id:id+'w',web:m.web},true);grid=p.grid;bar.append(p)}
 for(const f of(m.files||[]).slice().reverse()){const c=s.files.find(y=>y.path===f);if(!c)continue;const b=el('button','chip file');b.dataset.k=f;b.title=c.name;b.append(badge(extOf(c)),el('span','one',c.name));b.onclick=()=>look(c,newest(s));bar.append(b)}
 if(bar.children.length&&(!LEVELS[level][3]||all||grid))w.append(bar);if(grid){grid.dataset.k='grid';w.append(grid)}r.append(mark(st),w);return r}
// what the members told each other and the extra tasks they found: one line, opened it shows all of it
function talkOf(x){const id=x.id+'talk',on=shown.has(id),w=el('div','talk');w.dataset.k='talk';const b=el('button','chip');b.setAttribute('aria-expanded',on);b.append(svg(TALK),el('span','',dots([x.talk.length?W.messages.replace('{n}',x.talk.length):'',x.jobs.length?W.tasks.replace('{n}',x.jobs.length):''])),svg(on?UP:DN));b.onclick=()=>more_(()=>on?shown.delete(id):shown.add(id));w.append(b);
 if(on){for(const m of x.talk.slice().reverse()){const d=el('div','msg');d.append(el('b','',m.from+' → '+(m.to||W.all)),el('span','mut',m.text));w.append(d)}for(const j of x.jobs){const d=el('div','job');d.append(mark(j.state),el('span','',j.text),el('span','mut',j.who));w.append(d)}}return w}
const TALK='M4 5h16v11H9l-5 4zM8 9h8M8 12h5';
const newest=s=>s.files.slice().reverse();
// what a step works on, short: an address without its tail, a model without its maker, a path's last part (all of it on hover)
const short=w=>{if(/^https?:/.test(w)){try{const u=new URL(w),p=decodeURI(u.pathname).replace(/\/$/,'');return u.hostname.replace(/^www\./,'')+p}catch(e){return w}}
 return w.split(', ').map(x=>/^[a-z]+:[\w.-]+\/\S+$/.test(x)?x.split('/').pop():/^[A-Za-z]:\\/.test(x)?x.split('\\').pop():x).join(', ')};
const KINDS={web:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M3 12h18M12 3c2.5 2.7 3.6 5.7 3.6 9s-1.100 6.300-3.600 9c-2.500-2.700-3.600-5.700-3.600-9S9.500 5.700 12 3',file:'M14 3H6v18h12V7zM14 3v4h4',doc:'M14 3H6v18h12V7zM14 3v4h4M9 12h6M9 16h6',run:'M5 7l5 5-5 5M12 17h7',
 model:'M12 3l2.200 6.800L21 12l-6.800 2.200L12 21l-2.200-6.800L3 12l6.800-2.200z',browser:'M3 5h18v14H3zM3 9.500h18',info:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 11v5M12 8v.01',tool:'M14.500 6.500a4 4 0 0 0-5 5L4 17l3 3 5.500-5.500a4 4 0 0 0 5-5L15 12l-3-3z',media:'M4 5h16v14H4zM4 16l5-5 4 4 2-2 5 4',send:'M21 3 10 14M21 3l-7 18-4-7-7-4z'};
// what is folded away and what opens it: the same button folds it again, in the chat, beside it, in the small window, in the browser
const fold=(open,what,fn,c)=>{const b=el('button','more'+(c||''));b.setAttribute('aria-expanded',open);b.append(el('span','',open?W.less:dots([W.show_all,what])),svg(open?UP:DN));b.onclick=()=>more_(fn);return b};
function paint(s){const c=el('div','card live '+s.state),h=el('div','lhead'),t=el('div','txt'),lim=LEVELS[level];
 const sum=W.steps.replace('{n}',s.count),m=el('div','mut meta'),ck=el('span','',dots([sum,span(s.secs+since())]));if(s.state!=='done'){ck.dataset.s=s.secs;ck.dataset.f=sum}
 m.append(el('b','sw '+s.state,W['live_'+s.state]),ck);t.append(el('div','name',s.title),m);const lg=el('span','logo'),li=el('img');li.alt='';li.onerror=()=>li.remove();li.src=C.logo;lg.append(li,el('span','dot '+s.state));h.append(lg,t,el('span','pill '+s.state,W['live_'+s.state]));c.append(h);
 if(live.small&&!side()){h.classList.add('only');return c}
 // 2026-12-21 ("group the steps, let them open and close"): equal kinds of work in a row are one group with its count, its
 // names and its time; opened it shows every step. A step with models or pages at work stays on its own row.
 const steps=s.steps,groups=[];for(const x of steps){const g=groups[groups.length-1],alone=(x.sub||[]).length||(x.web||[]).length;
  if(g&&!alone&&!g.alone&&g.kind===x.kind)g.m.push(x);else groups.push({kind:x.kind,alone,m:[x]})}
 const list=el('ol','steps'),n=open_steps?groups.length:lim[0],gs=groups.slice(-n),rest=s.count-gs.reduce((a,g)=>a+g.m.reduce((c,x)=>c+x.n,0),0);list.dataset.k='steps';
 const row=(x,li)=>{const b=el('div','txt'),l=el('div','st'),name=el('b','');name.append(svg(KINDS[x.kind]||KINDS.tool,'kd'));name.append(el('span','',x.label));if(x.n>1)name.append(el('span','mut x','×'+x.n));const sb=x.sub||[];if(sb.length>1)name.append(el('span','mut x',sb.filter(m=>m.state==='ok').length+'/'+sb.length));l.append(name);
  const w=short(x.what||'');if(w&&!((x.sub||[]).length&&x.sub.every(m=>w.includes(m.model)||m.name&&w.includes(m.name)))){const q=el('span','mut what',w);q.title=x.what;l.append(q)}
  const secs=el('span','mut t',x.secs>=1?span(x.secs+(x.state==='busy'?since():0)):'');if(x.state==='busy')secs.dataset.s=x.secs;l.append(secs);b.append(l);
  (x.sub||[]).forEach((m,i)=>b.append(modelOf(m,x.id+'m'+i,s)));if(((x.talk||[]).length||(x.jobs||[]).length)&&!lim[3])b.append(talkOf(x));
  if(x.web&&x.web.length)b.append(pagesOf(x));
  li.append(mark(x.state),b);return li};
 // the newest work on top, the first step at the bottom (the user's choice)
 for(const g of gs.slice().reverse()){const x=g.m[g.m.length-1];if(g.m.length===1){const li=row(x,el('li',x.state));li.dataset.k=x.id;list.append(li);continue}
  const id='g'+g.m[0].id,on=shown.has(id),st=g.m.some(y=>y.state==='busy')?'busy':g.m.some(y=>y.state==='bad')?'bad':'ok',li=el('li',st+' grp'+(on?' on':'')),b=el('div','txt'),l=el('button','st gt'),name=el('b','');li.dataset.k=id;
  const labels=[...new Set(g.m.map(y=>y.label))],cnt=g.m.reduce((a,y)=>a+y.n,0),secs=g.m.reduce((a,y)=>a+(y.secs||0),0);
  name.append(svg(KINDS[g.kind]||KINDS.tool,'kd'),el('span','',labels.slice(0,2).join(' · ')),el('span','mut x','×'+cnt));l.append(name);
  const what=[...new Set(g.m.map(y=>short(y.what||'')).filter(Boolean))],q=el('span','mut what',st==='busy'?short(x.what||''):what.slice(-3).reverse().join(', ')+(what.length>3?' …':''));q.title=what.join('\n');l.append(q);
  const t=el('span','mut t',secs>=1?span(secs+(st==='busy'?since():0)):'');if(st==='busy')t.dataset.s=secs;l.append(t,svg(on?UP:DN,'chev'));
  l.setAttribute('aria-expanded',on);l.onclick=()=>more_(()=>on?shown.delete(id):shown.add(id));b.append(l);
  if(on){const o=el('ol','steps inner');o.dataset.k='in';for(const y of g.m.slice().reverse()){const i=row(y,el('li',y.state));i.dataset.k=y.id;o.append(i)}b.append(o)}
  li.append(mark(st),b);list.append(li)}
 const older=W.earlier.replace('{n}',rest);if(open_steps&&rest>0){const li=el('li');li.dataset.k='older';li.append(el('span','mut older',older));list.append(li)}
 if(open_steps?groups.length>LEVELS[0][0]:rest>0){const li=el('li',open_steps?'fold':'');li.dataset.k='more';li.append(fold(open_steps,older,()=>{open_steps=!open_steps}));list.append(li)}
 if(!s.steps.length&&s.state!=='done'){const li=el('li');li.dataset.k='none';li.append(mark('busy'),el('div','mut',W.live_none));list.append(li)}
 c.append(list);
 if(s.files.length){const g=el('div','lfiles');g.dataset.k='files';const fs=newest(s),most=open_files?fs.length:lim[1];for(const f of fs.slice(0,most)){const d=el('div','many');d.dataset.k=f.path;d.append(fileRow(f,true,'',fs));g.append(d)}
  if(open_files?fs.length>LEVELS[0][1]:fs.length>most){const b=fold(open_files,W.more_files.replace('{n}',fs.length-most),()=>{open_files=!open_files},' all');b.dataset.k='more';g.append(b)}c.append(g)}
 const f=el('div','lfoot');f.dataset.k='foot';
 if(!PAGE&&!side()&&!noside&&modes.includes('fullscreen')&&s.state!=='done'){const b=icon(el('button','btn main'),SIDE,W.side);b.dataset.k='side';b.onclick=beside;f.append(b)}
 if(!PAGE&&mode==='inline'&&modes.includes('pip')&&s.state!=='done'){const b=icon(el('button','btn'),SIDE,W.pip);b.dataset.k='float';b.onclick=()=>ask('ui/request-display-mode',{mode:'pip'}).then(r=>setMode(r&&r.mode)).catch(()=>{});f.append(b)}
 if(pip&&!side()&&s.state!=='done'){const b=icon(el('button','btn main'),SIDE,W.pip);b.dataset.k='pip';b.onclick=()=>{b.disabled=true;small().finally(()=>{b.disabled=false})};f.append(b);
  if(pip_no){const h=el('div','hint'),c=el('button','btn',W.copy);h.dataset.k='hint';h.setAttribute('role','status');c.onclick=()=>navigator.clipboard.writeText(location.href).then(()=>{c.textContent=W.copied},()=>{c.textContent=W.copy_no});h.append(el('span','mut',W.pip_no),c);f.append(h)}}
 if(live.url&&!PAGE&&!(lim[3]&&f.children.length)){const b=link(icon(el('button','btn'),LIVE,W.follow),live.url);b.dataset.k='page';f.append(b)}
 if(f.children.length)c.append(f);
 return c}
async function tick(){at.clearTimeout(timer);if(dead)return;if(cur){timer=at.setTimeout(tick,3000);return}
 try{let s=PAGE?await fetch((live.token?'./'+live.token:'')+'?json=1',{headers:{'ngrok-skip-browser-warning':'1'},cache:'no-store'}).then(r=>{if(r.status===404)throw{gone:1};return r.json()}):await call('live_view',{token:live.token,have:live.state&&live.state.ver||''});
  if(dead)return;const v=s.card;miss=0;if(s.same)s=live.state;else{news(s);live.lost=false;if(!cur)drawLive(s)}live.tries=0;if(live.lost){live.lost=false;if(!cur)drawLive(s)}live.after=s.state==='done'?(live.after||0)+1:0;
  // where it stays open, the view goes on with the conversation's next task
  if(s.next&&side()||s.next&&PAGE){live.url=live.url&&live.url.replace(/[a-f0-9]{64}$/,s.next);live.token=s.next;live.after=0;live.state={...s,ver:''};open_steps=open_files=false;timer=at.setTimeout(tick,300);return}
  // a finished task may go on later: it is asked about for hours, but seldom
  if(live.after<(s.next?4:400))timer=at.setTimeout(tick,s.state==='busy'?2000:s.state==='wait'?3500:live.after<24?2500:live.after<60?15000:120000);
  if(v&&v!==VER)renew('live_view',live.token,v)}
 catch(e){if(can===false&&!PAGE||e&&e.gone){if(live.state&&live.state.state!=='done')lost();
  // a chat that was just opened again: its program may still be starting the connection (VS Code), so it is asked a few times more
  const w=e&&e.gone?0:[3000,8000,20000,45000][live.tries||0];if(w){live.tries=(live.tries||0)+1;timer=at.setTimeout(()=>{can=null;tick()},w)}return}
  // 2026-12-20: with the connection gone the card said "Thinking" for ever and its clock ran on
 if(++miss===4&&live.state&&live.state.state!=='done')lost();if(miss<400)timer=at.setTimeout(tick,Math.min(miss<40?20000:120000,3000*miss))}}
function lost(){live.lost=true;root.querySelectorAll('.steps>li').forEach(x=>x.dataset.k==='none'&&x.remove());const f=root.querySelector('.lhead .pill');if(f){f.textContent=W.snapshot;f.className='pill'}root.querySelectorAll('.sw').forEach(x=>{x.textContent=W.snapshot;x.className='sw'});root.querySelectorAll('.card.live').forEach(x=>x.classList.remove('busy','wait'));root.querySelectorAll('.mk.busy').forEach(x=>x.classList.add('still'));root.querySelectorAll('.dot').forEach(x=>x.className='dot');const b=root.querySelector('.lfoot .btn');if(b)b.classList.add('main');size()}
// The card of a tool that is still at work (VS Code draws it at once): it asks for its place by what the tool was asked
let probing=0;async function probe(input,n){if(dead||live||KIND!=='live')return;try{const d=await call('live_view',{token:'',input});if(live||dead)return;if(d&&d.live){live=d.live;tick();return}}catch(e){if(can===false)return}
 if(n<40)probing=setTimeout(()=>probe(input,n+1),n<8?500:3000)}
function showLive(r){clearTimeout(probing);const now=((r._meta||{})['aiiq/live'])||null;if(!now&&live&&live.token)return tick();live=now;if(live&&!live.state){tick();return}
 if(!live){const m=((r.content||[]).map(b=>b.text||'').join('\n')).match(/(https:\/\/\S+\/live\/([a-f0-9]{64}))/);if(!m){root.replaceChildren(el('div','mut',W.none));size();return}live={url:m[1],token:m[2]}}
 if(live.state){seen=live.seen||Date.now();drawLive(live.state)}tick()}

// A program keeps the copy of the card it once got, Claude even after an update of the app. So an older card fetches the new
// one and lets it take its place, in the same frame and with what is shown now; when that is not allowed, it stays as it is.
async function renew(tool,token,v){if(dead||cur||at!==window||tried===v)return;tried=v;
 if(PAGE){location.replace((live.token?'./'+live.token:location.pathname)+location.search);return}
 let h='';try{for(let i=0,n=1;i<n;i++){const d=await call(tool,{token:token||'',part:'card'+i});if(!d.text||d.card===VER)return;h+=d.text;n=d.pieces}}catch(e){return}
 const css=document.getElementById('aiiq-css'),mine=document.getElementById('aiiq-js'),D=document.documentElement;if(dead||cur||!css||!mine){tried='';return}
 const doc=new DOMParser().parseFromString(h,'text/html'),was=css.textContent,r=doc.getElementById('r'),b=doc.getElementById('v'),js=document.createElement('script');
 js.id='aiiq-js';if(mine.nonce)js.nonce=mine.nonce;js.textContent=doc.getElementById('aiiq-js').textContent;
 dead=true;clearTimeout(timer);self.aiiq={id:id+1000,can,hc:{...hc,displayMode:mode},last:live?{_meta:{'aiiq/live':{...live,seen,after:0}}}:last};
 css.textContent=doc.getElementById('aiiq-css').textContent;root.replaceWith(r);V.replaceWith(b);mine.replaceWith(js);
 if(self.aiiq.ver){ro.disconnect();clearInterval(beat);D.lang=doc.documentElement.lang;D.dir=doc.documentElement.dir;return}
 dead=false;css.textContent=was;r.replaceWith(root);b.replaceWith(V);js.replaceWith(mine);if(live)tick()}

const show=r=>{last=r;KIND==='live'?showLive(r):showFiles(r)};
const again=()=>{if(cur)fit();else if(live&&live.state&&!live.lost)drawLive(live.state);else{shrink();size()}};
// one place for every change between the chat and the side, whoever asked for it
function setMode(m){if(!m)return;const was=mode;mode=m;document.documentElement.classList.toggle('side',KIND==='live'&&m==='fullscreen');if(was===m)return;sized='';if(m!=='fullscreen'&&maxH>120)open_steps=open_files=false;
 if(m!=='fullscreen'&&cur&&wide){wide=false;shut();if(!cur)return}again();if(live&&live.token)tick()}
const ctx=c=>{if(!c)return;hc={...hc,...c};const D=document.documentElement;if(c.theme)D.classList.toggle('dark',c.theme==='dark');if(c.availableDisplayModes)modes=c.availableDisplayModes;
 if(c.deviceCapabilities)D.classList.toggle('touch',!!c.deviceCapabilities.touch);if(c.safeAreaInsets)for(const k of['top','right','bottom','left'])D.style.setProperty('--s'+k[0],(+c.safeAreaInsets[k]||0)+'px');
 const was=maxH;if(c.containerDimensions)maxH=+c.containerDimensions.maxHeight||0;if(c.displayMode&&c.displayMode!==mode)setMode(c.displayMode);else if(was!==maxH)again()};
// a new width breaks the lines anew: the card is fitted and its height told again
let wd=0,rq=0;const ro=new ResizeObserver(()=>{if(PAGE)return;cancelAnimationFrame(rq);rq=requestAnimationFrame(()=>{const w=document.documentElement.clientWidth;if(w!==wd){wd=w;again()}else size()})});ro.observe(document.body);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&live&&(PAGE||live.token))tick()});
if(PAGE){if(SMALL){mode='fullscreen';document.documentElement.classList.add('side');if(outerWidth>560)try{resizeTo(430,660)}catch(e){}}live={url:''};news(PAGE);drawLive(PAGE);tick()}
else{addEventListener('message',e=>{if(dead||e.source!==parent)return;const m=e.data;if(!m||m.jsonrpc!=='2.0')return;
 if(m.id!=null&&!m.method){const w=wait[m.id];if(w){delete wait[m.id];m.error?w[1](m.error):w[0](m.result)}return}
 if(m.method==='ui/notifications/tool-result')show(m.params||{});
 else if(m.method==='ui/notifications/tool-input')probe((m.params||{}).arguments||{},0);
 else if(m.method==='ui/notifications/host-context-changed')ctx(m.params);
 else if(m.method==='ui/resource-teardown'){clearTimeout(timer);if(m.id!=null)send({id:m.id,result:{}})}
 else if(m.id!=null)send(m.method==='ping'?{id:m.id,result:{}}:{id:m.id,error:{code:-32601,message:'Method not found'}})});
if(boot){try{can=boot.can;ctx(boot.hc);show(boot.last);boot.ver=VER}catch(e){dead=true;throw e}}
else ask('ui/initialize',{protocolVersion:'2026-01-26',appInfo:{name:'AI IQ 300',version:'1'},appCapabilities:{availableDisplayModes:KIND==='live'?['inline','fullscreen','pip']:['inline','fullscreen']}})
 .then(r=>{hc.host=r&&r.hostInfo&&r.hostInfo.name||'';ctx(r&&r.hostContext);send({method:'ui/notifications/initialized',params:{}});size()}).catch(()=>{})}
})();
