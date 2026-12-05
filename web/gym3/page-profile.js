(function(){
(async function() {
  if (!window.SPXSEC || !SPXSEC.requireLogin()) return;
  const p = document.getElementById('page');
  const id = new URLSearchParams(window.location.search).get('id');
  if (!id) return (p.innerHTML = '<div class="card">No member ID provided.</div>');

  try {
    const [m, att, pay] = await Promise.all([
      Promise.resolve(SPX.find('members', id)),
      Promise.resolve(SPX.list('attendance')).then(a => a.filter(x => x.memberId === id)),
      Promise.resolve(SPX.list('payments')).then(x => x.filter(y => y.memberId === id))
    ]);

    if (!m) return (p.innerHTML = '<div class="card">Member not found.</div>');

    const now = new Date();
    const curMo = now.getMonth();
    const curYr = now.getFullYear();
    const nextMo = (curMo + 1) % 12;
    const nextYr = curMo === 11 ? curYr + 1 : curYr;
    const daysInMo = new Date(curYr, curMo + 1, 0).getDate();
    
    const pres = att.filter(a => {
      const d = new Date(a.date);
      return d.getMonth() === curMo && d.getFullYear() === curYr;
    }).length;

    const isPaid = pay.some(p => {
      const d = new Date(p.date);
      return d.getMonth() === nextMo && d.getFullYear() === nextYr;
    });

    p.innerHTML = `
      <div class="row"><a href="members.html" class="btn-text">← Back</a></div>
      <div class="card">
        <div class="row" style="align-items:center; gap:12px;">
          <img alt="member photo" src="${m.photo || ''}" style="width:48px;height:48px;border-radius:8px;object-fit:cover;background:#222;">
          <div>
            <div style="font-weight:600;font-size:20px;">${SPX.esc(m.name)}</div>
            <div style="color:#aaa;font-size:14px;">${SPX.esc(m.phone)}</div>
          </div>
        </div>
      </div>
      <div class="grid" style="margin-top:12px;">
        <div class="card">
          <div style="font-size:12px;color:#aaa;text-transform:uppercase;">Plan</div>
          <div style="font-weight:500;">${SPX.esc((SPX.find('plans',m.planId||m.plan)||{}).name||m.plan)}</div>
        </div>
        <div class="card">
          <div style="font-size:12px;color:#aaa;text-transform:uppercase;">Start Date</div>
          <div style="font-size:14px;">${SPX.esc(m.start_date)}</div>
        </div>
      </div>
      <div class="grid" style="margin-top:12px;">
        <div class="card">
          <div style="font-size:12px;color:#aaa;text-transform:uppercase;">Expiry</div>
          <div style="font-size:14px;">${SPX.esc(m.expiry)}</div>
        </div>
        <div class="card">
          <div style="font-size:12px;color:#aaa;text-transform:uppercase;">Status</div>
          <div style="font-size:14px;font-weight:500;">Next month paid: ${isPaid ? 'yes' : 'no'}</div>
        </div>
      </div>
      <div class="card" style="margin-top:12px;">
        <div style="font-size:12px;color:#aaa;text-transform:uppercase;margin-bottom:8px;">Attendance (This Month)</div>
        <div class="row" style="justify-content:space-between;">
          <span>Present: ${pres}</span><span>Absent: ${Math.max(0, (function(){var st=new Date(m.joined||m.start||now);var from=(st.getFullYear()===curYr&&st.getMonth()===curMo)?st.getDate():1;return now.getDate()-from+1;})() - pres)} (days since join or month start)</span>
        </div>
      </div>
      <div class="card" style="margin-top:12px;">
        <div style="font-size:12px;color:#aaa;text-transform:uppercase;margin-bottom:8px;">Payment History</div>
        ${pay.length ? pay.map(p => `
          <div class="row" style="font-size:14px;justify-content:space-between;">
            <span>${p.date}</span>
            <span>${SPX.esc(p.amount)}</span>
          </div>
        `).join('') : '<div style="color:#666;font-size:14px;">No payment records found.</div>'}
      </div>
      <div class="row" style="margin-top:12px;">
        <button class="btn" style="width:100%" onclick="SPX.add('drafts',{memberId:'${id}', type:'payment_request', date:'${new Date().toISOString().split('T')[0]}'})">Request Payment (Draft)</button>
      </div>
    `;
  } catch (e) {
    p.innerHTML = '<div class="card">Error loading profile data.</div>';
  }
})();

})();
