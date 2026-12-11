/* ==========================================================================
   VELOCITY MOTORS — GLOBAL UI, NAVIGATION, SEARCH OVERLAY & SHARED HELPERS
   ========================================================================== */

(function () {
  const ICONS = {
    fuel: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="22" x2="15" y2="22"/><line x1="4" y1="9" x2="14" y2="9"/><path d="M14 22V4a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v18"/><path d="M14 13h2a2 2 0 0 1 2 2v2a2 2 0 0 0 2 2h0a2 2 0 0 0 2-2V9.83a2 2 0 0 0-.59-1.42L18 5"/></svg>',
    gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="2"/><circle cx="18" cy="6" r="2"/><circle cx="6" cy="18" r="2"/><path d="M6 8v8"/><path d="M18 8v4a2 2 0 0 1-2 2H6"/></svg>',
    heart: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>',
    arrowRight: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
    star: '<svg viewBox="0 0 24 24" fill="currentColor"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'
  };

  function createVehicleCard(car) {
    const saved = window.VelocityWishlist ? window.VelocityWishlist.isSaved(car.id) : false;
    const useRootPath = window.location.protocol.startsWith('http') && !window.location.pathname.includes('/templates/');
    const detailUrl = `${useRootPath ? '/' : ''}car_details.html?id=${encodeURIComponent(car.id)}`;

    return `
      <article class="vehicle-card" data-vehicle-id="${car.id}">
        <div class="vehicle-card-media">
          <a href="${detailUrl}" aria-label="View ${car.brand} ${car.model}">
            <img src="${car.image}" alt="${car.year} ${car.brand} ${car.model}" loading="lazy">
          </a>
          <span class="vehicle-year-badge">${car.year}</span>
          ${car.badge ? `<span class="vehicle-flag-badge">${car.badge}</span>` : ''}
          <button
            type="button"
            class="wishlist-toggle-btn ${saved ? 'is-saved' : ''}"
            data-wishlist-id="${car.id}"
            aria-label="Save ${car.brand} ${car.model} to wishlist"
            aria-pressed="${saved}"
          >
            ${ICONS.heart}
          </button>
        </div>
        <div class="vehicle-card-body">
          <span class="vehicle-brand">${car.brand}</span>
          <h3 class="vehicle-model">
            <a href="${detailUrl}">${car.model}</a>
          </h3>
          <div class="vehicle-price-row">
            <span class="vehicle-price">${car.priceDisplay}</span>
            <span class="vehicle-price-note">${car.mileage}</span>
          </div>
          <div class="vehicle-specs-row">
            <span class="vehicle-spec-pill">${ICONS.fuel} ${car.fuel}</span>
            <span class="vehicle-spec-pill">${ICONS.gear} ${car.transmission}</span>
          </div>
          <div class="vehicle-card-footer">
            <a href="${detailUrl}" class="vehicle-details-link">
              <span>View Details</span>
              ${ICONS.arrowRight}
            </a>
          </div>
        </div>
      </article>
    `;
  }

  function showToast(message) {
    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.setAttribute('role', 'status');
    toast.textContent = message;
    container.appendChild(toast);

    requestAnimationFrame(() => toast.classList.add('is-visible'));

    setTimeout(() => {
      toast.classList.remove('is-visible');
      setTimeout(() => toast.remove(), 320);
    }, 3200);
  }

  function initHeaderScroll() {
    const header = document.getElementById('site-header');
    if (!header) return;

    const isTransparentHero = header.classList.contains('is-transparent');
    function update() {
      if (window.scrollY > 36) {
        header.classList.add('is-scrolled');
      } else if (isTransparentHero) {
        header.classList.remove('is-scrolled');
      }
    }
    update();
    window.addEventListener('scroll', update, { passive: true });
  }

  function initMobileDrawer() {
    const drawer = document.getElementById('mobile-drawer');
    const openBtn = document.getElementById('mobile-menu-open');
    const closeBtn = document.getElementById('mobile-menu-close');
    const backdrop = document.getElementById('mobile-drawer-backdrop');
    if (!drawer || !openBtn) return;

    function open() {
      drawer.classList.add('is-open');
      document.body.style.overflow = 'hidden';
      openBtn.setAttribute('aria-expanded', 'true');
    }

    function close() {
      drawer.classList.remove('is-open');
      document.body.style.overflow = '';
      openBtn.setAttribute('aria-expanded', 'false');
    }

    openBtn.addEventListener('click', open);
    if (closeBtn) closeBtn.addEventListener('click', close);
    if (backdrop) backdrop.addEventListener('click', close);

    drawer.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', close);
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && drawer.classList.contains('is-open')) {
        close();
      }
    });
  }

  function initSearchOverlay() {
    const overlay = document.getElementById('search-overlay');
    const openBtns = document.querySelectorAll('[data-open-search]');
    const closeBtn = document.getElementById('search-overlay-close');
    const input = document.getElementById('global-search-input');
    const resultsEl = document.getElementById('global-search-results');
    if (!overlay || !input) return;

    function renderResults(query) {
      if (!resultsEl || !window.VELOCITY_DATA) return;
      const q = query.trim().toLowerCase();
      const matches = (q
        ? window.VELOCITY_DATA.vehicles.filter(
            (v) =>
              v.brand.toLowerCase().includes(q) ||
              v.model.toLowerCase().includes(q) ||
              v.bodyType.toLowerCase().includes(q)
          )
        : window.VELOCITY_DATA.vehicles.filter((v) => v.featured)
      ).slice(0, 6);

      if (!matches.length) {
        resultsEl.innerHTML = `<p style="color: var(--text-muted); grid-column: 1 / -1;">No automobiles matched "${query}". Try Porsche, BMW, AMG, or SUV.</p>`;
        return;
      }

      resultsEl.innerHTML = matches
        .map(
          (v) => `
          <a href="car_details.html?id=${encodeURIComponent(v.id)}" class="quick-result-item">
            <img class="quick-result-thumb" src="${v.image}" alt="${v.brand} ${v.model}">
            <div class="quick-result-meta">
              <h4>${v.brand} ${v.model}</h4>
              <p>${v.year} • ${v.priceDisplay} • ${v.fuel}</p>
            </div>
          </a>
        `
        )
        .join('');
    }

    function open() {
      overlay.classList.add('is-open');
      document.body.style.overflow = 'hidden';
      renderResults('');
      setTimeout(() => input.focus(), 80);
    }

    function close() {
      overlay.classList.remove('is-open');
      document.body.style.overflow = '';
    }

    openBtns.forEach((btn) => btn.addEventListener('click', open));
    if (closeBtn) closeBtn.addEventListener('click', close);

    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) close();
    });

    input.addEventListener('input', () => renderResults(input.value));
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && input.value.trim()) {
        window.location.href = `cars.html?q=${encodeURIComponent(input.value.trim())}`;
      } else if (e.key === 'Escape') {
        close();
      }
    });
  }

  function initScrollReveal() {
    const items = document.querySelectorAll('[data-reveal]');
    if (!items.length) return;

    if (!('IntersectionObserver' in window) || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      items.forEach((el) => el.classList.add('is-revealed'));
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-revealed');
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: '0px 0px -40px 0px' }
    );

    items.forEach((el) => observer.observe(el));
  }

  function initBackToTop() {
    document.querySelectorAll('[data-back-to-top]').forEach((btn) => {
      btn.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      });
    });
  }

  /* ==========================================================================
     CLIENT AUTHENTICATION & SESSION MANAGEMENT (Frontend Stage -> Django Auth)
     ========================================================================== */
  const USERS_KEY = 'vm_users_v1';
  const USER_SESSION_KEY = 'vm_user_session_v1';
  const ADMIN_SESSION_KEY = 'vm_admin_session_v1';

  // Remove legacy shared session key so User and Admin sessions stay strictly isolated
  try { localStorage.removeItem('vm_session_v1'); } catch {}

  function isAdminPage() {
    const file = (window.location.pathname.split('/').pop() || '').toLowerCase();
    return file === 'admin.html' || file === 'admin_login.html';
  }

  const DEFAULT_USERS = [
    {
      name: 'Aarav Singhania',
      email: 'client@velocitymotors.in',
      phone: '+91 98200 11223',
      password: 'Velocity@2026',
      role: 'user'
    },
    {
      name: 'Showroom Admin',
      email: 'admin@velocitymotors.in',
      phone: '+91 22 4900 8800',
      password: 'Admin@2026',
      role: 'admin'
    }
  ];

  function getUsers() {
    try {
      const raw = localStorage.getItem(USERS_KEY);
      const list = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(list) || !list.length) {
        localStorage.setItem(USERS_KEY, JSON.stringify(DEFAULT_USERS));
        return [...DEFAULT_USERS];
      }
      // Ensure both default user & admin exist even if storage was seeded earlier
      let changed = false;
      DEFAULT_USERS.forEach((def) => {
        if (!list.some((u) => u.email.toLowerCase() === def.email.toLowerCase())) {
          list.push(def);
          changed = true;
        }
      });
      if (changed) localStorage.setItem(USERS_KEY, JSON.stringify(list));
      return list;
    } catch {
      return [...DEFAULT_USERS];
    }
  }

  function saveUsers(list) {
    try {
      localStorage.setItem(USERS_KEY, JSON.stringify(list));
    } catch {
      // Ignore storage errors
    }
  }

  function getUser() {
    try {
      const key = isAdminPage() ? ADMIN_SESSION_KEY : USER_SESSION_KEY;
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function getAdminUser() {
    try {
      const raw = localStorage.getItem(ADMIN_SESSION_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function setSession(user) {
    const session = {
      name: user.name,
      email: user.email,
      phone: user.phone || '',
      role: user.role || 'user',
      signedInAt: new Date().toISOString()
    };
    try {
      const key = session.role === 'admin' ? ADMIN_SESSION_KEY : USER_SESSION_KEY;
      localStorage.setItem(key, JSON.stringify(session));
    } catch {
      // Ignore storage errors
    }
    syncHeaderAuthUI();
    return session;
  }

  function register({ name, email, phone, password }) {
    const users = getUsers();
    const normEmail = email.trim().toLowerCase();
    if (users.some((u) => u.email.toLowerCase() === normEmail)) {
      return { ok: false, error: 'An account with this email already exists. Please sign in.' };
    }
    const newUser = {
      name: name.trim(),
      email: normEmail,
      phone: (phone || '').trim(),
      password,
      role: 'user'
    };
    users.push(newUser);
    saveUsers(users);
    const session = setSession(newUser);
    return { ok: true, user: session };
  }

  function login({ email, password }) {
    const users = getUsers();
    const normEmail = email.trim().toLowerCase();
    const found = users.find((u) => u.email.toLowerCase() === normEmail && u.password === password);
    if (!found) {
      return { ok: false, error: 'Invalid email or password. Try the demo credentials or register an account.' };
    }
    const session = setSession(found);
    return { ok: true, user: session };
  }

  function logout(redirectTo) {
    try {
      const key = isAdminPage() ? ADMIN_SESSION_KEY : USER_SESSION_KEY;
      localStorage.removeItem(key);
    } catch {
      // Ignore
    }
    fetch('/api/auth/logout/', { method: 'POST', credentials: 'same-origin' }).catch(() => {});
    syncHeaderAuthUI();
    showToast('Signed out of VELOCITY MOTORS.');
    if (redirectTo) {
      window.location.href = redirectTo;
    } else {
      window.location.reload();
    }
  }

  function getCurrentRelativeUrl() {
    const file = window.location.pathname.split('/').pop() || 'home.html';
    return `${file}${window.location.search}${window.location.hash}`;
  }

  function getLoginUrl(nextUrl) {
    const target = nextUrl || getCurrentRelativeUrl();
    return `login.html?next=${encodeURIComponent(target)}`;
  }

  function getAdminLoginUrl(nextUrl) {
    const target = nextUrl || 'admin.html';
    return `admin_login.html?next=${encodeURIComponent(target)}`;
  }

  function getRegisterUrl(nextUrl) {
    const target = nextUrl || getCurrentRelativeUrl();
    return `register.html?next=${encodeURIComponent(target)}`;
  }

  function syncHeaderAuthUI() {
    const user = getUser();
    const loginIconLink = document.querySelector('.header-actions a[href^="login.html"]');
    const existingWrap = document.getElementById('header-auth-wrap');
    if (existingWrap) existingWrap.remove();

    if (user && loginIconLink) {
      loginIconLink.style.display = 'none';
      const firstName = user.name.split(' ')[0];
      const wrap = document.createElement('div');
      wrap.id = 'header-auth-wrap';
      wrap.className = 'auth-account-wrap';
      wrap.innerHTML = `
        <button type="button" class="auth-user-pill" id="auth-pill-toggle" aria-expanded="false">
          <span class="auth-user-dot" aria-hidden="true"></span>
          <span>${firstName}${user.role === 'admin' ? ' (Admin)' : ''}</span>
        </button>
        <div class="auth-dropdown" id="auth-dropdown" role="menu">
          <div class="auth-dropdown-email">${user.email}</div>
          <a href="profile.html" class="auth-dropdown-link">My Profile &amp; Receipts</a>
          ${user.role === 'admin' ? '<a href="admin.html" class="auth-dropdown-link" style="color: var(--accent-red);">Admin Dashboard</a>' : ''}
          <a href="wishlist.html#bookings" class="auth-dropdown-link">Wishlist &amp; Bookings</a>
          <button type="button" class="auth-dropdown-logout" id="header-logout-btn">Sign Out</button>
        </div>
      `;
      loginIconLink.insertAdjacentElement('afterend', wrap);

      const pillBtn = document.getElementById('auth-pill-toggle');
      const dropdown = document.getElementById('auth-dropdown');
      pillBtn?.addEventListener('click', (e) => {
        e.stopPropagation();
        const open = dropdown.classList.toggle('is-open');
        pillBtn.setAttribute('aria-expanded', String(open));
      });
      document.addEventListener('click', (e) => {
        if (!wrap.contains(e.target)) {
          dropdown.classList.remove('is-open');
          pillBtn.setAttribute('aria-expanded', 'false');
        }
      });
      document.getElementById('header-logout-btn')?.addEventListener('click', () => logout());
    } else if (loginIconLink) {
      loginIconLink.style.display = 'inline-flex';
      const current = getCurrentRelativeUrl();
      if (!current.startsWith('login.html') && !current.startsWith('register.html')) {
        loginIconLink.setAttribute('href', getLoginUrl(current));
      }
    }

    // Update mobile drawer account link
    const mobileAcc = document.querySelector('.mobile-nav-list a[href^="login.html"]');
    if (mobileAcc) {
      if (user) {
        mobileAcc.innerHTML = `<span>${user.name.split(' ')[0]} (Bookings)</span><span>07</span>`;
        mobileAcc.setAttribute('href', 'wishlist.html#bookings');
      } else {
        mobileAcc.innerHTML = '<span>Sign In</span><span>07</span>';
        mobileAcc.setAttribute('href', getLoginUrl());
      }
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    initHeaderScroll();
    initMobileDrawer();
    initSearchOverlay();
    initScrollReveal();
    initBackToTop();
    syncHeaderAuthUI();
  });

  window.VelocityUI = { ICONS, createVehicleCard, showToast, initScrollReveal };
  window.VelocityAuth = {
    getUser,
    getAdminUser,
    setSession,
    isAuthenticated: () => Boolean(getUser()),
    isAdmin: () => getAdminUser()?.role === 'admin',
    login,
    register,
    logout,
    getLoginUrl,
    getAdminLoginUrl,
    getRegisterUrl,
    syncHeaderAuthUI
  };
})();
