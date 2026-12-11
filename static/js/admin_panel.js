/* ==========================================================================
   VELOCITY MOTORS — ADMIN DASHBOARD INTERACTIONS & CHART.JS INITIALIZATION
   ========================================================================== */

(function () {
  function initSidebarToggle() {
    const shell = document.getElementById('adm-shell');
    const toggleBtn = document.getElementById('adm-sidebar-toggle');
    const backdrop = document.getElementById('adm-backdrop');
    if (!shell || !toggleBtn) return;

    toggleBtn.addEventListener('click', () => {
      if (window.innerWidth <= 960) {
        shell.classList.toggle('is-mobile-open');
      } else {
        shell.classList.toggle('is-collapsed');
      }
    });

    backdrop?.addEventListener('click', () => {
      shell.classList.remove('is-mobile-open');
    });
  }

  function initProfileDropdown() {
    const btn = document.getElementById('adm-profile-btn');
    const menu = document.getElementById('adm-profile-menu');
    if (!btn || !menu) return;

    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      menu.classList.toggle('is-open');
    });

    document.addEventListener('click', (e) => {
      if (!menu.contains(e.target) && !btn.contains(e.target)) {
        menu.classList.remove('is-open');
      }
    });
  }

  function initGlobalSearch() {
    const input = document.getElementById('adm-global-search');
    const resultsBox = document.getElementById('adm-search-results');
    if (!input || !resultsBox) return;

    let timer = null;
    input.addEventListener('input', () => {
      clearTimeout(timer);
      const q = input.value.trim();
      if (!q) {
        resultsBox.classList.remove('is-open');
        resultsBox.innerHTML = '';
        return;
      }
      timer = setTimeout(async () => {
        try {
          const resp = await fetch(`/admin-panel/api/search/?q=${encodeURIComponent(q)}`);
          const data = await resp.json();
          if (!data.results || !data.results.length) {
            resultsBox.innerHTML = '<div class="adm-search-item"><span>No matches found</span></div>';
          } else {
            resultsBox.innerHTML = data.results
              .map(
                (r) => `<a href="${r.url}" class="adm-search-item"><span>${r.title}</span><span class="adm-badge">${r.type}</span></a>`
              )
              .join('');
          }
          resultsBox.classList.add('is-open');
        } catch {
          // Ignore transient network errors
        }
      }, 220);
    });

    document.addEventListener('click', (e) => {
      if (!resultsBox.contains(e.target) && e.target !== input) {
        resultsBox.classList.remove('is-open');
      }
    });
  }

  function initConfirmations() {
    document.addEventListener('submit', (e) => {
      const form = e.target;
      const msg = form.getAttribute('data-confirm');
      if (msg && !window.confirm(msg)) {
        e.preventDefault();
      }
    });
  }

  function initPasswordToggle() {
    document.querySelectorAll('[data-toggle-password]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const input = document.getElementById(btn.getAttribute('data-toggle-password'));
        if (!input) return;
        const show = input.type === 'password';
        input.type = show ? 'text' : 'password';
        btn.textContent = show ? 'Hide' : 'Show';
      });
    });
  }

  function initCharts() {
    const dataEl = document.getElementById('adm-chart-data');
    if (!dataEl || typeof window.Chart === 'undefined') return;

    const payload = JSON.parse(dataEl.textContent);
    const commonGrid = { color: '#2A3039' };
    const commonTick = { color: '#A1A7B0' };
    const instances = {};

    const revCanvas = document.getElementById('chart-revenue');
    if (revCanvas) {
      instances.revenue = new Chart(revCanvas, {
        type: 'line',
        data: {
          labels: payload.labels,
          datasets: [{
            label: 'Revenue (₹ Cr)',
            data: payload.revenues_cr,
            borderColor: '#D71920',
            backgroundColor: 'rgba(215, 25, 32, 0.16)',
            fill: true,
            tension: 0.32
          }]
        },
        options: {
          responsive: true,
          plugins: { legend: { labels: { color: '#FFFFFF' } } },
          scales: { x: { grid: commonGrid, ticks: commonTick }, y: { grid: commonGrid, ticks: commonTick } }
        }
      });
    }

    const salesCanvas = document.getElementById('chart-sales');
    if (salesCanvas) {
      instances.sales = new Chart(salesCanvas, {
        type: 'bar',
        data: {
          labels: payload.labels,
          datasets: [{
            label: 'Vehicles Sold',
            data: payload.sale_counts,
            backgroundColor: '#D71920',
            borderRadius: 6,
            barThickness: 14
          }]
        },
        options: {
          responsive: true,
          plugins: { legend: { labels: { color: '#FFFFFF' } } },
          scales: { x: { grid: { display: false }, ticks: commonTick }, y: { grid: commonGrid, ticks: { ...commonTick, stepSize: 1 } } }
        }
      });
    }

    const listingCanvas = document.getElementById('chart-listings');
    if (listingCanvas) {
      instances.listings = new Chart(listingCanvas, {
        type: 'line',
        data: {
          labels: payload.listing_labels,
          datasets: [{
            label: 'New Listings',
            data: payload.listing_counts,
            borderColor: '#38BDF8',
            backgroundColor: 'rgba(56, 189, 248, 0.14)',
            fill: true,
            tension: 0.3
          }]
        },
        options: {
          responsive: true,
          plugins: { legend: { labels: { color: '#FFFFFF' } } },
          scales: { x: { grid: commonGrid, ticks: commonTick }, y: { grid: commonGrid, ticks: { ...commonTick, stepSize: 1 } } }
        }
      });
    }

    const bookingCanvas = document.getElementById('chart-bookings');
    if (bookingCanvas) {
      instances.bookings = new Chart(bookingCanvas, {
        type: 'doughnut',
        data: {
          labels: payload.booking_labels,
          datasets: [{
            data: payload.booking_counts,
            backgroundColor: ['#22C55E', '#D71920', '#F59E0B', '#38BDF8', '#6B7280'],
            borderWidth: 0
          }]
        },
        options: {
          responsive: true,
          plugins: { legend: { position: 'bottom', labels: { color: '#FFFFFF' } } }
        }
      });
    }

    // Dynamic Date Range Switcher on Overview
    const rangeButtons = document.querySelectorAll('[data-chart-range]');
    const customBox = document.getElementById('adm-custom-date-box');
    const customApply = document.getElementById('adm-apply-custom-range');

    async function refreshCharts(params) {
      const resp = await fetch(`/admin-panel/api/analytics/?${params}`);
      const next = await resp.json();
      if (instances.revenue) {
        instances.revenue.data.labels = next.labels;
        instances.revenue.data.datasets[0].data = next.revenues_cr;
        instances.revenue.update();
      }
      if (instances.sales) {
        instances.sales.data.labels = next.labels;
        instances.sales.data.datasets[0].data = next.sale_counts;
        instances.sales.update();
      }
      if (instances.listings) {
        instances.listings.data.labels = next.listing_labels;
        instances.listings.data.datasets[0].data = next.listing_counts;
        instances.listings.update();
      }
      if (instances.bookings) {
        instances.bookings.data.labels = next.booking_labels;
        instances.bookings.data.datasets[0].data = next.booking_counts;
        instances.bookings.update();
      }
    }

    rangeButtons.forEach((btn) => {
      btn.addEventListener('click', () => {
        rangeButtons.forEach((b) => b.classList.remove('adm-btn-red'));
        btn.classList.add('adm-btn-red');
        const range = btn.getAttribute('data-chart-range');
        if (customBox) customBox.style.display = range === 'custom' ? 'flex' : 'none';
        if (range !== 'custom') refreshCharts(`range=${encodeURIComponent(range)}`);
      });
    });

    customApply?.addEventListener('click', () => {
      const start = document.getElementById('adm-range-start')?.value || '';
      const end = document.getElementById('adm-range-end')?.value || '';
      if (start && end) refreshCharts(`range=custom&start=${start}&end=${end}`);
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initSidebarToggle();
    initProfileDropdown();
    initGlobalSearch();
    initConfirmations();
    initPasswordToggle();
    initCharts();
  });
})();
