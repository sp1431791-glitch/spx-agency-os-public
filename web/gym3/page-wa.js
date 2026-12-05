(function(){
    // login guard
    if(!window.SPXSEC||!SPXSEC.requireLogin())return;
    const container=document.getElementById('page');
    if(!container)return;

    // helpers
    const esc=SPX.esc;
    const html=`<div class="grid">
        <div class="card">WhatsApp: OFF</div>
        <div class="card">AI agent: drafts only</div>
        <button id="draftAttendance" class="btn">Draft daily attendance messages</button>
        <div id="draftsSection" class="card"><h3>Drafts</h3><div id="draftsList"></div></div>
    </div>`;
    container.innerHTML=html;

    // render drafts
    function renderDrafts(){
        const listEl=document.getElementById('draftsList');
        Promise.resolve(SPX.list('drafts')).then(drafts=>{
            if(!drafts||drafts.length===0){
                listEl.innerHTML=`<p class="row">No drafts available.</p>`;
                return;
            }
            const rows=drafts.map(d=>{
                const approve=`<button class="btn" data-id="${esc(d.id)}">Approve</button>`;
                const discard=`<button class="btn" data-id="${esc(d.id)}">Discard</button>`;
                return `<div class="row" id="draft-${esc(d.id)}">
                    <strong>${esc(d.memberName||'')}: </strong>
                    <span>${esc(d.text||'')}</span>
                    <em>(${esc(d.status)})</em>
                    ${approve}${discard}
                </div>`;
            }).join('');
            listEl.innerHTML=rows;
            // attach listeners
            listEl.querySelectorAll('.btn').forEach(btn=>{
                btn.addEventListener('click',e=>{
                    const id=btn.dataset.id;
                    const action=btn.textContent.trim().toLowerCase();
                    if(action==='approve'){
                        Promise.resolve(SPX.update('drafts',id,{status:'approved'})).then(renderDrafts);
                    }else if(action==='discard'){
                        Promise.resolve(SPX.update('drafts',id,{status:'discarded'})).then(renderDrafts);
                    }
                });
            });
        });
    }

    // draft attendance messages
    document.getElementById('draftAttendance').addEventListener('click',()=>{
        Promise.resolve(SPX.list('members')).then(members=>{
            if(!members||members.length===0)return;
            const promises=members.map(m=>{
                const draft={
                    memberId:m.id,
                    memberName:m.name,
                    text:`Attendance for ${m.name}: Please confirm presence or provide reason for absence.`,
                    status:'draft'
                };
                return SPX.add('drafts',draft);
            });
            Promise.all(promises).then(renderDrafts);
        });
    });

    // initial render
    renderDrafts();
})();
