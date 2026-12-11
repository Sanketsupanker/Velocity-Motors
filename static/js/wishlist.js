/* ==========================================================================
   VELOCITY MOTORS — WISHLIST STATE & RENDERING
   Persists saved vehicles in localStorage across all showroom pages.
   ========================================================================== */

(function () {
  const STORAGE_KEY = 'vm_wishlist_v1';

  function getIds() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveIds(ids) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(ids));
    } catch {
      // Ignore storage quota errors in restricted mode
    }
    syncBadges();
  }

  function isSaved(id) {
    return getIds().includes(id);
  }

  function toggle(id) {
    const ids = getIds();
    const exists = ids.includes(id);
    const next = exists ? ids.filter((item) => item !== id) : [...ids, id];
    saveIds(next);

    document.querySelectorAll(`[data-wishlist-id="${id}"]`).forEach((btn) => {
      btn.classList.toggle('is-saved', !exists);
      btn.setAttribute('aria-pressed', String(!exists));
    });

    if (window.VelocityUI && window.VelocityUI.showToast) {
      const car = window.VELOCITY_DATA?.vehicles.find((v) => v.id === id);
      const label = car ? `${car.brand} ${car.model}` : 'Vehicle';
      window.VelocityUI.showToast(
        exists ? `${label} removed from your wishlist.` : `${label} saved to your wishlist.`
      );
    }

    return !exists;
  }

  function clearAll() {
    saveIds([]);
    if (document.getElementById('wishlist-grid')) {
      renderWishlistPage();
    }
  }

  function syncBadges() {
    const count = getIds().length;
    document.querySelectorAll('[data-wishlist-count]').forEach((badge) => {
      badge.textContent = String(count);
      badge.classList.toggle('has-items', count > 0);
    });
  }

  function renderWishlistPage() {
    const grid = document.getElementById('wishlist-grid');
    const empty = document.getElementById('wishlist-empty');
    const countEl = document.getElementById('wishlist-total-count');
    const clearBtn = document.getElementById('clear-wishlist-btn');
    if (!grid) return;

    const ids = getIds();
    const cars = window.VELOCITY_DATA.vehicles.filter((v) => ids.includes(v.id));

    if (countEl) countEl.textContent = String(cars.length);
    if (clearBtn) clearBtn.style.display = cars.length ? 'inline-flex' : 'none';

    if (!cars.length) {
      grid.innerHTML = '';
      grid.style.display = 'none';
      if (empty) empty.style.display = 'block';
      return;
    }

    grid.style.display = 'grid';
    if (empty) empty.style.display = 'none';
    grid.innerHTML = cars.map((car) => window.VelocityUI.createVehicleCard(car)).join('');
  }

  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-wishlist-id]');
    if (!btn) return;
    e.preventDefault();
    e.stopPropagation();
    const id = btn.getAttribute('data-wishlist-id');
    toggle(id);
    if (document.getElementById('wishlist-grid')) {
      renderWishlistPage();
    }
  });

  document.addEventListener('DOMContentLoaded', () => {
    syncBadges();
    renderWishlistPage();

    const clearBtn = document.getElementById('clear-wishlist-btn');
    if (clearBtn) {
      clearBtn.addEventListener('click', () => {
        clearAll();
        if (window.VelocityUI?.showToast) {
          window.VelocityUI.showToast('Wishlist cleared.');
        }
      });
    }
  });

  window.VelocityWishlist = { getIds, isSaved, toggle, clearAll, syncBadges, renderWishlistPage };
})();
