/* ==========================================================================
   VELOCITY MOTORS — EXPLORE CARS & LUXURY COLLECTION FILTERING, SORTING & PAGINATION
   ========================================================================== */

(function () {
  const ITEMS_PER_PAGE = 9;

  function initExploreCars() {
    const grid = document.getElementById('cars-catalog-grid');
    if (!grid || !window.VelocityAPI) return;

    const queryInput = document.getElementById('filter-query');
    const brandSelect = document.getElementById('filter-brand');
    const bodySelect = document.getElementById('filter-body');
    const priceSelect = document.getElementById('filter-price');
    const fuelSelect = document.getElementById('filter-fuel');
    const transSelect = document.getElementById('filter-transmission');
    const sortSelect = document.getElementById('catalog-sort');
    const resetBtn = document.getElementById('filter-reset-btn');
    const clearEmptyBtn = document.getElementById('empty-reset-btn');
    const countEl = document.getElementById('catalog-result-count');
    const chipsEl = document.getElementById('active-filters-bar');
    const paginationEl = document.getElementById('catalog-pagination');
    const emptyEl = document.getElementById('catalog-empty');
    const sidebarEl = document.getElementById('filter-sidebar');
    const mobileFilterBtn = document.getElementById('mobile-filter-toggle');

    const vehicles = window.VELOCITY_DATA.vehicles;
    const uniqueBrands = [...new Set(vehicles.map((v) => v.brand))].sort();
    const uniqueBodies = window.VELOCITY_DATA.bodyTypes.map((b) => b.name);

    uniqueBrands.forEach((b) => {
      const opt = document.createElement('option');
      opt.value = b;
      opt.textContent = b;
      brandSelect.appendChild(opt);
    });

    uniqueBodies.forEach((b) => {
      const opt = document.createElement('option');
      opt.value = b;
      opt.textContent = b;
      bodySelect.appendChild(opt);
    });

    const params = new URLSearchParams(window.location.search);
    const state = {
      query: params.get('q') || '',
      brand: params.get('brand') || 'all',
      model: params.get('model') || 'all',
      bodyType: params.get('body') || 'all',
      priceRange: params.get('price') || 'all',
      fuel: params.get('fuel') || 'all',
      transmission: params.get('transmission') || 'all',
      sort: params.get('sort') || 'featured',
      page: 1
    };

    if (queryInput) queryInput.value = state.query;
    if (brandSelect) brandSelect.value = state.brand;
    if (bodySelect) bodySelect.value = state.bodyType;
    if (priceSelect) priceSelect.value = state.priceRange;
    if (fuelSelect) fuelSelect.value = state.fuel;
    if (transSelect) transSelect.value = state.transmission;
    if (sortSelect) sortSelect.value = state.sort;

    function renderChips() {
      if (!chipsEl) return;
      const chips = [];
      if (state.query) chips.push({ key: 'query', label: `Search: "${state.query}"` });
      if (state.brand !== 'all') chips.push({ key: 'brand', label: `Brand: ${state.brand}` });
      if (state.model !== 'all') chips.push({ key: 'model', label: `Model: ${state.model}` });
      if (state.bodyType !== 'all') chips.push({ key: 'bodyType', label: `Body: ${state.bodyType}` });
      if (state.priceRange !== 'all') chips.push({ key: 'priceRange', label: `Budget: ${state.priceRange}` });
      if (state.fuel !== 'all') chips.push({ key: 'fuel', label: `Fuel: ${state.fuel}` });
      if (state.transmission !== 'all') chips.push({ key: 'transmission', label: `Transmission: ${state.transmission}` });

      chipsEl.innerHTML = chips
        .map(
          (c) => `
          <span class="filter-chip">
            ${c.label}
            <button type="button" data-clear-filter="${c.key}" aria-label="Remove ${c.label}">&times;</button>
          </span>
        `
        )
        .join('');
    }

    function renderPagination(totalItems) {
      if (!paginationEl) return;
      const totalPages = Math.ceil(totalItems / ITEMS_PER_PAGE);
      if (totalPages <= 1) {
        paginationEl.innerHTML = '';
        return;
      }

      let html = `<button type="button" class="page-btn" data-page="${state.page - 1}" ${state.page <= 1 ? 'disabled' : ''}>Prev</button>`;
      for (let i = 1; i <= totalPages; i += 1) {
        html += `<button type="button" class="page-btn ${i === state.page ? 'is-active' : ''}" data-page="${i}">${i}</button>`;
      }
      html += `<button type="button" class="page-btn" data-page="${state.page + 1}" ${state.page >= totalPages ? 'disabled' : ''}>Next</button>`;
      paginationEl.innerHTML = html;
    }

    async function render() {
      const results = await window.VelocityAPI.getVehicles(state);
      const total = results.length;
      const totalPages = Math.max(1, Math.ceil(total / ITEMS_PER_PAGE));
      if (state.page > totalPages) state.page = 1;

      const start = (state.page - 1) * ITEMS_PER_PAGE;
      const pageItems = results.slice(start, start + ITEMS_PER_PAGE);

      if (countEl) countEl.textContent = String(total);
      renderChips();

      if (!pageItems.length) {
        grid.innerHTML = '';
        grid.style.display = 'none';
        if (emptyEl) emptyEl.style.display = 'block';
        if (paginationEl) paginationEl.innerHTML = '';
        return;
      }

      grid.style.display = 'grid';
      if (emptyEl) emptyEl.style.display = 'none';
      grid.innerHTML = pageItems.map((car) => window.VelocityUI.createVehicleCard(car)).join('');
      renderPagination(total);
    }

    function resetAll() {
      state.query = '';
      state.brand = 'all';
      state.model = 'all';
      state.bodyType = 'all';
      state.priceRange = 'all';
      state.fuel = 'all';
      state.transmission = 'all';
      state.sort = 'featured';
      state.page = 1;

      if (queryInput) queryInput.value = '';
      if (brandSelect) brandSelect.value = 'all';
      if (bodySelect) bodySelect.value = 'all';
      if (priceSelect) priceSelect.value = 'all';
      if (fuelSelect) fuelSelect.value = 'all';
      if (transSelect) transSelect.value = 'all';
      if (sortSelect) sortSelect.value = 'featured';
      render();
    }

    if (queryInput) {
      queryInput.addEventListener('input', () => {
        state.query = queryInput.value;
        state.page = 1;
        render();
      });
    }

    [
      [brandSelect, 'brand'],
      [bodySelect, 'bodyType'],
      [priceSelect, 'priceRange'],
      [fuelSelect, 'fuel'],
      [transSelect, 'transmission'],
      [sortSelect, 'sort']
    ].forEach(([el, key]) => {
      if (!el) return;
      el.addEventListener('change', () => {
        state[key] = el.value;
        if (key === 'brand') state.model = 'all';
        state.page = 1;
        render();
      });
    });

    if (chipsEl) {
      chipsEl.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-clear-filter]');
        if (!btn) return;
        const key = btn.getAttribute('data-clear-filter');
        state[key] = key === 'query' ? '' : 'all';
        if (key === 'query' && queryInput) queryInput.value = '';
        if (key === 'brand' && brandSelect) brandSelect.value = 'all';
        if (key === 'bodyType' && bodySelect) bodySelect.value = 'all';
        if (key === 'priceRange' && priceSelect) priceSelect.value = 'all';
        if (key === 'fuel' && fuelSelect) fuelSelect.value = 'all';
        if (key === 'transmission' && transSelect) transSelect.value = 'all';
        state.page = 1;
        render();
      });
    }

    if (paginationEl) {
      paginationEl.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-page]');
        if (!btn || btn.disabled) return;
        state.page = Number(btn.getAttribute('data-page'));
        render();
        window.scrollTo({ top: 220, behavior: 'smooth' });
      });
    }

    if (resetBtn) resetBtn.addEventListener('click', resetAll);
    if (clearEmptyBtn) clearEmptyBtn.addEventListener('click', resetAll);

    if (mobileFilterBtn && sidebarEl) {
      mobileFilterBtn.addEventListener('click', () => {
        sidebarEl.classList.toggle('is-open');
      });
    }

    render();
  }

  function initLuxuryCollection() {
    const grid = document.getElementById('luxury-collection-grid');
    if (!grid || !window.VelocityAPI) return;

    const filterBtns = document.querySelectorAll('[data-luxury-body]');

    async function renderLuxury(bodyType = 'all') {
      let cars = await window.VelocityAPI.getVehicles({ luxuryOnly: true, bodyType, sort: 'price-desc' });
      if (!cars.length && bodyType === 'all') {
        cars = await window.VelocityAPI.getVehicles({ sort: 'price-desc' });
      }
      grid.innerHTML = cars.length
        ? cars.map((car) => window.VelocityUI.createVehicleCard(car)).join('')
        : '<div class="empty-state" style="grid-column:1/-1;"><h3>No Luxury Vehicles Found</h3><p>Select "All" above to view our full collector collection.</p></div>';
    }

    filterBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        filterBtns.forEach((b) => b.classList.remove('btn-primary'));
        filterBtns.forEach((b) => b.classList.add('btn-outline'));
        btn.classList.remove('btn-outline');
        btn.classList.add('btn-primary');
        renderLuxury(btn.getAttribute('data-luxury-body'));
      });
    });

    renderLuxury('all');
  }

  document.addEventListener('DOMContentLoaded', () => {
    initExploreCars();
    initLuxuryCollection();
  });
})();
