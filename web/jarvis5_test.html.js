
// ===================== Utility =====================
function getColorByIndex(i){ return getComputedStyle(document.documentElement).getPropertyValue(`--dept-${i}`).trim(); }

// ===================== Data =====================
let rosterData, tasksData;
async function loadData(){
  const [rres, tres] = await Promise.all([
    fetch('roster.json').then(r=>r.json()),
    fetch('tasks.json').then(t=>t.json())
  ]);
  rosterData = rres;
  tasksData = tres;
}
const DEPT_COUNT = 8;

// ===================== UI Elements =====================
const canvas = document.getElementById('graphCanvas');
const ctx = canvas.getContext('2d');
const deptListEl = document.getElementById('deptList');
const btnAll = document.getElementById('btnAll');
const rightPanelEl = document.getElementById('rightPanel');
let canvasWidth, canvasHeight;

// ===================== State =====================
let filteredDept = null; // null means all
let rotationOffset = 0;
let animationRequest = null;
let isPlaying = true;

// ===================== Helper functions =====================
function resizeCanvas(){
  canvasWidth = canvas.width = canvas.clientWidth;
  canvasHeight = canvas.height = canvas.clientHeight;
}
function clearCanvas(){
  ctx.clearRect(0,0,canvasWidth,canvasHeight);
}
function drawGlowingCircle(x,y,r,color){
  ctx.save();
  ctx.translate(x,y);
  ctx.shadowColor=color;
  ctx.shadowBlur=8;
  ctx.beginPath();
  ctx.arc(0,0,r,0,Math.PI*2);
  ctx.strokeStyle=color;
  ctx.lineWidth=2;
  ctx.stroke();
  ctx.restore();
}
function drawLine(x1,y1,x2,y2,color){
  ctx.save();
  ctx.shadowColor=color;
  ctx.shadowBlur=4;
  ctx.beginPath();
  ctx.moveTo(x1,y1);
  ctx.lineTo(x2,y2);
  ctx.strokeStyle=color;
  ctx.lineWidth=1;
  ctx.stroke();
  ctx.restore();
}
// ===================== Graph Computation =====================
const roleById = {};
let rolesArray = [];
let connections = {}; // id => [peerId]
function buildGraph(){
  rolesArray = rosterData.roster.map(r=>({...r}));
  rolesArray.forEach(r=>roleById[r.id]=r);
  // Determine depts
  rolesArray.forEach(r=>{ if(!(r.dept in connections)) connections[r.dept]={}; });
  rolesArray.forEach(r=>{connections[r.dept][r.id]=[];});
  // Build intra-dept connections (up to 4 peers) + to CEO
  const ceo = rolesArray.find(r=>r.id==='jarvis-ceo');
  rolesArray.forEach(r=>{
    if(r.id==='jarvis-ceo') return;
    const deptPeers = Object.keys(connections[r.dept]).filter(id=>id!==r.id);
    for(let i=0;i<Math.min(4,deptPeers.length);i++){
      const peerId=deptPeers[i];
      connections[r.dept][r.id].push(peerId);
      connections[r.dept][peerId].push(r.id); // ensure bidirectional
    }
    // Connect to CEO
    connections[r.dept][r.id].push('jarvis-ceo');
    connections['jarvis-ceo'] = connections['jarvis-ceo'] || {};
    connections['jarvis-ceo'][r.id] = connections['jarvis-ceo'][r.id] || [];
    connections['jarvis-ceo'][r.id].push(r.id); // to CEO
  });
  // Identify unique depts
  deckDept = Array.from(new Set(rolesArray.map(r=>r.dept)));
}
// ===================== Rendering =====================
const nodePositions = {}; // id => {x,y}
function calculatePositions(){
  nodePositions['jarvis-ceo'] = {x:canvasWidth/2, y:canvasHeight/2};
  const centerX = canvasWidth/2, centerY = canvasHeight/2;
  const ringBase = 120;
  const ringStep = 80;
  const depts = Array.from(new Set(rolesArray.map(r=>r.dept)));
  depts.forEach((dept,idx)=>{
    if(filteredDept && dept!==filteredDept) return;
    const deptRoles = rolesArray.filter(r=>r.dept===dept && r.id!=='jarvis-ceo');
    const radius = ringBase + idx*ringStep;
    const count = deptRoles.length;
    deptRoles.forEach((role, i)=>{
      const angle = (2*Math.PI*(i+timeOffset()/1000))/(count || 1);
      nodePositions[role.id] = {
        x: centerX + radius*Math.cos(angle),
        y: centerY + radius*Math.sin(angle)
      };
    });
  });
}
function timeOffset(){ return rotationOffset; }
function render(){
  clearCanvas();
  const centerX = canvasWidth/2, centerY = canvasHeight/2;
  // Draw CEO first (big glowing)
  const ceoPos=nodePositions['jarvis-ceo'] || {x:centerX,y:centerY};
  drawGlowingCircle(ceoPos.x,ceoPos.y,30,getColorByIndex(0));
  ctx.fillStyle=getColorByIndex(0);
  ctx.font="bold 16px system-ui";
  ctx.textAlign="center";
  ctx.textBaseline="middle";
  ctx.fillText("Jarvis-CEO", ceoPos.x, ceoPos.y);

  // Draw connections
  const filteredScopes = filteredDept ? [filteredDept] : Array.from(new Set(rolesArray.map(r=>r.dept)));
  filteredScopes.forEach((dept,idx)=>{
    const deptRoles = rolesArray.filter(r=>r.dept===dept && r.id!=='jarvis-ceo');
    const color=getColorByIndex(idx);
    deptRoles.forEach(role=>{
      const pos=nodePositions[role.id];
      if(!pos) return;
      drawGlowingCircle(pos.x,pos.y,12,color);
      ctx.fillStyle=color;
      ctx.font="10px system-ui";
      ctx.textAlign="center";
      ctx.textBaseline="middle";
      ctx.fillText(role.name,pos.x,pos.y);

      const peerIds = connections[dept][role.id]||[];
      peerIds.forEach(pid=>{
        if(pid==='jarvis-ceo') return;
        const target=nodePositions[pid];
        if(!target) return;
        drawLine(pos.x,pos.y,target.x,target.y,color);
      });
    });
  });

  // Draw intra-dept edges to CEO and peers not in scope? Already did.

  // Node tooltips
  // handled via mouse events below
}
function animate(){
  rotationOffset += (performance.now()%1000)/5000; // slow rotation
  calculatePositions();
  render();
  animationRequest = requestAnimationFrame(animate);
}
function startAnimation(){
  if(animationRequest) cancelAnimationFrame(animationRequest);
  animationRequest=requestAnimationFrame(animate);
}
function stopAnimation(){
  if(animationRequest){cancelAnimationFrame(animationRequest);animationRequest=null;}
}
function togglePlay(){
  isPlaying=!isPlaying;
  if(isPlaying) startAnimation(); else stopAnimation();
}

// ===================== Mouse interaction =====================
canvas.addEventListener('mousemove',e=>{
  const rect=canvas.getBoundingClientRect();
  const mx=e.clientX-rect.left, my=e.clientY-rect.top;
  let hovered = null;
  Object.entries(nodePositions).forEach(([id,pos])=>{
    const dx=pos.x-mx, dy=pos.y-my;
    if(Math.hypot(dx,dy)<12) hovered=id;
  });
  if(hovered){
    const role=roleById[hovered];
    canvas.style.cursor='pointer';
    // Display tooltip
    let tt=document.getElementById('nodeTip');
    if(!tt){
      tt=document.createElement('div');
      tt.id='nodeTip';
      tt.className='tooltip';
      canvas.appendChild(tt);
    }
    tt.textContent=role.name+` (${role.state})`;
    tt.style.left=mx+'px';
    tt.style.top=my+'px';
    tt.style.opacity=1;
  }else{
    const tt=document.getElementById('nodeTip');
    if(tt) tt.style.opacity=0;
  }
});
canvas.addEventListener('click',e=>{
  // Not used
});
  
// ===================== Left Panel =====================
function renderDeptList(){
  deptListEl.innerHTML='';
  const depts = Array.from(new Set(rolesArray.map(r=>r.dept))).sort();
  depts.forEach((dept,i)=>{
    const count=rolesArray.filter(r=>r.dept===dept).length;
    const li=document.createElement('li');
    li.className='dept';
    li.dataset.dept=dept;
    li.title='click to filter';
    li.style.background=filteredDept===dept?vw(0):'';
    li.onclick=()=>{ filteredDept=dept; renderDeptList(); drawGraph(); };

    const dot=document.createElement('div');
    dot.className='dept-dot';
    dot.style.background=getColorByIndex(i);
    li.appendChild(dot);

    li.appendChild(document.createTextNode(` ${dept} (${count})`));
    deptListEl.appendChild(li);
  });
}
btnAll.onclick=()=>{
  filteredDept=null;
  renderDeptList();
  drawGraph();
};
// ===================== Right Panel =====================
function renderAgentList(){
  rightPanelEl.innerHTML='';
  rolesArray.forEach(role=>{
    const div=document.createElement('div'); div.className='agent';
    const h4=document.createElement('h4'); h4.textContent=role.name;
    const pDept=document.createElement('p'); pDept.textContent=`Dept: ${role.dept}`;
    const pState=document.createElement('p'); pState.textContent=`State: ${role.state}`;
    const connectionsIds=occupation(role.id);
    const pConns=document.createElement('p'); pConns.textContent='Connections: ';
    connectionsIds.forEach(cid=>{
      const a=document.createElement('span'); a.className='connection'; a.textContent=roleById[cid].name;
      pConns.appendChild(a);
    });
    div.appendChild(h4); div.appendChild(pDept); div.appendChild(pState); div.appendChild(pConns);
    rightPanelEl.appendChild(div);
  });
}
function occupation(id){
  const role=roleById[id];
  const dept=role.dept;
  const ids=connections[dept][id]||[];
  return ids;
}

// ===================== Speaking =====================
const speechBtn=document.createElement('button'); speechBtn.className='button';
speechBtn.textContent='Speak Status';
document.body.prepend(speechBtn);
speechBtn.onclick=()=>speakStatus();
async function speakStatus(){
  const tasks=tasksData.tasks||[];
  const InProgress=tasks.filter(t=>t.status==='in_progress').length;
  const text=`${rolesArray.length} roles across ${DEPT_COUNT} departments. ${InProgress} tasks in progress.`;
  const utter=new SpeechSynthesisUtterance(text);
  const voices=window.speechSynthesis.getVoices();
  const minLang=voices.reduce((acc,v)=> acc?.lang.localeCompare(v.lang)||0, null);
  const best=voices.filter(v=>v.lang===minLang)[0] || voices[0];
  utter.voice=best; utter.rate=0.9;
  utter.onstart=()=>{center.classList.add('pulse');};
  utter.onend=()=>{center.classList.remove('pulse');};
// unwanted: no cancel or error check
  window.speechSynthesis.speak(utter);
}

// ===================== Draw Graph =====================
function drawGraph(){
  if(!filteredDept){
    btnAll.classList.add('active');
  }else{
    btnAll.classList.remove('active');
  }
  calculatePositions();
  render();
}
window.addEventListener('load',async()=>{
  await loadData();
  buildGraph();
  resizeCanvas();
  renderDeptList();
  renderAgentList();
  drawGraph();
  startAnimation();
  btnAll.onclick();
});
window.addEventListener('resize',()=>{
  resizeCanvas();
  drawGraph();
});
