// spxsec.js
window.SPXSEC = {
  passcodeSalt: null,
  attemptCount: 0,
  attemptTimeout: 0,
  sessionToken: null,

  setPasscode: async function(pass) {
    if (pass.length < 8) {
      throw new Error('Passcode must be at least 8 characters');
    }
    const salt = crypto.getRandomValues(new Uint8Array(16));
    const saltBase64 = btoa(String.fromCharCode(...salt));
    localStorage.setItem('spx_gym_v3_auth', saltBase64);
    const key = await crypto.subtle.importKey(
      'raw',
      new TextEncoder().encode(pass),
      { name: 'PBKDF2' },
      false,
      ['deriveKey']
    );
    const derivedKey = await crypto.subtle.deriveKey(
      {
        name: 'PBKDF2',
        salt: salt,
        iterations: 210000,
        hash: 'SHA-256'
      },
      key,
      { name: 'AES-GCM', length: 256 },
      true,
      ['encrypt', 'decrypt']
    );
    const storedKey = await crypto.subtle.exportKey('raw', derivedKey);
    localStorage.setItem('spx_gym_v3_auth_key', btoa(String.fromCharCode(...new Uint8Array(storedKey))));
  },

  verify: async function(pass) {
    const saltBase64 = localStorage.getItem('spx_gym_v3_auth');
    if (!saltBase64) {
      return false;
    }
    const salt = new Uint8Array(atob(saltBase64).split('').map(c => c.charCodeAt(0)));
    const key = await crypto.subtle.importKey(
      'raw',
      new TextEncoder().encode(pass),
      { name: 'PBKDF2' },
      false,
      ['deriveKey']
    );
    const derivedKey = await crypto.subtle.deriveKey(
      {
        name: 'PBKDF2',
        salt: salt,
        iterations: 210000,
        hash: 'SHA-256'
      },
      key,
      { name: 'AES-GCM', length: 256 },
      true,
      ['encrypt', 'decrypt']
    );
    const storedKey = await crypto.subtle.exportKey('raw', derivedKey);
    const storedKeyBase64 = localStorage.getItem('spx_gym_v3_auth_key');
    return storedKeyBase64 === btoa(String.fromCharCode(...new Uint8Array(storedKey)));
  },

  attemptLimiter: function() {
    const attemptCount = localStorage.getItem('spx_gym_v3_attempt_count');
    if (attemptCount) {
      this.attemptCount = parseInt(attemptCount);
      const attemptTimeout = localStorage.getItem('spx_gym_v3_attempt_timeout');
      if (attemptTimeout && Date.now() < parseInt(attemptTimeout)) {
        this.attemptTimeout = parseInt(attemptTimeout);
        return false;
      }
    }
    return true;
  },

  login: async function(pass) {
    if (!this.attemptLimiter()) {
      return false;
    }
    if (await this.verify(pass)) {
      this.sessionToken = crypto.randomUUID();
      sessionStorage.setItem('spx_gym_v3_session_token', this.sessionToken);
      this.touch();
      return true;
    } else {
      this.attemptCount++;
      localStorage.setItem('spx_gym_v3_attempt_count', this.attemptCount);
      if (this.attemptCount >= 5) {
        const timeout = 5 * 60 * 1000 * Math.pow(2, this.attemptCount - 5);
        this.attemptTimeout = Date.now() + timeout;
        localStorage.setItem('spx_gym_v3_attempt_timeout', this.attemptTimeout);
      }
      return false;
    }
  },

  touch: function() {
    const sessionToken = sessionStorage.getItem('spx_gym_v3_session_token');
    if (sessionToken) {
      const timeout = 15 * 60 * 1000;
      const touchTimeout = localStorage.getItem('spx_gym_v3_touch_timeout');
      if (touchTimeout && Date.now() < parseInt(touchTimeout)) {
        return;
      }
      localStorage.setItem('spx_gym_v3_touch_timeout', Date.now() + timeout);
    }
  },

  isLoggedIn: function() {
    const sessionToken = sessionStorage.getItem('spx_gym_v3_session_token');
    const touchTimeout = localStorage.getItem('spx_gym_v3_touch_timeout');
    return sessionToken && (!touchTimeout || Date.now() < parseInt(touchTimeout));
  },

  logout: function() {
    sessionStorage.removeItem('spx_gym_v3_session_token');
    localStorage.removeItem('spx_gym_v3_touch_timeout');
  },

  requireLogin: function(redirectIfNot) {
    if (!this.isLoggedIn()) {
      if (redirectIfNot) {
        window.location.href = redirectIfNot;
      }
      return false;
    }
    return true;
  },

  exportMember: function(id) {
    const members = window.SPX.collections.get('members');
    const member = members.find(m => m.id === id);
    if (member) {
      // Remove the member and their payments, attendance, drafts
      window.SPX.collections.remove('members', member);
      window.SPX.collections.remove('payments', p => p.memberId === id);
      window.SPX.collections.remove('attendance', a => a.memberId === id);
      window.SPX.collections.remove('drafts', d => d.memberId === id);
      return 1;
    }
    return 0;
  },

  eraseMember: function(id) {
    return this.exportMember(id);
  },

  recordConsent: function(memberId, purpose, text) {
    const consents = window.SPX.collections.get('consents');
    consents.push({ memberId, purpose, text });
    window.SPX.add('consents', consents);
  }
};

console.log(window.SPXSEC.setPasscode('mysecretpass'));
console.log(window.SPXSEC.verify('mysecretpass'));
console.log(window.SPXSEC.attemptLimiter());
console.log(window.SPXSEC.login('mysecretpass'));
console.log(window.SPXSEC.touch());
console.log(window.SPXSEC.isLoggedIn());
console.log(window.SPXSEC.exportMember(1));
console.log(window.SPXSEC.recordConsent(1, 'example purpose', 'example text'));
