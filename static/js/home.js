/* ==========================================================================
   VELOCITY MOTORS — HOMEPAGE INTERACTIONS
   Cascading search dropdowns, featured cars, brands, body styles, testimonials, newsletter
   ========================================================================== */

(function () {
  function initHomeSearch() {
    const form = document.getElementById('home-search-form');
    const brandSelect = document.getElementById('search-brand');
    const modelSelect = document.getElementById('search-model');
    const priceSelect = document.getElementById('search-price');
    const fuelSelect = document.getElementById('search-fuel');
    const transSelect = document.getElementById('search-transmission');
    const matchCountEl = document.getElementById('search-live-count');

    if (!form || !brandSelect || !window.VELOCITY_DATA) return;

    const vehicles = window.VELOCITY_DATA.vehicles;
    const uniqueBrands = [...new Set(vehicles.map((v) => v.brand))].sort();
    uniqueBrands.forEach((b) => {
      const opt = document.createElement('option');
      opt.value = b;
      opt.textContent = b;
      brandSelect.appendChild(opt);
    });

    function populateModels(selectedBrand) {
      modelSelect.innerHTML = '<option value="all">All Models</option>';
      const filtered =
        selectedBrand && selectedBrand !== 'all'
          ? vehicles.filter((v) => v.brand === selectedBrand)
          : vehicles;

      const models = [...new Set(filtered.map((v) => v.model))];
      models.forEach((m) => {
        const opt = document.createElement('option');
        opt.value = m;
        opt.textContent = m;
        modelSelect.appendChild(opt);
      });
    }

    async function updateLiveCount() {
      if (!matchCountEl || !window.VelocityAPI) return;
      const results = await window.VelocityAPI.getVehicles({
        brand: brandSelect.value,
        model: modelSelect.value,
        priceRange: priceSelect.value,
        fuel: fuelSelect.value,
        transmission: transSelect.value
      });
      matchCountEl.textContent = String(results.length);
    }

    populateModels('all');
    updateLiveCount();

    brandSelect.addEventListener('change', () => {
      populateModels(brandSelect.value);
      updateLiveCount();
    });

    [modelSelect, priceSelect, fuelSelect, transSelect].forEach((sel) => {
      sel.addEventListener('change', updateLiveCount);
    });

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const params = new URLSearchParams();
      if (brandSelect.value !== 'all') params.set('brand', brandSelect.value);
      if (modelSelect.value !== 'all') params.set('model', modelSelect.value);
      if (priceSelect.value !== 'all') params.set('price', priceSelect.value);
      if (fuelSelect.value !== 'all') params.set('fuel', fuelSelect.value);
      if (transSelect.value !== 'all') params.set('transmission', transSelect.value);
      const qs = params.toString();
      window.location.href = qs ? `cars.html?${qs}` : 'cars.html';
    });
  }

  function renderFeaturedVehicles() {
    const grid = document.getElementById('featured-vehicles-grid');
    if (!grid || !window.VELOCITY_DATA) return;

    const featured = window.VELOCITY_DATA.vehicles.filter((v) => v.featured).slice(0, 4);
    grid.innerHTML = featured.map((car) => window.VelocityUI.createVehicleCard(car)).join('');
  }

  function renderBrands() {
    const grid = document.getElementById('brands-grid');
    if (!grid || !window.VELOCITY_DATA) return;

    grid.innerHTML = window.VELOCITY_DATA.brands
      .map(
        (b) => `
        <a href="cars.html?brand=${encodeURIComponent(b.name)}" class="brand-tile">
          <span class="brand-tile-monogram">${b.code}</span>
          <span class="brand-tile-name">${b.name}</span>
        </a>
      `
      )
      .join('');
  }

  function renderBodyTypes() {
    const grid = document.getElementById('body-types-grid');
    if (!grid || !window.VELOCITY_DATA) return;

    grid.innerHTML = window.VELOCITY_DATA.bodyTypes
      .map(
        (cat) => `
        <a href="cars.html?body=${encodeURIComponent(cat.name)}" class="body-type-card">
          <img src="${cat.image}" alt="${cat.name}" loading="lazy">
          <div class="body-type-overlay"></div>
          <div class="body-type-content">
            <div>
              <h3 class="body-type-title">${cat.name}</h3>
              <p class="body-type-desc">${cat.desc}</p>
            </div>
            <span class="body-type-arrow" aria-hidden="true">
              ${window.VelocityUI.ICONS.arrowRight}
            </span>
          </div>
        </a>
      `
      )
      .join('');
  }

  function initTestimonialsSlider() {
    const track = document.getElementById('testimonials-track');
    const dotsEl = document.getElementById('testimonials-dots');
    const prevBtn = document.getElementById('testimonial-prev');
    const nextBtn = document.getElementById('testimonial-next');
    if (!track || !window.VELOCITY_DATA) return;

    const items = window.VELOCITY_DATA.testimonials;
    const starsHtml = Array(5).fill(window.VelocityUI.ICONS.star).join('');

    track.innerHTML = items
      .map(
        (t) => `
        <article class="testimonial-card">
          <div>
            <div class="testimonial-top">
              <div class="testimonial-stars" aria-label="${t.rating} out of 5 stars">${starsHtml}</div>
              <span class="sample-pill">Sample Client Review</span>
            </div>
            <p class="testimonial-quote">"${t.quote}"</p>
          </div>
          <div class="testimonial-author">
            <h3 class="testimonial-name">${t.name}</h3>
            <p class="testimonial-vehicle">${t.vehicle}</p>
          </div>
        </article>
      `
      )
      .join('');

    let index = 0;

    function getPerView() {
      if (window.innerWidth <= 767) return 1;
      if (window.innerWidth <= 1023) return 2;
      return 3;
    }

    function maxIndex() {
      return Math.max(0, items.length - getPerView());
    }

    function renderDots() {
      if (!dotsEl) return;
      const total = maxIndex() + 1;
      dotsEl.innerHTML = '';
      for (let i = 0; i < total; i += 1) {
        const dot = document.createElement('button');
        dot.type = 'button';
        dot.className = `slider-dot ${i === index ? 'is-active' : ''}`;
        dot.setAttribute('aria-label', `Show testimonial slide ${i + 1}`);
        dot.addEventListener('click', () => {
          index = i;
          updateSlide();
        });
        dotsEl.appendChild(dot);
      }
    }

    function updateSlide() {
      const m = maxIndex();
      if (index > m) index = m;
      if (index < 0) index = 0;
      const card = track.querySelector('.testimonial-card');
      const stepPx = card ? card.getBoundingClientRect().width + 24 : 0;
      track.style.transform = `translateX(-${index * stepPx}px)`;
      renderDots();
    }

    if (prevBtn) {
      prevBtn.addEventListener('click', () => {
        index = index <= 0 ? maxIndex() : index - 1;
        updateSlide();
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener('click', () => {
        index = index >= maxIndex() ? 0 : index + 1;
        updateSlide();
      });
    }

    window.addEventListener('resize', updateSlide);
    updateSlide();
  }

  function initNewsletter() {
    const form = document.getElementById('newsletter-form');
    const emailInput = document.getElementById('newsletter-email');
    const feedback = document.getElementById('newsletter-feedback');
    if (!form || !emailInput) return;

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const val = emailInput.value.trim();
      const valid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val);

      if (!valid) {
        emailInput.classList.add('is-invalid');
        if (feedback) {
          feedback.textContent = 'Please enter a valid email address.';
          feedback.className = 'newsletter-feedback is-error';
        }
        return;
      }

      emailInput.classList.remove('is-invalid');
      emailInput.value = '';
      if (feedback) {
        feedback.textContent = 'Thank you. You are subscribed to private VELOCITY MOTORS dispatches.';
        feedback.className = 'newsletter-feedback is-success';
      }
      window.VelocityUI.showToast('Subscribed to VELOCITY MOTORS dispatches.');
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    renderFeaturedVehicles();
    renderBrands();
    renderBodyTypes();
    initHomeSearch();
    initTestimonialsSlider();
    initNewsletter();
  });
})();
