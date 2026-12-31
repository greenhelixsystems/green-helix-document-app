/* ---------- 1.6: Present from the editor ----------
   The deck fills the screen exactly as the saved file does, with its own controls and its Notes button. When a second
   screen is connected, a button puts the slides there and opens a notes window here (current slide, next slide, notes, timer). */
var SHOW=null,NOTES_CSS=__NOTES_CSS__;
/* true: two screens; false: one; null: this browser does not say */
function twoScreens(){try{return 'isExtended' in window.screen?window.screen.isExtended:null;}catch(x){return null;}}
function present(){
  var S=slideList();if(!S||SHOW)return;
  var n=1,i;if(pageView()&&PG.sel&&PG.sel!=='@top'){for(i=pgIdx(PG.sel);i>=0;i--)if(B()[i].type==='slide'){n=S.num[B()[i].id];break;}}
  var v=doc.options.view;doc.options.view='present';var html=buildDocument();if(v)doc.options.view=v;else delete doc.options.view;
  var box=$('show'),fr=h('iframe',{title:'Presentation',id:'showfr'});
  SHOW={list:S.list,n:n,box:box,fr:fr,full:false,moving:false,notes:null};
  document.body.classList.add('presenting');box.hidden=false;box.append(fr);
  fr.addEventListener('load',function(){if(SHOW&&fr.contentWindow)showReady();},{once:true});fr.srcdoc=html;
  if(box.requestFullscreen)box.requestFullscreen().then(function(){if(SHOW)SHOW.full=true;},function(){});
}
function showReady(){
  var fr=SHOW.fr,w=fr.contentWindow,d=w.document;
  d.querySelectorAll('.sc a[href^="#r-"]').forEach(function(a){a.textContent='End';a.title='Stop presenting (Esc)';});
  d.querySelectorAll('.shint').forEach(function(e){e.remove();});
  var st=d.createElement('style');st.textContent='.hx2{border:0;cursor:pointer;grid-column:3;justify-self:start}.hx2::before{display:none!important}.hxg{grid-column:3;justify-self:start;display:inline-flex;gap:6px;align-items:center}';d.head.append(st);
  d.querySelectorAll('.sbar').forEach(function(e){var b=d.createElement('button');b.type='button';b.className='hxbtn hx2';
    var s=e.querySelector('.snotes');if(s){var g=d.createElement('span');g.className='hxg';s.replaceWith(g);g.append(s,b);}else e.append(b);});
  d.addEventListener('click',function(e){
    if(e.target.closest('.hx2')){e.preventDefault();showSecond();return;}
    var a=e.target.closest('a[href]');if(!a)return;var hr=a.getAttribute('href');
    if(/^#slide-\d+$/.test(hr)){e.preventDefault();showGo(+hr.slice(7));var o=a.closest('details');if(o)o.open=false;}
    else if(/^#r-/.test(hr)){e.preventDefault();showEnd();}
    else if(/^(https?:|mailto:)/i.test(hr)){e.preventDefault();window.open(hr,'_blank','noopener');}
  },true);
  d.addEventListener('keydown',showKey,true);
  var wait=0;w.addEventListener('scroll',function(){clearTimeout(wait);wait=setTimeout(function(){if(!SHOW||SHOW.fr!==fr)return;var k=Math.round(w.scrollY/w.innerHeight)+1;if(k!==SHOW.n&&k<=SHOW.list.length){SHOW.n=k;showNotes();}},140);});
  showButtons();if(window.screen.addEventListener)window.screen.addEventListener('change',showButtons);
  w.focus();showGo(SHOW.n);
}
function showButtons(){
  if(!SHOW||!SHOW.fr.contentDocument)return;var two=twoScreens(),open=SHOW.notes&&!SHOW.notes.closed;
  SHOW.fr.contentDocument.querySelectorAll('.hx2').forEach(function(b){b.style.display=two===false||open?'none':'';b.textContent=SHOW.ready?'Click once more to start':two?'Use second screen':'Notes window';
    b.title=two?'Slides on the other screen, notes on this one':'Opens the notes in their own window';});
}
function showKey(e){
  if(!SHOW||e.ctrlKey||e.metaKey||e.altKey)return;
  var d={ArrowRight:1,ArrowDown:1,PageDown:1,' ':1,Enter:1,ArrowLeft:-1,ArrowUp:-1,PageUp:-1}[e.key],t=e.target;
  if(d&&(e.key==='Enter'||e.key===' ')&&t&&t.closest&&t.closest('a,button,summary,label,input'))return;
  if(e.key==='Home')d=-1e4;if(e.key==='End')d=1e4;
  if(d){e.preventDefault();e.stopPropagation();showGo(SHOW.n+d);}
  else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();showEnd();}
}
function showGo(n){
  if(!SHOW)return;n=Math.max(1,Math.min(SHOW.list.length,n));SHOW.n=n;
  var w=SHOW.fr.contentWindow,t=w.document.getElementById('slide-'+n);w.document.querySelectorAll('details[open]').forEach(function(x){if(!x.closest('.sb'))x.open=false;});
  if(t)t.scrollIntoView({block:'start',behavior:'instant'});showNotes();
}
function showEnd(){
  if(!SHOW)return;var s=SHOW;SHOW=null;if(window.screen.removeEventListener)window.screen.removeEventListener('change',showButtons);
  if(document.fullscreenElement===s.box&&document.exitFullscreen)document.exitFullscreen().catch(function(){});
  s.box.hidden=true;s.fr.remove();$('showmsg').textContent='';document.body.classList.remove('presenting');clearInterval(s.tick);if(s.notes&&!s.notes.closed)s.notes.close();
  if(pageView()){var b=s.list[s.n-1],k=-1;doc.tabs.forEach(function(t,i){if(t.blocks.indexOf(b)>=0)k=i;});if(k>=0&&k!==cur){cur=k;render();}pgSelect(b.id);var e=pgEl(b.id);if(e)e.scrollIntoView({block:'center'});}
}
function showSay(t){$('showmsg').textContent=t;clearTimeout(SHOW.say);SHOW.say=setTimeout(function(){$('showmsg').textContent='';},9000);}
/* Chrome and Edge can place both windows after asking once. Elsewhere the notes open in a window to move by hand. */
function showSecond(){
  var S=SHOW;if(!S)return;if(S.notes&&!S.notes.closed){S.notes.focus();return;}
  if(S.ready){var r=S.ready;S.ready=null;showPlace(r);return;}
  if(!twoScreens()||!window.getScreenDetails){showWindow(null);return;}
  S.moving=true; /* the browser's question ends full screen */
  window.getScreenDetails().then(function(sd){
    if(SHOW!==S)return;setTimeout(function(){if(!S.placing)S.moving=false;},300);var other=sd.screens.filter(function(x){return x!==sd.currentScreen;})[0];if(!other){showWindow(null);return;}
    if(navigator.userActivation&&!navigator.userActivation.isActive){S.ready=[sd.currentScreen,other];showButtons();return;}
    showPlace([sd.currentScreen,other]);
  }).catch(function(){if(SHOW!==S)return;showWindow(null);});
}
function showPlace(p){
  var S=SHOW;S.moving=S.placing=true;
  S.box.requestFullscreen({screen:p[1]}).then(function(){S.full=true;},function(){if(SHOW===S)showSay('Drag this window to the second screen, then press F11.');}).then(function(){setTimeout(function(){S.moving=S.placing=false;},600);});
  showWindow(p[0]);
}
function showWindow(scr){
  var S=SHOW,w;if(!scr){S.moving=true;setTimeout(function(){S.moving=false;if(SHOW===S&&S.notes&&!S.full&&twoScreens()!==false)showSay('Drag this window to the second screen, then press F11 (on a Mac, Control-Command-F).');},900);}
  w=window.open('','hx-notes','popup'+(scr?',left='+scr.availLeft+',top='+scr.availTop+',width='+scr.availWidth+',height='+scr.availHeight:',width=1100,height=720'));
  if(!w){showSay('The browser blocked the notes window. Allow pop-ups for this page, then press the button again.');showButtons();return;}
  w.document.open();w.document.write('<!DOCTYPE html><html lang="en"><head><title>Speaker notes<\/title><\/head><body><\/body><\/html>');w.document.close();
  var d=w.document;
  S.notes=w;S.t0=S.t0||Date.now();S.size=S.size||24;
  if(scr)try{w.moveTo(scr.availLeft,scr.availTop);w.resizeTo(scr.availWidth,scr.availHeight);}catch(x){}
  var st=d.createElement('style');st.textContent=DOC_FONT+NOTES_CSS;d.head.append(st);
  function btn(id,t,fn,title){return h('button',{type:'button',id:id,title:title||'',onclick:fn},t);}
  d.body.append(h('header',null,h('span',{id:'time',text:'0:00'}),btn('zero','Restart timer',function(){S.t0=Date.now();showTick();}),h('span',{id:'count'}),btn('small','A\u2212',function(){S.size=Math.max(14,S.size-3);showNotes();},'Smaller notes'),btn('big','A+',function(){S.size=Math.min(60,S.size+3);showNotes();},'Larger notes')),
    h('div',{id:'left'},h('p',{class:'l',text:'On screen now'}),h('div',{id:'now',class:'scr'}),h('p',{class:'l',text:'Next'}),h('div',{id:'next',class:'scr'})),
    h('div',{id:'right'},h('p',{class:'l',text:'Notes'}),h('div',{id:'notes'})),
    h('footer',null,btn('prev','\u2190 Previous',function(){showGo(SHOW.n-1);}),btn('fwd','Next slide \u2192',function(){showGo(SHOW.n+1);}),h('span',{text:'The arrow keys work in either window.'}),btn('end','End',showEnd)));
  w.addEventListener('keydown',showKey,true);w.addEventListener('resize',showNotes);w.addEventListener('pagehide',function(){setTimeout(showButtons,300);});
  clearInterval(S.tick);S.tick=setInterval(showTick,500);showTick();showNotes();showButtons();w.focus();
}
function showTick(){
  if(!SHOW||!SHOW.notes)return;if(SHOW.notes.closed){SHOW.notes=null;clearInterval(SHOW.tick);showButtons();return;}
  var s=Math.floor((Date.now()-SHOW.t0)/1000);SHOW.notes.document.getElementById('time').textContent=Math.floor(s/60)+':'+('0'+s%60).slice(-2);
}
function showScreen(e,n){
  var r=e.shadowRoot||e.attachShadow({mode:'open'}),L=SHOW.list,on=false,parts=[];if(n>L.length){r.innerHTML='<p style="font:600 15px system-ui;color:#9aa;margin:0;padding:20px">End of the presentation</p>';return;}
  doc.tabs.forEach(function(t){on=false;t.blocks.forEach(function(b){if(b.type==='slide'){on=b.id===L[n-1].id;return;}if(on){var o=drawBlock(b);if(o)parts.push({h:o,half:!!b.half&&b.type!=='heading'});}});});
  SLX=slideList();var x=slideHtml({b:L[n-1],n:n,parts:parts});SLX=null;
  e.className='scr hx-no-present';e.setAttribute('data-theme',SHOW.theme||(has(THEMES,doc.options.theme)?doc.options.theme:'green'));e.style.setProperty('--u',e.clientWidth/100+'px');
  r.innerHTML='<style>'+embedCss()+':host{background:var(--ground)!important}main{padding:0!important}.sbar{display:none!important}.sl{height:auto!important;padding:0!important;display:block!important}.sf{border-radius:0!important}*{pointer-events:none}</style><main>'+x+'</main>';
}
function showNotes(){
  if(!SHOW||!SHOW.notes||SHOW.notes.closed)return;var d=SHOW.notes.document,n=SHOW.n,nt=d.getElementById('notes'),fd=SHOW.fr.contentDocument,c=fd&&fd.querySelector('input[name="hx-th"]:checked');
  SHOW.theme=c?c.id.replace('hx-th-',''):'';
  showScreen(d.getElementById('now'),n);showScreen(d.getElementById('next'),n+1);d.getElementById('count').textContent=n+' / '+SHOW.list.length;
  nt.textContent='';nt.style.fontSize=SHOW.size+'px';var ps=paras(SHOW.list[n-1].notes);(ps.length?ps:['No notes for this slide.']).forEach(function(p){nt.append(h('p',{text:p.trim()}));});nt.scrollTop=0;
}
/* Esc in full screen stops the show. Opening the notes window can also end full screen: then the show goes on in its window. */
document.addEventListener('fullscreenchange',function(){if(!SHOW||document.fullscreenElement)return;if(SHOW.moving)SHOW.full=false;else if(SHOW.full)showEnd();});
document.addEventListener('keydown',function(e){if(SHOW)showKey(e);},true);
