
(function(){
var RAW=window.PIXEY_I18N_AR||{}, TITLES=window.PIXEY_TITLES||[], DICT={};
Object.keys(RAW).forEach(function(k){DICT[k.replace(/\s+/g,' ')]=RAW[k];});
var lang='en';
try{lang=localStorage.getItem('pixeymode-docs-lang')==='ar'?'ar':'en';}catch(e){}
function normalize(s){for(var i=0;i<TITLES.length;i++){if(s.indexOf(TITLES[i])>-1)s=s.split(TITLES[i]).join('{TITLE}');}return s;}
function denormalize(s,orig){for(var i=0;i<TITLES.length;i++){if(orig.indexOf(TITLES[i])>-1)s=s.split('{TITLE}').join(TITLES[i]);}return s;}
function translate(s){
 if(lang!=='ar')return s;
 var t=s.trim().replace(/\s+/g,' '); if(!t)return s;
 var hit=DICT[t];
 if(hit===undefined){var n=normalize(t); if(DICT[n]!==undefined)hit=denormalize(DICT[n],t);}
 if(hit===undefined){
   var m=t.match(/^(\d+) of (\d+) games shown$/);
   if(m&&DICT['{n} of {total} games shown'])hit=DICT['{n} of {total} games shown'].replace('{n}',m[1]).replace('{total}',m[2]);
 }
 if(hit===undefined)return s;
 var lead=s.match(/^\s*/)[0], tail=s.match(/\s*$/)[0];
 return lead+hit+tail;
}
window.pixeyT=function(s){return translate(s);};
var origText=new Map(), origAttr=new Map();
function collect(){
 var walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
   var p=n.parentNode; if(!p)return NodeFilter.FILTER_REJECT;
   var tag=p.nodeName; if(tag==='SCRIPT'||tag==='STYLE'||tag==='CODE')return NodeFilter.FILTER_REJECT;
   return n.nodeValue.trim()?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT;}});
 var nodes=[]; while(walker.nextNode())nodes.push(walker.currentNode);
 nodes.forEach(function(n){if(!origText.has(n))origText.set(n,n.nodeValue);});
 document.querySelectorAll('[placeholder],[title],[aria-label],[alt]').forEach(function(el){
   ['placeholder','title','aria-label','alt'].forEach(function(a){
     if(el.hasAttribute(a)&&!origAttr.has(el+'|'+a))origAttr.set(el+'|'+a,el.getAttribute(a));});});
}
function apply(){
 document.documentElement.lang=lang==='ar'?'ar':'en';
 document.documentElement.dir=lang==='ar'?'rtl':'ltr';
 origText.forEach(function(orig,node){node.nodeValue=translate(orig);});
 document.querySelectorAll('[placeholder],[title],[aria-label],[alt]').forEach(function(el){
   ['placeholder','title','aria-label','alt'].forEach(function(a){
     var k=el.dataset['orig_'+a.replace('-','_')];
     if(k!==undefined)el.setAttribute(a,translate(k));});});
 document.querySelectorAll('[data-lang-only]').forEach(function(el){
   el.hidden=el.dataset.langOnly!==lang;});
 document.querySelectorAll('.lang-toggle button').forEach(function(b){
   b.classList.toggle('active',b.dataset.lang===lang);
   b.setAttribute('aria-pressed',b.dataset.lang===lang?'true':'false');});
 document.dispatchEvent(new Event('pixey-lang'));
}
function storeAttrs(){
 document.querySelectorAll('[placeholder],[title],[aria-label],[alt]').forEach(function(el){
   ['placeholder','title','aria-label','alt'].forEach(function(a){
     if(el.hasAttribute(a))el.dataset['orig_'+a.replace('-','_')]=el.getAttribute(a);});});
}
var bar=document.createElement('div');bar.className='lang-toggle';bar.setAttribute('role','group');
bar.setAttribute('aria-label','Language / اللغة');
bar.innerHTML='<button type="button" data-lang="en">EN</button><button type="button" data-lang="ar" lang="ar">عربي</button>';
(document.querySelector('.topbar')||document.body).appendChild(bar);
bar.addEventListener('click',function(e){
 var b=e.target.closest('button'); if(!b)return;
 lang=b.dataset.lang;
 try{localStorage.setItem('pixeymode-docs-lang',lang);}catch(err){}
 apply();
});
collect();storeAttrs();apply();
})();
