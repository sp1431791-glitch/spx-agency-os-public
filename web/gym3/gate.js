/* Login gate (written by sandbox session, not by a role). First run: set a passcode. Then: enter it. */
(function(){
var S=window.SPXSEC; if(!S) return;
S.requireLogin=function(){
  if(S.isLoggedIn()) return true;
  var first=!localStorage.getItem('spx_gym_v3_auth');
  var p=document.getElementById('page'); if(!p) return false;
  p.innerHTML='<div class="card" style="max-width:360px;margin:40px auto;padding:20px"><h2>'+(first?'Set owner passcode':'Owner login')+'</h2><p style="color:#9aa7cc;font-size:13px">'+(first?'Choose a passcode (8+ characters). It stays on this device only.':'Enter your passcode.')+'</p><input id="gp" type="password" autocomplete="off" style="width:100%;padding:12px;margin:10px 0;border-radius:8px;border:1px solid #1f2a52;background:#070c1c;color:#fff"><button id="gb" style="width:100%;padding:12px;border-radius:8px;border:0;background:#2f5bff;color:#fff">'+(first?'Save and open':'Open')+'</button><p id="gm" style="color:#ff8a8a;font-size:13px"></p></div>';
  document.getElementById('gb').onclick=async function(){
    var v=document.getElementById('gp').value, m=document.getElementById('gm');
    if(v.length<8){m.textContent='Use at least 8 characters.';return;}
    if(first) await S.setPasscode(v);
    if(await S.login(v)) location.reload(); else m.textContent='Wrong passcode or too many tries.';
  };
  return false;
};
})();
