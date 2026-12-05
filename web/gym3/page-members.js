// page-members.js
if (!SPXSEC.requireLogin('gym.html')) {
  // Access is required before rendering member data.
} else {
  const page = document.getElementById('page');

  if (page) {
    const esc = value => SPX.esc(String(value ?? ''));
    const members = SPX.list('members');
    const plans = SPX.list('plans');
    const planById = new Map(plans.map(plan => [String(plan.id), plan]));
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    function expiryStatus(member) {
      if (!member.expires) return { label: 'No expiry date', style: 'color:#aaa;' };

      const expiry = new Date(`${member.expires}T00:00:00`);
      if (Number.isNaN(expiry.getTime())) {
        return { label: 'Expiry unavailable', style: 'color:#aaa;' };
      }

      expiry.setHours(0, 0, 0, 0);
      const daysLeft = Math.ceil((expiry - today) / 86400000);

      if (daysLeft < 0) return { label: 'Expired', style: 'color:#aaa;' };
      if (daysLeft <= 7) return { label: 'Expiring in 7 days', style: 'color:#fff;' };
      return { label: 'Active', style: 'color:#fff;' };
    }

    function initials(name) {
      const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
      return (parts.length > 1
        ? parts[0][0] + parts[parts.length - 1][0]
        : (parts[0] || '?').slice(0, 2)
      ).toUpperCase();
    }

    function renderRows(query = '') {
      const normalizedQuery = query.trim().toLowerCase();
      const filtered = members.filter(member => {
        const plan = planById.get(String(member.planId));
        return [member.name, member.phone, plan?.name]
          .some(value => String(value ?? '').toLowerCase().includes(normalizedQuery));
      });

      if (!members.length) {
        return `<div class="empty-state">No members yet. Add the first member.</div>`;
      }
      if (!filtered.length) {
        return `<div class="empty-state">No members match your search.</div>`;
      }

      return `
        <div style="overflow-x:auto;">
          <table class="table" style="width:100%;border-collapse:collapse;">
            <thead>
              <tr>
                <th scope="col" style="text-align:left;">Member</th>
                <th scope="col" style="text-align:left;">Phone</th>
                <th scope="col" style="text-align:left;">Plan</th>
                <th scope="col" style="text-align:left;">Expiry</th>
              </tr>
            </thead>
            <tbody>
              ${filtered.map(member => {
                const status = expiryStatus(member);
                const photo = typeof member.photo === 'string' ? member.photo.trim() : '';
                const avatar = photo
                  ? `<img src="${esc(photo)}" alt="" style="width:40px;height:40px;border-radius:50%;object-fit:cover;">`
                  : `<span aria-hidden="true" style="width:40px;height:40px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;background:#222;color:#fff;">${esc(initials(member.name))}</span>`;
                const plan = planById.get(String(member.planId));

                return `
                  <tr>
                    <td>
                      <a href="profile.html?id=${encodeURIComponent(String(member.id ?? ''))}" style="display:inline-flex;align-items:center;gap:12px;color:inherit;text-decoration:none;">
                        ${avatar}<span>${esc(member.name || 'Unnamed member')}</span>
                      </a>
                    </td>
                    <td>${esc(member.phone || '—')}</td>
                    <td>${esc(plan?.name || '—')}</td>
                    <td><span class="chip" style="${status.style}">${esc(status.label)}</span></td>
                  </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>`;
    }

    page.innerHTML = `
      <section aria-labelledby="members-title">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:20px;">
          <h1 id="members-title">Members</h1>
          <a class="btn" href="add.html">Add Member</a>
        </div>
        <div class="card" style="padding:16px;">
          <div class="form-group" style="margin-bottom:16px;">
            <label for="members-search">Search members</label>
            <input id="members-search" type="search" autocomplete="off" placeholder="Search name, phone, or plan" style="width:100%;">
          </div>
          <div id="members-results" aria-live="polite">${renderRows()}</div>
        </div>
      </section>`;

    const search = page.querySelector('#members-search');
    const results = page.querySelector('#members-results');

    if (search && results) {
      search.addEventListener('input', () => {
        results.innerHTML = renderRows(search.value);
      });
    }
  }
}
