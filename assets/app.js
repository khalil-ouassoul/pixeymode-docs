
(function(){
var search=document.getElementById('game-search');
var links=[].slice.call(document.querySelectorAll('.game-link'));
var none=document.getElementById('no-results');
function filterGames(q){q=(q||'').trim().toLowerCase();var shown=0;
 links.forEach(function(a){var hit=!q||(a.dataset.search+' '+a.textContent.toLowerCase()).indexOf(q)>-1;
  a.style.display=hit?'':'none';if(hit)shown++;});
 if(none)none.hidden=shown>0;}
if(search)search.addEventListener('input',function(){filterGames(search.value);});
document.addEventListener('keydown',function(e){
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();
  var sb=document.getElementById('sidebar');if(sb)sb.classList.add('open');
  if(search){search.focus();search.select();}}});
var btn=document.getElementById('menu-btn'),sb=document.getElementById('sidebar');
if(btn&&sb)btn.addEventListener('click',function(){
 var open=sb.classList.toggle('open');btn.setAttribute('aria-expanded',open);});
document.querySelectorAll('[data-copy]').forEach(function(b){
 b.addEventListener('click',function(){
  var done=function(){b.textContent=window.pixeyT?pixeyT('Copied ✓'):'Copied ✓';setTimeout(function(){b.textContent=window.pixeyT?pixeyT('Copy'):'Copy';},1600);};
  if(navigator.clipboard&&navigator.clipboard.writeText)
    navigator.clipboard.writeText(b.dataset.copy).then(done,done);else done();});});
var ts=document.getElementById('table-search'),sf=document.getElementById('status-filter');
var rows=[].slice.call(document.querySelectorAll('#games-table tbody tr'));
var count=document.getElementById('row-count');
function filterTable(){var q=ts?ts.value.trim().toLowerCase():'',s=sf?sf.value:'',shown=0;
 rows.forEach(function(r){var hit=(!q||r.textContent.toLowerCase().indexOf(q)>-1)&&(!s||r.dataset.status===s);
  r.style.display=hit?'':'none';if(hit)shown++;});
 if(count)count.textContent=window.pixeyT?pixeyT(shown+' of '+rows.length+' games shown'):(shown+' of '+rows.length+' games shown');}
if(ts)ts.addEventListener('input',filterTable);
if(sf)sf.addEventListener('change',filterTable);
filterTable();
document.addEventListener('pixey-lang',filterTable);
})();
