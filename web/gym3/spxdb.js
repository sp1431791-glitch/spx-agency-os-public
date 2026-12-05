/* spxdb.js – SPX GYM OS v3 localStorage data layer
 *
 * Usage:
 *   <script src="spxdb.js"></script>
 *   window.SPX.list('members')
 *
 * All data is stored under the key `spx_gym_v3`.
 * No network calls, no secrets, no hard‑coded keys other than the storage key.
 */

(function () {
  const STORAGE_KEY = 'spx_gym_v3';

  /* ---------- Storage Helpers ---------- */
  function loadData() {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return initEmpty();
    try {
      const obj = JSON.parse(raw);
      if (validateStructure(obj)) return obj;
    } catch (_) {}
    return initEmpty(); // fall back to fresh data on corrupt entry
  }

  function saveData(data) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  }

  /* ---------- Initial Empty Structure ---------- */
  function initEmpty() {
    const data = {
      members: [],
      plans: [],
      payments: [],
      attendance: [],
      classes: [],
      staff: [],
      drafts: [],
    };
    saveData(data);
    return data;
  }

  /* ---------- Normalise (sandbox glue: pages use different field names) ---------- */
  function norm(c, o) {
    o = Object.assign({}, o);
    if (c === 'members') {
      if (!o.planId && o.plan) o.planId = o.plan;
      if (!o.plan && o.planId) o.plan = o.planId;
      if (!o.joined && o.start) o.joined = o.start;
      if (!o.start && o.joined) o.start = o.joined;
      if (!o.expires && o.expiryDate) o.expires = o.expiryDate;
      if (!o.expiryDate && o.expires) o.expiryDate = o.expires;
      if (!o.start_date) o.start_date = o.joined || o.start;
      if (!o.expiry) o.expiry = o.expires || o.expiryDate;
      if (!o.created) o.created = Date.now();
    }
    if (c === 'attendance') {
      if (!o.ts && o.date) o.ts = o.date;
      if (!o.date && o.ts) o.date = String(o.ts).slice(0, 10);
      if (!o.status) o.status = 'present';
    }
    if (c === 'drafts') {
      if (!o.text && o.body) o.text = o.body;
      if (o.status === 'discarded') o.status = 'rejected';
      if (!o.created || typeof o.created === 'number') o.created = new Date(o.created || Date.now()).toISOString();
    }
    return o;
  }

  /* ---------- Validation ---------- */
  function isISODate(str) {
    return !isNaN(Date.parse(str));
  }

  function validateMember(o) {
    if (!o.id || !o.name || !o.phone) return false;
    if (o.name.trim() === '') return false;
    if (!/^\d{10,13}$/.test(o.phone)) return false;
    if ((o.joined && !isISODate(o.joined)) || (o.expires && !isISODate(o.expires))) return false;
    return true;
  }

  function validatePlan(o) {
    if (!o.id || !o.name || typeof o.days !== 'number' || typeof o.price !== 'number')
      return false;
    if (o.name.trim() === '' || o.days <= 0 || o.price < 0) return false;
    return true;
  }

  function validatePayment(o) {
    if (!o.id || !o.memberId || typeof o.amount !== 'number' || !o.method || !o.date)
      return false;
    if (o.amount < 0 || !isISODate(o.date)) return false;
    return true;
  }

  function validateAttendance(o) {
    if (!o.id || !o.memberId || !(o.ts || o.date)) return false;
    if (!isISODate(o.ts || o.date)) return false;
    return true;
  }

  function validateClass(o) {
    if (
      !o.id ||
      !o.title ||
      !o.trainerId ||
      !o.start ||
      !o.end ||
      typeof o.capacity !== 'number' ||
      !Array.isArray(o.memberIds)
    )
      return false;
    if (o.title.trim() === '' || o.capacity < 0 || !isISODate(o.start) || !isISODate(o.end))
      return false;
    return true;
  }

  function validateStaff(o) {
    if (!o.id || !o.name || !o.role) return false;
    if (o.name.trim() === '' || o.role.trim() === '') return false;
    return true;
  }

  function validateDraft(o) {
    if (!o.id || !o.memberId || !o.text || !o.status) return false;
    if (!['draft', 'approved', 'rejected'].includes(o.status)) return false;
    return true;
  }

  function validateStructure(d) {
    const { members, plans, payments, attendance, classes, staff, drafts } = d;
    if (!Array.isArray(members) || !Array.isArray(plans) || !Array.isArray(payments)
      || !Array.isArray(attendance) || !Array.isArray(classes)
      || !Array.isArray(staff) || !Array.isArray(drafts))
      return false;

    for (const m of members) if (!validateMember(m)) return false;
    for (const p of plans) if (!validatePlan(p)) return false;
    for (const p of payments) if (!validatePayment(p)) return false;
    for (const a of attendance) if (!validateAttendance(a)) return false;
    for (const c of classes) if (!validateClass(c)) return false;
    for (const s of staff) if (!validateStaff(s)) return false;
    for (const d of drafts) if (!validateDraft(d)) return false;
    return true;
  }

  /* ---------- Core API ---------- */
  const SPX = {
    // Escape for HTML
    esc(s) {
      return String(s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    },

    // Generate a unique-ish ID
    uid() {
      return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    },

    // List all items in a collection (returns shallow copy)
    list(c) {
      const data = loadData();
      return data[c] ? [...data[c]] : [];
    },

    // Find a single item by id
    find(c, id) {
      const data = loadData();
      return data[c]?.find((i) => i.id === id) || null;
    },

    // Add new object to collection (validates and checks unique id)
    add(c, obj) {
      obj = norm(c, obj);
      const data = loadData();
      if (!Array.isArray(data[c])) throw new Error(`Unknown collection ${c}`);
      if (data[c].some((i) => i.id === obj.id))
        throw new Error(`Duplicate id ${obj.id} in ${c}`);

      const validator = {
        members: validateMember,
        plans: validatePlan,
        payments: validatePayment,
        attendance: validateAttendance,
        classes: validateClass,
        staff: validateStaff,
        drafts: validateDraft,
      }[c];

      if (!validator(obj)) throw new Error(`Validation failed for ${c}`);
      data[c].push(obj);
      saveData(data);
    },

    // Update existing item with patch
    update(c, id, patch) {
      const data = loadData();
      if (!Array.isArray(data[c])) throw new Error(`Unknown collection ${c}`);
      const idx = data[c].findIndex((i) => i.id === id);
      if (idx === -1) throw new Error(`No ${c} with id ${id}`);
      const old = data[c][idx];
      const updated = norm(c, { ...old, ...patch });

      const validator = {
        members: validateMember,
        plans: validatePlan,
        payments: validatePayment,
        attendance: validateAttendance,
        classes: validateClass,
        staff: validateStaff,
        drafts: validateDraft,
      }[c];

      if (!validator(updated)) throw new Error(`Validation failed for ${c}`);
      data[c][idx] = updated;
      saveData(data);
    },

    // Remove item by id
    remove(c, id) {
      const data = loadData();
      if (!Array.isArray(data[c])) throw new Error(`Unknown collection ${c}`);
      const newArr = data[c].filter((i) => i.id !== id);
      if (newArr.length === data[c].length) throw new Error(`No ${c} with id ${id}`);
      data[c] = newArr;
      saveData(data);
    },

    // Export whole structure to JSON string
    exportJSON() {
      const data = loadData();
      return JSON.stringify(data, null, 2);
    },

    // Import JSON string (validates entire structure)
    importJSON(text) {
      try {
        const parsed = JSON.parse(text);
        if (!validateStructure(parsed)) throw new Error('Structure validation failed');
        saveData(parsed);
      } catch (e) {
        throw new Error(`Import failed: ${e.message}`);
      }
    },

    // Returns members whose expires date is within <days> from now
    expiringWithin(days) {
      const data = loadData();
      const now = new Date();
      const limit = new Date(now.getTime() + days * 86400000);
      return data.members.filter((m) => {
        const exp = new Date(m.expires);
        return exp >= now && exp <= limit;
      });
    },
  };

  /* Expose the API */
  window.SPX = SPX;
})();
