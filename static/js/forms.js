/* ==========================================================================
   VELOCITY MOTORS — SELL YOUR CAR WIZARD, CONTACT & AUTH FORMS
   ========================================================================== */

(function () {
  function initSellWizard() {
    const form = document.getElementById('sell-car-wizard');
    if (!form) return;

    let currentStep = 1;
    const totalSteps = 4;
    const uploadedFiles = [];

    const panes = form.querySelectorAll('.wizard-pane');
    const tabs = document.querySelectorAll('.wizard-step-tab');
    const prevBtn = document.getElementById('wizard-prev-btn');
    const nextBtn = document.getElementById('wizard-next-btn');
    const submitBtn = document.getElementById('wizard-submit-btn');
    const successBox = document.getElementById('sell-success-state');

    function updateStepUI() {
      panes.forEach((p) => p.classList.toggle('is-active', Number(p.dataset.step) === currentStep));
      tabs.forEach((t) => {
        const stepNum = Number(t.dataset.stepTab);
        t.classList.toggle('is-active', stepNum === currentStep);
        t.classList.toggle('is-done', stepNum < currentStep);
      });

      if (prevBtn) prevBtn.style.visibility = currentStep === 1 ? 'hidden' : 'visible';
      if (nextBtn) nextBtn.style.display = currentStep === totalSteps ? 'none' : 'inline-flex';
      if (submitBtn) submitBtn.style.display = currentStep === totalSteps ? 'inline-flex' : 'none';

      if (currentStep === 4) {
        updateReviewSummary();
      }
    }

    function validateStep(step) {
      const pane = form.querySelector(`.wizard-pane[data-step="${step}"]`);
      if (!pane) return true;
      let valid = true;

      pane.querySelectorAll('[required]').forEach((input) => {
        const errorEl = pane.querySelector(`[data-error-for="${input.id}"]`);
        const val = input.value.trim();
        let ok = Boolean(val);
        if (ok && input.type === 'email') {
          ok = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val);
        }
        input.classList.toggle('is-invalid', !ok);
        if (errorEl) errorEl.textContent = ok ? '' : 'This field is required.';
        if (!ok) valid = false;
      });

      if (!valid && window.VelocityUI) {
        window.VelocityUI.showToast('Please complete all required fields before proceeding.');
      }
      return valid;
    }

    function updateReviewSummary() {
      const summary = document.getElementById('wizard-review-summary');
      if (!summary) return;
      const getVal = (id) => document.getElementById(id)?.value.trim() || '—';
      summary.innerHTML = `
        <div class="spec-row"><span>Vehicle</span><span>${getVal('sell-year')} ${getVal('sell-brand')} ${getVal('sell-model')}</span></div>
        <div class="spec-row"><span>Body Style</span><span>${getVal('sell-body')}</span></div>
        <div class="spec-row"><span>Powertrain</span><span>${getVal('sell-fuel')} • ${getVal('sell-transmission')}</span></div>
        <div class="spec-row"><span>Odometer</span><span>${getVal('sell-mileage')} km</span></div>
        <div class="spec-row"><span>Photos Attached</span><span>${uploadedFiles.length} image(s)</span></div>
      `;
    }

    // Image Upload & Preview
    const dropzone = document.getElementById('sell-dropzone');
    const fileInput = document.getElementById('sell-photos');
    const previewGrid = document.getElementById('sell-preview-grid');

    function renderPreviews() {
      if (!previewGrid) return;
      previewGrid.innerHTML = uploadedFiles
        .map(
          (item, idx) => `
          <div class="upload-preview-item">
            <img src="${item.url}" alt="Uploaded vehicle photograph ${idx + 1}">
            <button type="button" class="upload-remove-btn" data-remove-photo="${idx}" aria-label="Remove photo">&times;</button>
          </div>
        `
        )
        .join('');
    }

    function handleFiles(files) {
      Array.from(files)
        .filter((f) => f.type.startsWith('image/'))
        .slice(0, 8 - uploadedFiles.length)
        .forEach((file) => {
          const reader = new FileReader();
          reader.onload = (ev) => {
            uploadedFiles.push({ name: file.name, url: ev.target.result });
            renderPreviews();
          };
          reader.readAsDataURL(file);
        });
    }

    if (dropzone && fileInput) {
      dropzone.addEventListener('click', () => fileInput.click());
      dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.classList.add('is-dragover');
      });
      dropzone.addEventListener('dragleave', () => dropzone.classList.remove('is-dragover'));
      dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('is-dragover');
        handleFiles(e.dataTransfer.files);
      });
      fileInput.addEventListener('change', () => handleFiles(fileInput.files));
    }

    if (previewGrid) {
      previewGrid.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-remove-photo]');
        if (!btn) return;
        uploadedFiles.splice(Number(btn.getAttribute('data-remove-photo')), 1);
        renderPreviews();
      });
    }

    prevBtn?.addEventListener('click', () => {
      if (currentStep > 1) {
        currentStep -= 1;
        updateStepUI();
      }
    });

    nextBtn?.addEventListener('click', () => {
      if (validateStep(currentStep) && currentStep < totalSteps) {
        currentStep += 1;
        updateStepUI();
      }
    });

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      if (!validateStep(4)) return;

      const brand = document.getElementById('sell-brand').value.trim();
      const model = document.getElementById('sell-model').value.trim();
      const year = document.getElementById('sell-year').value.trim();
      const bodyType = document.getElementById('sell-body').value.trim();
      const fuel = document.getElementById('sell-fuel').value.trim();
      const transmission = document.getElementById('sell-transmission').value.trim();
      const mileage = document.getElementById('sell-mileage').value.trim();
      const exteriorColor = document.getElementById('sell-color').value.trim() || 'Obsidian Black';
      const notes = document.getElementById('sell-notes').value.trim();
      const sellerName = document.getElementById('sell-seller-name').value.trim();
      const sellerEmail = document.getElementById('sell-seller-email').value.trim().toLowerCase();
      const sellerPhone = document.getElementById('sell-seller-phone').value.trim();
      const rawPrice = document.getElementById('sell-price').value.trim();

      // Parse expected price into Crores for filtering/sorting
      const numMatch = rawPrice.replace(/,/g, '').match(/[\d.]+/);
      let priceValue = numMatch ? parseFloat(numMatch[0]) : 1.0;
      if (/lakh|\bl\b/i.test(rawPrice) && priceValue >= 1) {
        priceValue = priceValue / 100;
      } else if (priceValue > 1000) {
        priceValue = priceValue / 10000000;
      }
      priceValue = Math.max(0.05, Number(priceValue.toFixed(2)));
      const priceDisplay = priceValue < 1 ? `₹${(priceValue * 100).toFixed(1)} L` : `₹${priceValue.toFixed(2)} Cr`;

      const fallbackImg = '../static/images/cars/porsche-911-carrera.jpg';
      const photos = uploadedFiles.length ? uploadedFiles.map((f) => f.url) : [fallbackImg];

      const requestItem = {
        id: `user-car-${Date.now()}`,
        status: 'pending',
        brand,
        model,
        year: Number(year),
        bodyType,
        fuel,
        transmission,
        mileage: Number(mileage) || 0,
        exteriorColor,
        notes,
        expectedPriceRaw: rawPrice,
        priceValue,
        priceDisplay,
        image: photos[0],
        gallery: photos,
        sellerName,
        sellerEmail,
        sellerPhone,
        submittedAt: new Date().toLocaleString('en-IN')
      };

      try {
        const existing = JSON.parse(localStorage.getItem('vm_sell_requests_v1') || '[]');
        existing.unshift(requestItem);
        localStorage.setItem('vm_sell_requests_v1', JSON.stringify(existing));
      } catch {
        // Ignore storage quota errors
      }

      form.style.display = 'none';
      if (successBox) successBox.style.display = 'block';
      window.VelocityUI.showToast('Listing submitted for Admin approval.');
    });

    updateStepUI();
  }

  function initContactForm() {
    const form = document.getElementById('contact-form');
    if (!form) return;

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const name = document.getElementById('contact-name');
      const email = document.getElementById('contact-email');
      const message = document.getElementById('contact-message');
      const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim());

      name.classList.toggle('is-invalid', !name.value.trim());
      email.classList.toggle('is-invalid', !emailOk);
      message.classList.toggle('is-invalid', !message.value.trim());

      if (!name.value.trim() || !emailOk || !message.value.trim()) {
        window.VelocityUI.showToast('Please complete all required inquiry fields.');
        return;
      }

      form.reset();
      document.getElementById('contact-success')?.style.setProperty('display', 'block');
      window.VelocityUI.showToast('Concierge inquiry received. We will respond shortly.');
    });
  }

  function initAuthForms() {
    const params = new URLSearchParams(window.location.search);
    const nextRaw = params.get('next');
    const safeNext =
      nextRaw && !nextRaw.startsWith('http') && !nextRaw.startsWith('//') ? nextRaw : 'home.html';

    // Preserve ?next= on cross-links between login & register (skip admin_login)
    document.querySelectorAll('.auth-switch a').forEach((a) => {
      const href = a.getAttribute('href') || '';
      if (nextRaw && !href.includes('admin_login') && !href.includes('admin-panel')) {
        const base = href.split('?')[0];
        a.setAttribute('href', `${base}?next=${encodeURIComponent(safeNext)}`);
      }
    });

    const demoFillBtn = document.getElementById('fill-demo-login');
    if (demoFillBtn) {
      demoFillBtn.addEventListener('click', () => {
        const email = document.getElementById('login-email');
        const password = document.getElementById('login-password');
        if (email) email.value = 'client@velocitymotors.in';
        if (password) password.value = 'Velocity@2026';
      });
    }

    const adminFillBtn = document.getElementById('fill-admin-login');
    if (adminFillBtn) {
      adminFillBtn.addEventListener('click', () => {
        const email = document.getElementById('admin-login-email');
        const password = document.getElementById('admin-login-password');
        if (email) email.value = 'admin@velocitymotors.in';
        if (password) password.value = 'Admin@2026';
      });
    }

    const loginForm = document.getElementById('login-form');
    if (loginForm) {
      const errorBox = document.getElementById('login-error');
      loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = document.getElementById('login-email');
        const password = document.getElementById('login-password');
        const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim());
        const passOk = password.value.length >= 6;

        email.classList.toggle('is-invalid', !emailOk);
        password.classList.toggle('is-invalid', !passOk);

        if (!emailOk || !passOk) {
          if (errorBox) errorBox.textContent = 'Enter a valid email and a password of at least 6 characters.';
          window.VelocityUI.showToast('Enter a valid email and password.');
          return;
        }

        let res;
        try {
          const apiRes = await fetch('/api/auth/login/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({ email: email.value.trim(), password: password.value })
          });
          const data = await apiRes.json();
          if (!apiRes.ok) {
            res = { ok: false, error: data.error || 'Invalid email or password.' };
          } else {
            if (data.user?.role === 'admin') {
              const msg = 'Administrator accounts must sign in at the Admin Login portal.';
              if (errorBox) errorBox.textContent = msg;
              window.VelocityUI.showToast(msg);
              return;
            }
            const user = window.VelocityAuth?.setSession ? window.VelocityAuth.setSession(data.user) : data.user;
            res = { ok: true, user };
          }
        } catch {
          res = window.VelocityAuth
            ? window.VelocityAuth.login({ email: email.value, password: password.value })
            : { ok: true, user: { name: 'Client', role: 'user' } };
        }

        if (!res.ok) {
          if (errorBox) errorBox.textContent = res.error;
          window.VelocityUI.showToast(res.error);
          return;
        }

        if (res.user.role === 'admin') {
          try { localStorage.removeItem('vm_admin_session_v1'); } catch {}
          const msg = 'Administrator accounts must sign in at the Admin Login portal.';
          if (errorBox) errorBox.textContent = msg;
          window.VelocityUI.showToast(msg);
          return;
        }

        if (errorBox) errorBox.textContent = '';
        window.VelocityUI.showToast(`Welcome back, ${res.user.name}.`);
        const target = nextRaw ? safeNext : 'profile.html';
        setTimeout(() => {
          window.location.href = target;
        }, 650);
      });
    }

    const adminLoginForm = document.getElementById('admin-login-form');
    if (adminLoginForm) {
      const errorBox = document.getElementById('admin-login-error');
      adminLoginForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const email = document.getElementById('admin-login-email');
        const password = document.getElementById('admin-login-password');
        const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim());
        const passOk = password.value.length >= 6;

        email.classList.toggle('is-invalid', !emailOk);
        password.classList.toggle('is-invalid', !passOk);

        if (!emailOk || !passOk) {
          if (errorBox) errorBox.textContent = 'Enter valid admin email and password.';
          window.VelocityUI.showToast('Enter valid admin credentials.');
          return;
        }

        const res = window.VelocityAuth
          ? window.VelocityAuth.login({ email: email.value, password: password.value })
          : { ok: false, error: 'Auth unavailable' };

        if (!res.ok) {
          if (errorBox) errorBox.textContent = res.error;
          window.VelocityUI.showToast(res.error);
          return;
        }

        if (res.user.role !== 'admin') {
          try { localStorage.removeItem('vm_user_session_v1'); } catch {}
          window.VelocityAuth?.syncHeaderAuthUI();
          const msg = 'Restricted to Showroom Administrators. Please use Client Sign In.';
          if (errorBox) errorBox.textContent = msg;
          window.VelocityUI.showToast(msg);
          return;
        }

        if (errorBox) errorBox.textContent = '';
        window.VelocityUI.showToast(`Signed in as ${res.user.name}.`);
        const target = nextRaw ? safeNext : 'admin.html';
        setTimeout(() => {
          window.location.href = target;
        }, 650);
      });
    }

    const regForm = document.getElementById('register-form');
    if (regForm) {
      const errorBox = document.getElementById('register-error');
      regForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const name = document.getElementById('reg-name');
        const email = document.getElementById('reg-email');
        const phone = document.getElementById('reg-phone');
        const pass = document.getElementById('reg-password');
        const confirm = document.getElementById('reg-confirm');

        const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim());
        const passOk = pass.value.length >= 8;
        const matchOk = pass.value === confirm.value && passOk;

        name.classList.toggle('is-invalid', !name.value.trim());
        email.classList.toggle('is-invalid', !emailOk);
        pass.classList.toggle('is-invalid', !passOk);
        confirm.classList.toggle('is-invalid', !matchOk);

        if (!name.value.trim() || !emailOk || !passOk || !matchOk) {
          if (errorBox) errorBox.textContent = 'Please verify your details and ensure passwords match (8+ chars).';
          window.VelocityUI.showToast('Please verify your details and ensure passwords match (8+ chars).');
          return;
        }

        let res;
        try {
          const apiRes = await fetch('/api/auth/register/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({
              name: name.value.trim(),
              email: email.value.trim(),
              phone: phone ? phone.value.trim() : '',
              password: pass.value
            })
          });
          const data = await apiRes.json();
          if (!apiRes.ok) {
            res = { ok: false, error: data.error || 'Registration failed.' };
          } else {
            if (window.VelocityAuth?.setSession) window.VelocityAuth.setSession(data.user);
            res = { ok: true, user: data.user };
          }
        } catch {
          res = window.VelocityAuth
            ? window.VelocityAuth.register({
                name: name.value,
                email: email.value,
                phone: phone ? phone.value : '',
                password: pass.value
              })
            : { ok: true };
        }

        if (!res.ok) {
          if (errorBox) errorBox.textContent = res.error;
          window.VelocityUI.showToast(res.error);
          return;
        }

        if (errorBox) errorBox.textContent = '';
        window.VelocityUI.showToast('Account created and signed in. Redirecting...');
        setTimeout(() => {
          window.location.href = safeNext;
        }, 700);
      });
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    initSellWizard();
    initContactForm();
    initAuthForms();
  });
})();
