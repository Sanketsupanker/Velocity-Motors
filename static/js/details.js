/* ==========================================================================
   VELOCITY MOTORS — VEHICLE DETAILS GALLERY, SPECS & CONCIERGE MODALS
   ========================================================================== */

(function () {
  async function initVehicleDetails() {
    const titleEl = document.getElementById('detail-title');
    if (!titleEl || !window.VelocityAPI) return;

    const params = new URLSearchParams(window.location.search);
    const id = params.get('id') || 'porsche-911-carrera';
    const car = await window.VelocityAPI.getVehicleById(id);

    document.title = `${car.brand} ${car.model} — VELOCITY MOTORS`;

    const setText = (elId, val) => {
      const el = document.getElementById(elId);
      if (el) el.textContent = val;
    };

    setText('detail-breadcrumb-name', `${car.brand} ${car.model}`);
    setText('detail-brand', car.brand);
    titleEl.textContent = car.model;
    setText('detail-price', car.priceDisplay);
    setText('detail-location', car.location);
    setText('detail-description', car.description);
    setText('spec-year', String(car.year));
    setText('spec-mileage', car.mileage);
    setText('spec-fuel', car.fuel);
    setText('spec-transmission', car.transmission);

    // Gallery
    const mainImg = document.getElementById('gallery-main-img');
    const thumbsEl = document.getElementById('gallery-thumbs');
    const gallery = car.gallery && car.gallery.length ? car.gallery : [car.image];

    if (mainImg) {
      mainImg.src = gallery[0];
      mainImg.alt = `${car.year} ${car.brand} ${car.model}`;
    }

    if (thumbsEl) {
      thumbsEl.innerHTML = gallery
        .map(
          (src, idx) => `
          <button type="button" class="gallery-thumb ${idx === 0 ? 'is-active' : ''}" data-gallery-src="${src}" aria-label="View photograph ${idx + 1}">
            <img src="${src}" alt="${car.brand} ${car.model} view ${idx + 1}">
          </button>
        `
        )
        .join('');

      thumbsEl.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-gallery-src]');
        if (!btn || !mainImg) return;
        mainImg.src = btn.getAttribute('data-gallery-src');
        thumbsEl.querySelectorAll('.gallery-thumb').forEach((t) => t.classList.remove('is-active'));
        btn.classList.add('is-active');
      });
    }

    // Wishlist button on summary card
    const wishBtn = document.getElementById('detail-wishlist-btn');
    if (wishBtn && window.VelocityWishlist) {
      wishBtn.setAttribute('data-wishlist-id', car.id);
      const saved = window.VelocityWishlist.isSaved(car.id);
      wishBtn.classList.toggle('is-saved', saved);
      wishBtn.innerHTML = saved ? 'Saved in Wishlist' : 'Save to Wishlist';
      wishBtn.addEventListener('click', () => {
        setTimeout(() => {
          const nowSaved = window.VelocityWishlist.isSaved(car.id);
          wishBtn.textContent = nowSaved ? 'Saved in Wishlist' : 'Save to Wishlist';
        }, 10);
      });
    }

    // Full Specs Table
    const specsTable = document.getElementById('detail-specs-table');
    if (specsTable) {
      const specs = [
        ['Marque', car.brand],
        ['Model', car.model],
        ['Model Year', car.year],
        ['Body Style', car.bodyType],
        ['Engine', car.engine],
        ['Power Output', car.power],
        ['0–100 km/h', car.acceleration],
        ['Top Speed', car.topSpeed],
        ['Transmission', car.transmission],
        ['Drivetrain', car.drivetrain],
        ['Exterior Finish', car.exteriorColor],
        ['Interior Trim', car.interiorColor],
        ['Odometer', car.mileage],
        ['Ownership', car.owners]
      ];
      specsTable.innerHTML = specs
        .map(([k, v]) => `<div class="spec-row"><span>${k}</span><span>${v}</span></div>`)
        .join('');
    }

    // Features Checklist
    const featuresEl = document.getElementById('detail-features-list');
    if (featuresEl) {
      featuresEl.innerHTML = car.features
        .map(
          (f) => `
          <div class="feature-check-item">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="20 6 9 17 4 12"/></svg>
            <span>${f}</span>
          </div>
        `
        )
        .join('');
    }

    // Similar Vehicles
    const similarEl = document.getElementById('similar-vehicles-grid');
    if (similarEl) {
      const others = window.VELOCITY_DATA.vehicles
        .filter((v) => v.id !== car.id)
        .sort((a, b) => (a.bodyType === car.bodyType ? -1 : 1))
        .slice(0, 3);
      similarEl.innerHTML = others.map((v) => window.VelocityUI.createVehicleCard(v)).join('');
    }

    if (window.VelocityPayment) {
      window.VelocityPayment.initPaymentPanel(car);
    }

    document.getElementById('btn-book-now')?.addEventListener('click', () => {
      document.getElementById('booking-payment-panel')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });

    // Modal handlers (Test Drive & Contact Seller)
    const modal = document.getElementById('concierge-modal');
    const modalTitle = document.getElementById('concierge-modal-title');
    const modalCarLabel = document.getElementById('concierge-modal-car');
    const modalForm = document.getElementById('concierge-modal-form');
    const modalClose = document.getElementById('concierge-modal-close');
    const dateGroup = document.getElementById('modal-date-group');

    function openModal(mode) {
      if (!modal) return;
      if (modalTitle) {
        modalTitle.textContent = mode === 'test-drive' ? 'Schedule Private Test Drive' : 'Inquire With Private Concierge';
      }
      if (modalCarLabel) modalCarLabel.textContent = `${car.year} ${car.brand} ${car.model} — ${car.priceDisplay}`;
      if (dateGroup) dateGroup.style.display = mode === 'test-drive' ? 'flex' : 'none';
      modal.classList.add('is-open');
      document.body.style.overflow = 'hidden';
    }

    function closeModal() {
      if (!modal) return;
      modal.classList.remove('is-open');
      document.body.style.overflow = '';
    }

    document.getElementById('btn-test-drive')?.addEventListener('click', () => {
      if (window.VelocityAuth && !window.VelocityAuth.isAuthenticated()) {
        window.VelocityUI?.showToast('Please sign in first to schedule a test drive or book this vehicle.');
        setTimeout(() => {
          window.location.href = window.VelocityAuth.getLoginUrl();
        }, 700);
        return;
      }
      const user = window.VelocityAuth?.getUser();
      if (user) {
        const mName = document.getElementById('modal-name');
        const mEmail = document.getElementById('modal-email');
        const mPhone = document.getElementById('modal-phone');
        if (mName && !mName.value) mName.value = user.name;
        if (mEmail && !mEmail.value) mEmail.value = user.email;
        if (mPhone && !mPhone.value && user.phone) mPhone.value = user.phone;
      }
      openModal('test-drive');
    });
    document.getElementById('btn-contact-seller')?.addEventListener('click', () => openModal('inquiry'));
    modalClose?.addEventListener('click', closeModal);
    modal?.addEventListener('click', (e) => {
      if (e.target === modal) closeModal();
    });

    modalForm?.addEventListener('submit', (e) => {
      e.preventDefault();
      const name = document.getElementById('modal-name').value.trim();
      const email = document.getElementById('modal-email').value.trim();
      if (!name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        window.VelocityUI.showToast('Please enter your full name and a valid email.');
        return;
      }
      modalForm.reset();
      closeModal();
      window.VelocityUI.showToast(`Concierge request confirmed for ${car.brand} ${car.model}.`);
    });
  }

  document.addEventListener('DOMContentLoaded', initVehicleDetails);
})();
