(function(){
if(!window.SPXSEC||!SPXSEC.requireLogin())return;
var page=document.getElementById('page');
if(!page)return;
var KEY='spx_checkin_pending';

function readQ(){
  try{
    var raw=localStorage.getItem(KEY);
    var arr=raw?JSON.parse(raw):[];
    return Object.prototype.toString.call(arr)==='[object Array]'?arr:[];
  }catch(e){return [];}
}
function writeQ(arr){
  try{localStorage.setItem(KEY,JSON.stringify(arr));return true;}catch(e){return false;}
}
function members(){
  try{return SPX.list('members')||[];}catch(e){return [];}
}
function norm(s){return String(s==null?'':s).replace(/\s+/g,'').toLowerCase();}
function findMember(raw){
  var q=norm(raw);
  if(!q)return null;
  var ms=members(),i;
  for(i=0;i<ms.length;i++){if(norm(ms[i].id)===q)return ms[i];}
  for(i=0;i<ms.length;i++){if(ms[i].phone&&norm(ms[i].phone)===q)return ms[i];}
  return null;
}
function msg(t){var el=document.getElementById('ci-msg');if(el)el.textContent=t||'';}
function renderList(){
  var box=document.getElementById('ci-list');
  if(!box)return;
  var q=readQ(),map={},html='';
  members().forEach(function(m){map[m.id]=m;});
  if(!q.length){
    box.innerHTML='<p>No pending check-ins.</p>';
    return;
  }
  q.forEach(function(p){
    var m=map[p.memberId];
    var name=(m&&m.name)?SPX.esc(m.name):'Member not in records ('+SPX.esc(String(p.memberId))+')';
    var phone=(m&&m.phone)?SPX.esc(m.phone):'No phone on file';
    html+='<div class="row">'+
      '<div><strong>'+name+'</strong><br><small>'+phone+'</small></div>'+
      '<div><button class="btn" type="button" data-act="accept" data-id="'+SPX.esc(String(p.id))+'">Accept</button> '+
      '<button class="btn" type="button" data-act="reject" data-id="'+SPX.esc(String(p.id))+'">Reject</button></div>'+
      '</div>';
  });
  box.innerHTML=html;
}
function accept(pid){
  var q=readQ(),p=null;
  q.forEach(function(x){if(String(x.id)===String(pid))p=x;});
  if(!p){msg('That request is no longer pending.');renderList();return;}
  SPX.add('attendance',{id:SPX.uid(),memberId:p.memberId,date:new Date().toISOString().slice(0,10),status:'present'});
  writeQ(q.filter(function(x){return String(x.id)!==String(pid);}));
  msg('Accepted. Attendance recorded.');
  renderList();
}
function reject(pid){
  var q=readQ(),before=q.length;
  var left=q.filter(function(x){return String(x.id)!==String(pid);});
  if(left.length===before){msg('That request is no longer pending.');renderList();return;}
  writeQ(left);
  msg('Rejected. No attendance recorded.');
  renderList();
}
function checkIn(){
  var el=document.getElementById('ci-q');
  var m=findMember(el?el.value:'');
  if(!m){msg('No member matches that id or phone.');return;}
  var q=readQ(),dup=false;
  q.forEach(function(x){if(String(x.memberId)===String(m.id))dup=true;});
  if(dup){msg('That member is already waiting in the pending list.');return;}
  q.push({id:SPX.uid(),memberId:m.id,at:new Date().toISOString()});
  if(!writeQ(q)){msg('Could not save the request in this browser (storage blocked).');return;}
  if(el)el.value='';
  msg('Request added. Owner accepts it below.');
  renderList();
}
function onClick(ev){
  var t=ev.target;
  if(!t)return;
  if(t.id==='ci-go'){checkIn();return;}
  if(!t.getAttribute)return;
  var act=t.getAttribute('data-act'),id=t.getAttribute('data-id');
  if(act==='accept')accept(id);
  else if(act==='reject')reject(id);
}
function onKey(ev){
  if(ev.key==='Enter'&&ev.target&&ev.target.id==='ci-q'){ev.preventDefault();checkIn();}
}
page.innerHTML=''+
 '<div class="card">'+
  '<h2>Check-in</h2>'+
  '<p>Type or paste a member id or phone, then press Check in. The request waits for the owner to accept it before attendance is recorded.</p>'+
  '<div class="row"><input class="input" id="ci-q" type="text" autocomplete="off" aria-label="Member id or phone" placeholder="Member id or phone"><button class="btn" id="ci-go" type="button">Check in</button></div>'+
  '<p id="ci-msg"></p>'+
  '<p>QR scan coming.</p>'+
 '</div>'+
 '<div class="card"><h2>Pending check-ins</h2><div id="ci-list"></div></div>';
if(!page.dataset.ciBound){
  page.dataset.ciBound='1';
  page.addEventListener('click',onClick);
  page.addEventListener('keydown',onKey);
}
renderList();
})();
