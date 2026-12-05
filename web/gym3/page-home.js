(function(){
if (!window.SPXSEC || !SPXSEC.requireLogin('gym.html')) return;

const members = SPX.list('members');
const attendance = SPX.list('attendance');
const payments = SPX.list('payments');

const today = new Date().toISOString().split('T')[0];

const expiring = members.filter(m => {
  const diff = (new Date(m.expiryDate) - new Date()) / 86400000;
  return diff > 0 && diff <= 7;
});

const present = attendance.filter(a => a.status === 'present' && a.date === today);
const unpaid = payments.filter(p => p.status === 'unpaid');

const renderStat = (label, count, list) => {
  const value = list.length === 0 ? 'No data yet' : SPX.esc(count.toString());
  return `
    <div class="card stat">
      <div class="stat-label">${SPX.esc(label)}</div>
      <div class="stat-value">${value}</div>
    </div>`;
};

const html = `
  <div class="grid">
    ${renderStat('Members', members.length, members)}
    ${renderStat('Present Today', present.length, present)}
    ${renderStat('Expiring in 7 days', expiring.length, expiring)}
    ${renderStat('Unpaid', unpaid.length, unpaid)}
  </div>
`;

document.getElementById('page').innerHTML = html;

})();
