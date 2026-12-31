/* ---------- 1.6: Page view, editing on the finished page ----------
   The page is drawn in a shadow root by the same functions that write the saved file (OUT, slideHtml), then each piece of
   text on it is tied to the field it came from. Typing changes the field; everything else (undo, save, the size gauge)
   works as in Blocks view. The side panel holds the fields of the selected block, from the same forms Blocks view uses. */
var PG=null,PGIMG=null;
var PG_SEED={
  heading:{text:'New heading'},text:{html:'<p>Start typing here.</p>'},markdown:{md:'Start typing here.'},
  callout:{title:'Worth knowing',text:'One or two sentences the reader should not miss.'},
  table:{rows:[['Item','Amount','Status'],['First','100','[[Done|good]]'],['Second','60','[[Waiting|caution]]']]},
  chart:{title:'Chart title',rows:[['Month','This year','Last year'],['Jan','120','90'],['Feb','150','110'],['Mar','140','125'],['Apr','190','130']]},
  collapsible:{items:[{summary:'A question readers ask',body:'The answer, shown when they open it.'}]},
  checklist:{items:[{text:'First thing',done:true},{text:'Next thing',done:false}]},
  stats:{items:[{value:'42',label:'first figure',note:''},{value:'$1.2M',label:'second figure',note:''},{value:'87%',label:'third figure',note:''}]},
  cards:{numbered:true,items:[{title:'First option',body:'One line about it.',tags:[{text:'Recommended',tone:'good'}]},{title:'Second option',body:'One line about it.',tags:[]}]},
  steps:{items:[{when:'This week',title:'First step',body:'What happens.'},{when:'Next month',title:'Second step',body:'What happens.'}]},
  flow:{end:true,items:[{title:'Start',body:'What comes in'},{title:'Middle',body:'What happens'},{title:'Finish',body:'What comes out'}]},
  bars:{items:[{label:'First',value:'100',note:'',tone:'good'},{label:'Second',value:'60',note:'',tone:'caution'},{label:'Third',value:'35',note:''}]},
  compare:{items:[{title:'For',body:'- A reason\n- Another reason',tone:'good'},{title:'Against',body:'- A concern\n- Another concern',tone:'bad'}]},
  copy:{text:'Text the reader can copy in one click.'},quote:{text:'Something worth repeating.',cite:'Who said it'},
  sources:{items:[{title:'Name of the source',url:'https://example.com',accessed:'',group:'',note:''}]},
  slide:{title:'Slide title',subtitle:'One line that says why it matters'}};
var PG_ITEM={checklist:function(){return {text:'New item',done:false};},stats:function(){return {value:'0',label:'new figure',note:''};},cards:function(){return {title:'New card',body:'One line about it.',tags:[]};},
  steps:function(){return {when:'When',title:'New step',body:'What happens.'};},flow:function(){return {title:'New box',body:'What happens'};},
  bars:function(b){return {label:'New bar',value:String(Math.round(Math.max.apply(null,b.items.map(function(i){return barNum(i.value);}).concat(0))/2)||10),note:''};},
  compare:function(){return {title:'Another side',body:'- A point',tone:'neutral'};},collapsible:function(){return {summary:'Another question',body:'Its answer.'};},
  sources:function(){return {title:'Another source',url:'https://example.com',accessed:'',group:'',note:''};}};
var PG_NOUN={checklist:'item',stats:'tile',cards:'card',steps:'step',flow:'box',bars:'bar',compare:'column',collapsible:'question',sources:'source'};
var PG_BOX={checklist:'.checks>li',stats:'.stat',cards:'.cards>li',steps:'.steps>li',flow:'.flow>li',bars:'.br',compare:'.cmpc',collapsible:'details',images:'figure'};
var PG_CSS=__PAGE_VIEW_CSS__;

function pageView(){return !!PG&&PG.mode==='page';}
function pgStart(){
  PG={mode:'blocks',host:$('pgc'),scroll:$('pgs'),inner:$('pgi'),bar:$('pgbar'),side:$('pgside'),sel:null,item:-1,own:0,timer:0,css:'',cache:new Map(),urls:new Map(),rt:new Map()};
  PG.root=PG.host.attachShadow({mode:'open'});
  var r=PG.root;
  r.addEventListener('input',function(e){
    var el=e.target;if(!el.__set)return;PG.own=1;el.__set(el);touch();PG.own=0;pgBar();clearTimeout(PG.st);
    PG.st=setTimeout(function(){if(!PG.side.contains(document.activeElement))pgInspect();},500);});
  r.addEventListener('focusin',function(e){var el=e.target;if(el.__raw!=null&&el.textContent!==el.__raw)el.textContent=el.__raw;});
  r.addEventListener('focusout',function(e){var el=e.target;if(el.__raw!=null||el.__redraw)setTimeout(function(){if(pageView())pgPaint();},0);});
  r.addEventListener('pointerdown',pgDown);
  r.addEventListener('paste',pgPaste);
  r.addEventListener('click',function(e){
    var a=e.target.closest('a,summary,label');if(a)e.preventDefault();
    var t=e.target.closest('[data-tab]');if(t&&+t.dataset.tab!==cur){cur=+t.dataset.tab;PG.sel=null;insertAt=null;render();PG.scroll.scrollTop=0;return;}
    var s=e.target.closest('summary');if(s&&s.parentNode.classList.contains('cdata'))s.parentNode.open=!s.parentNode.open;
    var li=e.target.closest('.checks>li');if(li&&li.__i!=null&&!e.target.closest('[contenteditable]')){var b=pgBlock(li.closest('.pgb').__id);b.items[li.__i].done=!b.items[li.__i].done;touch();render();}
  });
  r.addEventListener('keydown',pgKey);
  PG.scroll.addEventListener('scroll',pgPlace,{passive:true});
  new ResizeObserver(function(){PG.host.style.setProperty('--u',Math.max(3,Math.min((PG.host.clientWidth-80)/100,(PG.scroll.clientHeight-130)/56.25))+'px');pgPlace();}).observe(PG.scroll);
  $('blocks').addEventListener('focusin',function(e){var c=e.target.closest('[data-id]');if(c)PG.last=c.getAttribute('data-id');});
  $('view-seg').addEventListener('click',function(e){var m=e.target.getAttribute('data-view');if(m)pgMode(m,1);});
  $('pgpanel').addEventListener('click',function(){$('pgpanel').textContent=document.body.classList.toggle('pg-sheet')?'Close':'Panel';});
  new ResizeObserver(function(){document.documentElement.style.setProperty('--barh',document.querySelector('.bar').offsetHeight+'px');pgPlace();}).observe(document.querySelector('.bar'));
  window.addEventListener('keydown',function(e){
    if(!pageView()||previewing||!PG.sel||PG.sel==='@top'||(e.key!=='Delete'&&e.key!=='Backspace')||!$('picker').hidden)return;
    var f=document.activeElement,a=PG.root.activeElement;if((a&&a.__set)||(f&&f!==document.body&&f!==PG.host&&f!==PG.scroll))return;
    e.preventDefault();flush();var i=pgIdx(PG.sel);PG.sel=null;removeBlock(i);notice('Deleted. Ctrl+Z brings it back.','good');});
  var want='';try{want=localStorage.getItem('hx-view')||'';}catch(x){}
  pgMode(want==='blocks'||(want!=='page'&&window.innerWidth<900)?'blocks':'page');
}
/* Changing view keeps your place: the block you were working on, or else the first one in sight. */
function pgPlaceNow(){
  if(!doc||previewing)return null;var a,f,top=document.querySelector('.bar').getBoundingClientRect().bottom;
  if(pageView()){
    if(PG.sel&&PG.sel!=='@top')return {id:PG.sel,sel:1};
    top=PG.scroll.getBoundingClientRect().top;if(PG.scroll.scrollTop<40)return null;
    f=pgBlocks().concat(pgBlocks(1)).filter(function(e){return e.getBoundingClientRect().bottom>top+40;}).sort(function(x,y){return x.getBoundingClientRect().top-y.getBoundingClientRect().top;})[0];
    return f?{id:f.__id}:null;
  }
  a=PG.last&&document.querySelector('[data-id="'+PG.last+'"]');
  if(a){f=a.getBoundingClientRect();if(EMBED&&!EMBED.fit||f.bottom>top&&f.top<window.innerHeight)return {id:PG.last,sel:1};}
  if(EMBED&&!EMBED.fit||document.scrollingElement.scrollTop<40)return null;
  f=[].slice.call(document.querySelectorAll('#blocks>[data-id]')).find(function(e){return e.getBoundingClientRect().bottom>top+40;});
  return f?{id:f.getAttribute('data-id')}:null;
}
function pgPlaceBack(p){
  if(!p||pgIdx(p.id)<0)return;var e;
  if(pageView()){if(p.sel)pgSelect(p.id);e=pgEl(p.id);if(e)PG.scroll.scrollTop+=e.getBoundingClientRect().top-PG.scroll.getBoundingClientRect().top-(p.sel?64:16);return;}
  e=document.querySelector('[data-id="'+p.id+'"]');if(!e)return;
  e.style.scrollMarginTop=document.querySelector('.bar').offsetHeight+14+'px';e.scrollIntoView({block:'start'});
  if(p.sel){PG.last=p.id;e.classList.add('here');setTimeout(function(){e.classList.remove('here');},1600);}
}
/* Page view borrows the parts of the Blocks page that belong to the whole document: tabs, AI Notes, the log */
function pgMode(m,keep){
  var on=m==='page',main=document.querySelector('main'),d=$('pgdoc'),place=PG.mode!==m?pgPlaceNow():null;PG.mode=m;
  document.body.classList.toggle('pg-page',on);document.body.classList.remove('pg-sheet');$('pgpanel').textContent='Panel';
  document.querySelectorAll('#view-seg button').forEach(function(b){b.setAttribute('aria-pressed',b.getAttribute('data-view')===m?'true':'false');});
  var mb=document.querySelector('.metabar'),pr=document.querySelector('.promo'),w=$('welcome');
  if(on){d.append($('doc-title'),$('doc-sub'),$('tabstrip'),mb);if(pr)d.append(pr);if(w)PG.scroll.prepend(w);}
  else{main.prepend($('doc-title'),$('doc-sub'),mb);if(w)$('blocks').before(w);$('blocks').before($('tabstrip'));if(pr)main.append(pr);PG.cache.clear();PG.root.replaceChildren();PG.css='';PG.side.removeAttribute('data-id');$('pgblk').textContent='';}
  if(keep)try{localStorage.setItem('hx-view',m);}catch(x){}
  if(previewing)setPreview(false);PG.sel=null;if(doc)render();
  pgPlaceBack(place);if(EMBED&&EMBED.channel&&!EMBED.asked)embedReply('view',{value:m});
}
function pgBlock(id){var r=null;doc.tabs.forEach(function(t){t.blocks.forEach(function(b){if(b.id===id)r=b;});});return r;}
function pgIdx(id){return B().findIndex(function(b){return b.id===id;});}
function pgEl(id){var f=null;PG.root.querySelectorAll('.pgb,.sl').forEach(function(e){if(e.__id===id)f=e;});return f;}
function pgItemOf(el){for(var x=el;x&&x!==PG.root;x=x.parentNode){if(x.__i!=null)return x.__i;if(x.__id)return -1;}return -1;}
/* where new content goes: after the selected block, or at the end of the selected slide */
function pgAfterSel(){if(!pageView()||!PG.sel)return null;if(PG.sel==='@top')return 0;var i=pgIdx(PG.sel);if(i<0)return null;return pgSlideEnd(i);}
function pgSlideEnd(i){var j=i+1;if(B()[i].type==='slide')while(B()[j]&&B()[j].type!=='slide')j++;return j;}
function pgSel(){return PG.root.getSelection?PG.root.getSelection():document.getSelection();}
function pgAll(el){var s=pgSel(),g=document.createRange();g.selectNodeContents(el);try{s.removeAllRanges();s.addRange(g);}catch(x){}}

/* ---- tying text to fields ---- */
function pgLeaf(el,set,o){
  if(!el)return;o=o||{};el.setAttribute('contenteditable',o.rich?'true':'plaintext-only');if(el.contentEditable!=='plaintext-only'&&!o.rich)el.setAttribute('contenteditable','true');
  el.spellcheck=true;el.__set=set;el.__multi=!!(o.rich||o.multi);el.__rich=o.rich||0;if(o.raw!=null)el.__raw=o.raw;if(o.redraw)el.__redraw=1;if(o.cell)el.__cell=o.cell;
}
function pgT(el){return el.textContent.replace(/\s*\n\s*/g,' ').replace(/\u00a0/g,' ');}
function pgLines(el){return el.innerText.replace(/\u00a0/g,' ').replace(/\n$/,'');}
function pgGhost(parent,tag,cls,ph,set,first){var e=document.createElement(tag);e.className=(cls?cls+' ':'')+'pgph';e.setAttribute('data-ph',ph);pgLeaf(e,set,{redraw:1});if(first)parent.prepend(e);else parent.append(e);return e;}
/* Markdown is edited as formatted text only when it comes back unchanged. Code blocks, tables and the like are edited in the panel. */
function pgMdSafe(md){var k=PG.rt.get(md);if(k==null){var a=mdRender(md);k=mdRender(htmlToMd(a))===a;PG.rt.set(md,k);}return k;}
function pgMd(el,it,key){
  if(!el)return;pgLeaf(el,function(e){it[key]=htmlToMd(e.innerHTML);},{rich:'md'});
  el.__check=function(){return pgMdSafe(it[key]);};
}
function pgPars(ps,parent,text,set){ /* several paragraphs edited as one field */
  var d=document.createElement('div');d.className='pgpre';d.textContent=text;ps.forEach(function(p){p.remove();});parent.append(d);pgLeaf(d,function(e){set(pgLines(e));},{multi:1});}

/* ---- drawing ---- */
/* one block, by the real renderer; kept until the block changes, so a large page is not drawn again for one edit */
function pgDraw(b){
  var c=PG.cache.get(b.id),j=JSON.stringify(b);if(c&&c.b===b&&c.j===j){c.el.classList.remove('pgsel');return c.el;}
  var el=pgBuild(b);PG.cache.set(b.id,{b:b,j:j,el:el,add:c&&c.add});return el;
}
/* the "+ Add here" spot above a block, or at the end */
function pgPlus(id){
  var c=id?PG.cache.get(id):PG,k=c.add;if(k)return k;
  var bt=h('button',{type:'button',text:id?'+ Add here':'+ Add a block'});bt.addEventListener('click',function(){openPicker(id?pgIdx(id):B().length,null);});
  return c.add=h('div',{class:'pgadd'+(id?'':' last')},bt);
}
/* puts the wanted pieces on the page, touching only what moved */
function pgSync(m,want){
  var keep=new Set(want);[].slice.call(m.childNodes).forEach(function(n){if(!keep.has(n))n.remove();});
  want.forEach(function(n,i){var at=m.childNodes[i];if(at!==n)m.insertBefore(n,at||null);});
}
function pgBuild(b){
  var html=drawBlock(b),t=document.createElement('template');
  t.innerHTML=html||'<section class="pgempty">Empty '+LABEL[b.type].toLowerCase()+' block. '+(b.type==='images'?'Drop pictures here, or choose Add picture above.':b.type==='files'?'Drop files here, or choose Add file above.':'Fill it in on the right.')+'</section>';
  var e=t.content.firstElementChild;e.classList.add('pgb');e.__id=b.id;e.removeAttribute('id');e.querySelectorAll('details:not(.zoom):not(.cdata)').forEach(function(d){d.open=true;});
  if(!html||!known(b))return e;
  if(b.type==='heading'){pgLeaf(e,function(x){b.text=pgT(x);});return e;}
  var h2=e.querySelector(':scope>h2');
  if(h2)pgLeaf(h2,function(x){b.title=pgT(x);},{redraw:1});else{var g=pgGhost(e,'h2','','Section title (optional)',function(x){b.title=pgT(x);},1);if(b.type==='callout')e.insertBefore(g,e.children[2]||null);}
  var has2={checklist:function(i){return i.text.trim();},stats:function(i){return i.value.trim()||i.label.trim();},cards:function(i){return i.title.trim()||i.body.trim()||i.tags.length||str(i.mark).trim();},
    steps:function(i){return i.when.trim()||i.title.trim()||i.body.trim();},flow:function(i){return i.title.trim()||i.body.trim();},bars:function(i){return i.label.trim()||i.value.trim();},compare:function(i){return i.title.trim()||i.body.trim();},
    collapsible:function(i){return i.summary.trim()||i.body.trim();},images:function(i){return assets.get(i.asset);}}[b.type];
  var tie={
    checklist:function(x,it){var vh=x.querySelector('.vh'),s=document.createElement('span');s.textContent=it.text.trim();x.textContent='';if(vh)x.append(vh);x.append(s);pgLeaf(s,function(y){it.text=pgT(y);});},
    stats:function(x,it){pgLeaf(x.querySelector('b'),function(y){it.value=pgT(y);});var l=x.querySelector('span'),n=x.querySelector('small');
      if(l)pgLeaf(l,function(y){it.label=pgT(y);});else pgGhost(x,'span','','Label',function(y){it.label=pgT(y);});if(n)pgLeaf(n,function(y){it.note=pgT(y);},{redraw:1});else pgGhost(x,'small','','Note (optional)',function(y){it.note=pgT(y);});},
    cards:function(x,it){var h3=x.querySelector('h3');if(h3){var mk=h3.querySelector('.mark'),s=document.createElement('span');s.textContent=it.title.trim();h3.textContent='';if(mk){h3.append(mk);pgLeaf(mk,function(y){var v=pgT(y);if(v.trim())it.mark=v;else delete it.mark;},{redraw:1});}h3.append(s);pgLeaf(s,function(y){it.title=pgT(y);});}
      pgMd(x.querySelector('.rich'),it,'body');x.querySelectorAll('.ctags .chip').forEach(function(c,j){pgLeaf(c,function(y){it.tags[j].text=pgT(y);});});},
    steps:function(x,it){pgLeaf(x.querySelector('.when'),function(y){it.when=pgT(y);});pgLeaf(x.querySelector('h3'),function(y){it.title=pgT(y);});pgMd(x.querySelector('.rich'),it,'body');},
    flow:function(x,it){pgLeaf(x.querySelector('.fb b'),function(y){it.title=pgT(y);});pgLeaf(x.querySelector('.fb span'),function(y){it.body=pgT(y);});},
    bars:function(x,it){pgLeaf(x.querySelector('.bl'),function(y){it.label=pgT(y);});pgLeaf(x.querySelector('.bv'),function(y){it.value=pgT(y);pgBars(b,e);});pgLeaf(x.querySelector('.bn'),function(y){it.note=pgT(y);});x.querySelector('.bt').classList.add('pgbt');},
    compare:function(x,it){pgLeaf(x.querySelector('h3'),function(y){it.title=pgT(y);});pgMd(x.querySelector('.rich'),it,'body');},
    collapsible:function(x,it){pgLeaf(x.querySelector('summary'),function(y){it.summary=pgT(y);});pgPars([].slice.call(x.querySelectorAll(':scope>p')),x,it.body,function(v){it.body=v;});},
    images:function(x,it){var c=x.querySelector('figcaption');if(c)pgLeaf(c,function(y){it.caption=pgT(y);},{redraw:1});else pgGhost(x,'figcaption','','Add a caption',function(y){it.caption=pgT(y);});}}[b.type];
  if(tie){var els=e.querySelectorAll(PG_BOX[b.type]),n=0;b.items.forEach(function(it,i){if(!has2(it))return;var x=els[n++];if(x){x.__i=i;tie(x,it);}});}
  if(b.type==='text')pgLeaf(e.querySelector('.rich'),function(x){b.html=sanitize(x.innerHTML);},{rich:'html'});
  if(b.type==='markdown')pgMd(e.querySelector('.rich'),b,'md');
  if(b.type==='callout')pgPars([].slice.call(e.querySelectorAll(':scope>p:not(.ctag)')),e,b.text,function(v){b.text=v;});
  if(b.type==='quote'){var q=e.querySelector('blockquote'),fc=e.querySelector('figcaption');q.textContent=b.text;q.className='pgpre';pgLeaf(q,function(x){b.text=pgLines(x);},{multi:1});if(fc)pgLeaf(fc,function(x){b.cite=pgT(x);},{redraw:1});else pgGhost(e.querySelector('figure'),'figcaption','','Who said it',function(x){b.cite=pgT(x);});}
  if(b.type==='copy'){var pr=e.querySelector('pre');if(pr){pr.removeAttribute('tabindex');pgLeaf(pr,function(x){b.text=pgLines(x);},{multi:1});}}
  if(b.type==='sources'){var as=e.querySelectorAll('.srcs>li>a'),k=0;if(as.length===b.items.length&&!b.items.some(function(i){return i.group.trim();}))b.items.forEach(function(it,i){as[k].parentNode.__i=i;pgLeaf(as[k++],function(x){it.title=pgT(x);});});}
  if(b.type==='table'){var rows=[0];b.rows.forEach(function(w,i){if(i&&w.some(function(x){return str(x).trim();}))rows.push(i);});
    e.querySelectorAll('tr').forEach(function(tr,ri){[].slice.call(tr.children).forEach(function(td,c){var r=rows[ri];
      pgLeaf(td,function(x){b.rows[r][c]=pgT(x);if(x.__raw!=null)x.__raw=b.rows[r][c];},{raw:td.querySelector('.chip')?str(b.rows[r][c]):null,cell:[r,c]});});});}
  if(b.type==='chart'){
    if(b.kind!=='donut')e.querySelectorAll('.ckey>li:not(.ctg)').forEach(function(li,i){var s=document.createElement('span');s.textContent=li.textContent;li.textContent='';li.append(s);pgLeaf(s,function(x){b.rows[0][i+1]=pgT(x);},{redraw:1});});
    var cn=e.querySelector('.cnote');if(cn)pgLeaf(cn,function(x){var v=pgT(x);if(v.trim())b.note=v;else delete b.note;},{redraw:1});
    else if(e.querySelector('.chart')){var gn=pgGhost(e,'p','cnote','Note under the chart, such as the source (optional)',function(x){var v=pgT(x);if(v.trim())b.note=v;else delete b.note;});var dt=e.querySelector('.cdata');if(dt)dt.before(gn);}}
  return e;
}
function pgBars(b,e){var mx=0;b.items.forEach(function(i){mx=Math.max(mx,barNum(i.value));});e.querySelectorAll('.br').forEach(function(x){var v=barNum(b.items[x.__i].value);x.querySelector('.bt i').style.width=(mx>0&&v>0?v/mx*100:0)+'%';});}
/* pictures come from memory by address, not as long text, so a page with many is drawn quickly */
function pgUrl(id,a){
  if(!/^image\//.test(a.type))return '#';
  var u=PG.urls.get(id);if(u)return u;u=URL.createObjectURL(new Blob([bytesOf(a.b64)],{type:a.type}));PG.urls.set(id,u);return u;
}
function pgPaint(){
  if(!pageView()||previewing)return;
  clearTimeout(PG.timer);var top=PG.scroll.scrollTop,r=PG.root,o=doc.options;SLX=slideList();
  PG.urls.forEach(function(u,id){if(!assets.has(id)){URL.revokeObjectURL(u);PG.urls.delete(id);}});
  var deck=!!SLX&&B().some(function(b){return b.type==='slide';}),key=doc.tabs.length+' '+(CHM>0)+' '+!!SLX,st=r.querySelector('style');
  if(!st||PG.css!==key){st=document.createElement('style');st.textContent=embedCss()+PG_CSS;PG.css=key;}
  PG.host.className=deck?'hx-no-present':'';PG.host.setAttribute('data-theme',shownTheme());
  var m=r.querySelector('main')||document.createElement('main'),want=[];PGIMG=pgUrl;
  if(!deck)want.push(pgHead(o));
  if(doc.tabs.length>1){var tb=h('nav',{class:'tabbar','aria-label':'Tabs'});doc.tabs.forEach(function(t,i){var a=h('label',{text:tabName(t,i),class:i===cur?'on':''});a.dataset.tab=i;if(i===cur)pgLeaf(a,function(x){t.title=pgT(x);renderTabs();});tb.append(a);});want.push(tb);}
  function pair(i){return bl[i].half&&bl[i].type!=='heading'&&bl[i].type!=='slide'&&bl[i+1]&&bl[i+1].half&&bl[i+1].type!=='heading'&&bl[i+1].type!=='slide';}
  var bl=B(),i,sb=null,used={};
  bl.forEach(function(b){used[b.id]=1;});PG.cache.forEach(function(v,k){if(!used[k])PG.cache.delete(k);});
  for(i=0;i<bl.length;i++){var b=bl[i];
    if(b.type==='slide'){
      var tt=document.createElement('template');tt.innerHTML=slideHtml({b:b,n:SLX.num[b.id],parts:[]});var sl=tt.content.firstElementChild;sl.removeAttribute('id');sl.__id=b.id;sl.dataset.n='Slide '+SLX.num[b.id]+'  \u00b7  '+LAYOUTS[b.layout]+(b.notes.trim()?'  \u00b7  has notes':'');want.push(sl);pgSlide(b,sl);
      sb=sl.querySelector('.sb');if(!sb){sb=h('div',{class:'sb'});sl.querySelector('.sf').insertBefore(sb,sl.querySelector('.sfoot'));}continue;}
    var el=pgDraw(b);if(!deck)want.push(pgPlus(b.id));if(pair(i))el=h('div',{class:'row2'},el,pgDraw(bl[++i]));if(sb)sb.append(el);else want.push(el);
  }
  want.forEach(function(w){var x=w.classList.contains('sl')&&w.querySelector('.sb');if(x&&!x.children.length)x.remove();});
  want.push(pgPlus(''));SLX=null;PGIMG=null;
  pgSync(m,want);if(st.parentNode!==r||m.parentNode!==r)r.replaceChildren(st,m);PG.scroll.scrollTop=top;
  if(PG.sel&&(PG.sel==='@top'||pgIdx(PG.sel)>=0)){var s=pgEl(PG.sel);if(s)s.classList.add('pgsel');pgMark();}else PG.sel=null;
  pgBar();
}
function pgHead(o){
  var hd=document.createElement('header'),ht=h('div',{class:'ht'}),f=strList(o.facts),lg=assets.get(o.logo);hd.className='top pgb';hd.__id='@top';
  if(lg)hd.append(h('img',{class:'logo',alt:'',src:pgUrl(o.logo,lg)}));hd.append(ht);
  if(STATUS[o.status])ht.append(h('span',{class:'status st-'+o.status,text:STATUS[o.status]}));
  function eb(x){var v=pgT(x);if(v.trim())o.eyebrow=v;else delete o.eyebrow;$('opt-eyebrow').value=v;}
  function su(x){doc.subtitle=pgT(x);$('doc-sub').value=doc.subtitle;}
  if(str(o.eyebrow).trim()){var p=h('p',{class:'eyebrow',text:o.eyebrow.trim()});pgLeaf(p,eb,{redraw:1});ht.append(p);}else pgGhost(ht,'p','eyebrow','Small line above the title',eb);
  var h1=h('h1',{class:(o.titleSize==='large'?'lg ':'')+'pgtitle',text:doc.title||''});h1.setAttribute('data-ph','Document title');pgLeaf(h1,function(x){doc.title=pgT(x);$('doc-title').value=doc.title;});ht.append(h1);
  if(doc.subtitle.trim()){var s=h('p',{class:'sub',text:doc.subtitle.trim()});pgLeaf(s,su,{redraw:1});ht.append(s);}else pgGhost(ht,'p','sub','Short description',su);
  if(f.length){var ul=h('ul',{class:'facts'});f.forEach(function(x,i){var li=h('li',{text:x.trim()});pgLeaf(li,function(y){var l=strList(o.facts);l[i]=pgT(y);o.facts=l;$('opt-facts').value=l.join('\n');});ul.append(li);});ht.append(ul);}
  return hd;
}
function pgSlide(b,sl){
  var hd=sl.querySelector('.sh');
  [['.slabel','label','p','slabel','Small label',1],['h2','title','h2','','Slide title'],['.slead','subtitle','p','slead','Subtitle (optional)']].forEach(function(f){
    var x=hd.querySelector(f[0]),set=function(y){b[f[1]]=pgT(y);};if(x)pgLeaf(x,set,{redraw:1});else pgGhost(hd,f[2],f[3],f[4],set,f[5]);});
  pgLeaf(sl.querySelector('.sfoot'),function(y){b.foot=pgT(y);},{redraw:1});
}

/* ---- selection, toolbar and side panel ---- */
function pgMark(){
  PG.root.querySelectorAll('.pgi').forEach(function(e){e.classList.remove('pgi');});var e=PG.item>=0&&PG.sel?pgEl(PG.sel):null;
  if(e)e.querySelectorAll('*').forEach(function(x){if(x.__i===PG.item)x.classList.add('pgi');});
}
function pgSelect(id,item){
  var same=PG.sel===id;PG.sel=id;PG.item=item==null?-1:item;
  PG.root.querySelectorAll('.pgsel').forEach(function(e){e.classList.remove('pgsel');});
  var e=id?pgEl(id):null;if(e)e.classList.add('pgsel');pgMark();pgBar();if(!same)pgInspect();
}
function pgBtn(tx,title,fn,cls,off){return h('button',{type:'button',class:cls||'',title:title,'aria-label':title,disabled:!!off,onmousedown:function(e){e.preventDefault();},onclick:fn},tx);}
function pgAfter(fn){return function(){fn();touch();render();};}
function pgFmt(name,val){return function(){document.execCommand(name,false,val);};}
function pgBar(){
  var bar=PG.bar,b=PG.sel&&PG.sel!=='@top'?pgBlock(PG.sel):null;if(bar.contains(document.activeElement)&&document.activeElement.tagName==='INPUT'&&b)return;
  bar.textContent='';bar.hidden=!b||pgIdx(b.id)<0;if(bar.hidden)return;
  var i=pgIdx(b.id),n=B().length,t=b.type,f=PG.root.activeElement,sep=function(){return h('i',{class:'pgsep'});};
  var grip=h('span',{class:'pggrip',title:'Drag to move',text:'\u2807'});grip.addEventListener('pointerdown',pgDrag);
  bar.append(grip,h('b',{text:t==='slide'?'Slide '+slideNo(b.id):known(b)?LABEL[t]:t}),pgBtn('\u2191','Move up',function(){pgShift(i,-1);},'',i===0),pgBtn('\u2193','Move down',function(){pgShift(i,1);},'',pgSlideEnd(i)>=n));
  if(known(b)&&t!=='heading'&&t!=='slide')bar.append(pgBtn(b.half?'Full width':'Half width','Two half-width blocks sit side by side',pgAfter(function(){b.half=!b.half;})));
  if(t==='callout')Object.keys(TONES).forEach(function(k){bar.append(pgBtn('',TONES[k],pgAfter(function(){b.tone=k;}),'dot d-'+k+(b.tone===k?' on':'')));});
  if(f&&f.__rich){bar.append(sep());[['B','Bold','bold'],['I','Italic','italic'],['H','Heading','formatBlock','h3'],['\u00b6','Plain paragraph','formatBlock','p'],['\u2022','Bulleted list','insertUnorderedList'],['1.','Numbered list','insertOrderedList'],['\u201c','Quote','formatBlock','blockquote']]
      .forEach(function(c){bar.append(pgBtn(c[0],c[1],pgFmt(c[2],c[3]),'fmt'));});bar.append(pgBtn('Link','Link the selected words',function(){pgLink(f);}));}
  if(t==='table'){var c=f&&f.__cell,rw=c?c[0]:b.rows.length-1,cl=c?c[1]:b.rows[0].length-1;
    bar.append(pgBtn('+ Row','Add a row below',pgAfter(function(){b.rows.splice(rw+1,0,b.rows[0].map(function(x,k){return k?'':'New row';}));}),'',b.rows.length>=MAXROWS),pgBtn('+ Column','Add a column to the right',pgAfter(function(){b.rows.forEach(function(r,k){r.splice(cl+1,0,k?'':'New');});}),'',b.rows[0].length>=MAXCOLS));
    if(c)bar.append(pgBtn('\u2212 Row','Remove this row',pgAfter(function(){b.rows.splice(rw,1);}),'',b.rows.length<3||!rw),pgBtn('\u2212 Column','Remove this column',pgAfter(function(){b.rows.forEach(function(r){r.splice(cl,1);});}),'',b.rows[0].length<2));}
  if(t==='chart'){var ks=h('select',{'aria-label':'Kind of chart',onchange:function(e){b.kind=e.target.value;touch();render();}});Object.keys(CHARTS).forEach(function(k){var op=h('option',{value:k},CHARTS[k]);if(b.kind===k)op.selected=true;ks.append(op);});bar.append(ks);}
  if(t==='images'||t==='files')bar.append(pgBtn(t==='images'?'+ Add picture':'+ Add file','Choose from this device',function(){pick(b,t==='images'?'image/*':null,null);}));
  if(PG_ITEM[t]){var k=PG.item,nn=PG_NOUN[t],it=k>=0?b.items[k]:null;
    bar.append(pgBtn('+ '+nn.charAt(0).toUpperCase()+nn.slice(1),'Add a '+nn,pgAfter(function(){var a=k>=0?k+1:b.items.length;b.items.splice(a,0,PG_ITEM[t](b));PG.item=a;})));
    if(it){bar.append(sep(),pgBtn('\u2190','Move this '+nn+' back',pgAfter(function(){b.items.splice(k-1,0,b.items.splice(k,1)[0]);PG.item--;}),'',k===0),pgBtn('\u2192','Move this '+nn+' forward',pgAfter(function(){b.items.splice(k+1,0,b.items.splice(k,1)[0]);PG.item++;}),'',k===b.items.length-1));
      if(/^(bars|compare|cards)$/.test(t))Object.keys(CHIP).forEach(function(c){bar.append(pgBtn('',CHIP[c],pgAfter(function(){if(it.tone===c&&t!=='compare')delete it.tone;else it.tone=c;}),'dot d-'+c+(it.tone===c?' on':'')));});
      bar.append(pgBtn('Remove '+nn,'Remove this '+nn,pgAfter(function(){b.items.splice(k,1);PG.item=-1;}),'',b.items.length<2));}}
  if(t==='slide'){var sel=h('select',{'aria-label':'Slide layout',onchange:function(e){b.layout=e.target.value;touch();render();}});Object.keys(LAYOUTS).forEach(function(l){var op=h('option',{value:l},LAYOUTS[l]);if(b.layout===l)op.selected=true;sel.append(op);});bar.append(sel,pgBtn('+ Block','Add a block to this slide',function(){openPicker(pgSlideEnd(i),null);}),pgBtn('+ Slide','Add a slide after this one',function(){addBlock('slide',pgSlideEnd(i));}));}
  else bar.append(pgBtn('+ Below','Add a block below this one',function(){openPicker(i+1,null);}));
  bar.append(sep(),pgBtn('Copy','Duplicate this block',function(){duplicate(i);PG.sel=B()[i+1].id;pgPaint();pgInspect();}),pgBtn('Delete','Delete this block',function(){var id=PG.sel;PG.sel=null;removeBlock(i);if(pgIdx(id)>=0)pgSelect(id);},'del'));
  /* a host's frame has no side panel: every field of the block is one click away in Blocks view */
  if(EMBED)bar.append(sep(),pgBtn('Edit in Blocks','Open this block in Blocks view, with all its fields',function(){pgMode('blocks');}));
  pgPlace();
}
/* a slide moves with everything on it */
function pgShift(i,d){
  var l=B(),b=l[i];if(b.type!=='slide'){move(i,d);return;}
  var end=pgSlideEnd(i),part=l.slice(i,end),j;
  if(d>0){if(end>=l.length)return;j=pgSlideEnd(end);l.splice.apply(l,[j,0].concat(part));l.splice(i,end-i);}
  else{j=i-1;while(j>0&&l[j].type!=='slide')j--;if(j<0)return;l.splice(i,end-i);l.splice.apply(l,[j,0].concat(part));}
  touch();render();var e=pgEl(b.id);if(e)e.scrollIntoView({block:'center'});
}
function pgLink(f){
  var s=pgSel(),g=s&&s.rangeCount?s.getRangeAt(0).cloneRange():null,done=0;
  var inp=h('input',{type:'text',placeholder:'Web address, then Enter','aria-label':'Link address',onkeydown:function(e){if(e.key==='Enter'){e.preventDefault();go();}if(e.key==='Escape'){done=1;f.focus();pgBar();}},onblur:function(){if(!done){done=1;setTimeout(pgBar,0);}}});
  function go(){var v=inp.value.trim(),hr=safeHref(v);done=1;f.focus();if(g){var q=pgSel();q.removeAllRanges();q.addRange(g);}if(hr)document.execCommand(g&&g.collapsed?'insertHTML':'createLink',false,g&&g.collapsed?'<a href="'+esc(hr)+'">'+esc(v)+'</a>':hr);else if(!v)document.execCommand('unlink');pgBar();}
  PG.bar.append(inp);inp.focus();
}
function pgPlace(){
  if(!PG||!PG.sel||PG.bar.hidden)return;var e=pgEl(PG.sel);if(!e)return;if(e.classList.contains('sl'))e=e.querySelector('.sf');
  var o=PG.inner.getBoundingClientRect(),r=e.getBoundingClientRect(),H=PG.bar.offsetHeight||40,t=r.top-o.top-H-10,view=PG.scroll.scrollTop+8-PG.inner.offsetTop;
  t=Math.max(t,Math.min(view,r.bottom-o.top-H));PG.bar.style.top=Math.max(4,t)+'px';PG.bar.style.left=Math.max(8,Math.min(r.left-o.left,o.width-PG.bar.offsetWidth-8))+'px';
}
function pgInspect(){
  if(!pageView())return;var s=$('pgblk'),b=PG.sel&&PG.sel!=='@top'?pgBlock(PG.sel):null,keep=PG.side.scrollTop,was=PG.side.getAttribute('data-id');s.textContent='';
  $('pgdoc').hidden=!!b;s.hidden=!b;if(!b){PG.side.removeAttribute('data-id');return;}
  PG.side.setAttribute('data-id',b.id);
  s.append(h('button',{type:'button',class:'pgback quiet',onclick:function(){pgSelect(null);}},'\u2190 Document'),h('h2',{text:b.type==='slide'?'Slide '+slideNo(b.id):known(b)?LABEL[b.type]:b.type}));
  if(known(b)){
    s.append(b.type==='heading'?h('input',{type:'text',value:b.text,'aria-label':'Heading text',oninput:function(e){b.text=e.target.value;touch();}}):h('input',{type:'text',value:b.title,placeholder:b.type==='slide'?'Slide title':'Section title (optional)','aria-label':'Title',oninput:function(e){b.title=e.target.value;touch();}}));
    var body=BODY[b.type]&&BODY[b.type](b,s);if(body)s.append(body);
  }else s.append(h('p',{class:'small',text:'This part was made with a newer version of Helix, so it cannot be changed here. It is kept exactly as it is. You can move or delete it.'}));
  if(doc.tabs.length>1){var mv=h('select',{'aria-label':'Move this block to another tab',onchange:function(e){var to=+e.target.value;if(!doc.tabs[to]||e.target.value==='')return;var i=pgIdx(b.id),end=pgSlideEnd(i),part=B().splice(i,end-i);Array.prototype.push.apply(doc.tabs[to].blocks,part);PG.sel=null;touch();render();notice('Moved to '+tabName(doc.tabs[to],to)+'.','good');}},h('option',{value:''},'Move to another tab\u2026'));
    doc.tabs.forEach(function(t,k){if(k!==cur)mv.append(h('option',{value:String(k)},tabName(t,k)));});s.append(mv);}
  PG.side.scrollTop=was===b.id?keep:0;
}
/* something outside the page changed the document: draw it again shortly, unless a piece of text on it is being typed */
function pgTouched(){if(!pageView()||PG.own)return;clearTimeout(PG.timer);PG.timer=setTimeout(function(){var f=PG.root.activeElement;if(f&&f.__set)return;pgPaint();},140);}
function pgFocus(b){
  pgSelect(b.id);var e=pgEl(b.id);if(!e)return;e.scrollIntoView({block:'center'});
  var f=b.type==='slide'?e.querySelector('h2'):e.matches('[contenteditable]')?e:e.querySelector('[contenteditable]:not(.pgph)');if(f){f.focus();pgAll(f);}pgBar();
}

/* ---- keys, pasting, pointer ---- */
function pgKey(e){
  var el=e.target,k=e.key.toLowerCase(),r=PG.root;
  if((e.ctrlKey||e.metaKey)&&(k==='z'||k==='y')){e.preventDefault();e.stopPropagation();if(k==='y'||e.shiftKey)redo();else undo();return;}
  if(e.key==='Enter'&&el.__set&&!el.__multi){e.preventDefault();el.blur();return;}
  if(e.key==='Escape'){if(el.__set)el.blur();else pgSelect(null);return;}
  if(e.key==='Tab'&&el.__set){
    var all=[].slice.call(r.querySelectorAll('[contenteditable]')).filter(function(x){return x.offsetParent;}),n=all[all.indexOf(el)+(e.shiftKey?-1:1)];
    if(n){e.preventDefault();n.focus();var s=n.closest('.pgb,.sl');if(s)pgSelect(s.__id,pgItemOf(n));pgAll(n);}}
}
function pgPaste(e){
  var el=e.target.closest&&e.target.closest('[contenteditable]');if(!el||!el.__set)return;
  var cd=e.clipboardData;if(!cd)return;
  if(el.__cell&&isGrid(clipText(e))){var b=pgBlock(PG.sel);if(b&&b.type==='table'){el.blur();gridPaste(b,el.__cell[0],el.__cell[1],e);e.stopPropagation();return;}}
  if(cd.files&&cd.files.length&&!cd.getData('text/plain'))return;
  e.preventDefault();e.stopPropagation();
  var ht=cd.getData('text/html'),tx=cd.getData('text/plain'),c='';
  if(el.__rich){if(ht)c=sanitize(normPaste(ht));else if(looksMd(tx))c=sanitize(mdRender(tx));}
  if(c)document.execCommand('insertHTML',false,c);else document.execCommand('insertText',false,el.__multi?tx:tx.replace(/\s*[\r\n]+\s*/g,' '));
}
function pgDown(e){
  var t=e.target,bt=t.closest('.pgbt');
  if(bt){pgBarDrag(e,bt);return;}
  if(t.closest('.pgadd'))return;
  var le=t.closest('[contenteditable]');
  if(le&&le.__check&&!le.__check()){ /* text this view cannot write back unchanged */
    e.preventDefault();var sc=le.closest('.pgb');pgSelect(sc.__id,pgItemOf(t));
    notice('This text has a code block, table or other Markdown that is safest edited as text, in the panel on the right.','good');var a=$('pgblk').querySelector('textarea');if(a)a.focus();return;}
  if(le&&le.__check)le.__check=null;
  var s=t.closest('.pgb')||t.closest('.sl');pgSelect(s?s.__id:null,s?pgItemOf(t):-1);
  if(s){if(!le&&PG.root.activeElement)PG.root.activeElement.blur();setTimeout(pgBar,0);}
}
function pgBarDrag(e,bt){
  var br=bt.closest('.br'),sec=bt.closest('.pgb'),b=pgBlock(sec.__id),it=b.items[br.__i],w=bt.getBoundingClientRect(),mx=0,num=/-?[0-9][0-9,]*(?:\.[0-9]+)?/,x0=e.clientX,on=false;
  b.items.forEach(function(i){mx=Math.max(mx,barNum(i.value));});mx=mx||100;e.preventDefault();pgSelect(b.id,br.__i);
  var step=mx>=5000?100:mx>=500?10:mx>=20?1:.1,comma=/\d,\d/.test(it.value)||mx>=1000;
  function mv(ev){if(!on&&Math.abs(ev.clientX-x0)<4)return;on=true;
    var v=Math.round(Math.max(0,(ev.clientX-w.left)/w.width)*mx/step)*step,s=step<1?v.toFixed(1):comma?v.toLocaleString('en-US'):String(v);
    it.value=num.test(it.value)?it.value.replace(num,s):s;br.querySelector('.bv').textContent=it.value;pgBars(b,sec);}
  function up(){window.removeEventListener('pointermove',mv);window.removeEventListener('pointerup',up);if(on){touch();pgInspect();}}
  window.addEventListener('pointermove',mv);window.addEventListener('pointerup',up);
}
/* the gap nearest a height on the screen: {to: index in the tab, el, before} */
function pgGap(y,list){
  var best=null,first=list[0];list.forEach(function(x){var r=x.getBoundingClientRect();if(y>r.top+r.height/2)best=x;});
  if(!first)return {to:B().length,el:null};
  return best?{to:pgSlideEnd2(best.__id),el:best}:{to:pgIdx(first.__id),el:first,before:1};
}
function pgSlideEnd2(id){var i=pgIdx(id);return B()[i].type==='slide'?pgSlideEnd(i):i+1;}
function pgShowGap(g){
  if(!PG.line)PG.line=h('div',{class:'pgdrop'});if(!g||!g.el){PG.line.remove();return;}
  var a=g.el.parentNode.classList.contains('row2')?g.el.parentNode:g.el;if(g.before)a.before(PG.line);else a.after(PG.line);
}
function pgBlocks(slides){return [].slice.call(PG.root.querySelectorAll(slides?'.sl':'.pgb')).filter(function(x){return x.__id!=='@top';});}
function pgDrag(e){
  e.preventDefault();var id=PG.sel,b=pgBlock(id),from=pgIdx(id),len=b.type==='slide'?pgSlideEnd(from)-from:1,list=pgBlocks(b.type==='slide'),me=pgEl(id),g=null;me.classList.add('pgdrag');PG.bar.style.opacity='.3';
  function mv(ev){g=pgGap(ev.clientY,list);pgShowGap(g);var s=PG.scroll.getBoundingClientRect();if(ev.clientY<s.top+60)PG.scroll.scrollTop-=14;if(ev.clientY>s.bottom-60)PG.scroll.scrollTop+=14;}
  function up(){window.removeEventListener('pointermove',mv);window.removeEventListener('pointerup',up);PG.bar.style.opacity='';pgShowGap(null);me.classList.remove('pgdrag');
    if(!g)return;var to=g.to;if(to>=from&&to<=from+len)return;var part=B().splice(from,len);if(to>from)to-=len;Array.prototype.splice.apply(B(),[to,0].concat(part));touch();render();}
  window.addEventListener('pointermove',mv);window.addEventListener('pointerup',up);
}
/* files dragged over the page: into a pictures or files block, or between blocks */
function pgFileAt(e){
  var p=e.composedPath?e.composedPath():[],el=null,i;for(i=0;i<p.length&&!el;i++)if(p[i].classList&&p[i].classList.contains('pgb')&&p[i].__id!=='@top')el=p[i];
  var b=el?pgBlock(el.__id):null;if(b&&/^(images|files|markdown)$/.test(b.type))return {el:el,b:b};
  return {gap:pgGap(e.clientY,pgBlocks())};
}
