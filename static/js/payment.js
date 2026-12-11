/* ==========================================================================
   VELOCITY MOTORS — CASHFREE HOSTED CHECKOUT (SANDBOX MODE)
   - Uses official Cashfree JS SDK v3 (https://sdk.cashfree.com/js/v3/cashfree.js)
   - Never trusts frontend callbacks or client-side amounts.
   - Always verifies payment status on the Django backend before confirming.
   ========================================================================== */

(function () {
  function formatINR(rupees) {
    return '₹' + Math.round(Number(rupees) || 0).toLocaleString('en-IN');
  }

  async function checkServerAuth() {
    try {
      const res = await fetch('/api/auth/me/', { credentials: 'same-origin' });
      if (res.status === 401) {
        try { localStorage.removeItem('vm_user_session_v1'); } catch {}
        if (window.VelocityAuth?.syncHeaderAuthUI) {
          window.VelocityAuth.syncHeaderAuthUI();
        }
        return null;
      }
      if (!res.ok) return null;
      const data = await res.json();
      if (data.authenticated && data.user) {
        if (window.VelocityAuth?.setSession) {
          window.VelocityAuth.setSession(data.user);
        }
        return data.user;
      }
    } catch {
      // Ignore network errors
    }
    return null;
  }

  async function initPaymentPanel(car) {
    const panel = document.getElementById('booking-payment-panel');
    if (!panel || !car) return;

    const totalPriceRupees = Math.round((car.priceValue || 1) * 10000000);
    const state = {
      planType: 'token',
      planValue: 100000,
      payableRupees: 100000
    };

    const thumbEl = document.getElementById('book-car-thumb');
    const nameEl = document.getElementById('book-car-name');
    const priceEl = document.getElementById('book-car-price');
    const totalEl = document.getElementById('calc-total-price');
    const custEl = document.getElementById('calc-customer-info');
    const refEl = document.getElementById('calc-booking-ref');
    const payNowEl = document.getElementById('calc-payable-now');
    const balanceEl = document.getElementById('calc-balance');
    const statusEl = document.getElementById('calc-pay-status');
    const tokenPresetsEl = document.getElementById('token-presets');
    const downPresetsEl = document.getElementById('down-presets');
    const modeTabs = panel.querySelectorAll('.payment-mode-tab');
    const payBtn = document.getElementById('btn-pay-cashfree');
    const authNotice = document.getElementById('booking-auth-notice');
    const signinLink = document.getElementById('booking-signin-link');
    const receiptBox = document.getElementById('payment-receipt-box');

    if (thumbEl) {
      thumbEl.src = car.image;
      thumbEl.alt = `${car.year} ${car.brand} ${car.model}`;
    }
    if (nameEl) nameEl.textContent = `${car.year} ${car.brand} ${car.model}`;
    if (priceEl) priceEl.textContent = car.priceDisplay;
    if (totalEl) totalEl.textContent = `${car.priceDisplay} (${formatINR(totalPriceRupees)})`;

    tokenPresetsEl?.querySelectorAll('[data-token-amount]').forEach((btn) => {
      const amt = Number(btn.dataset.tokenAmount);
      btn.textContent = `${formatINR(amt)} Hold`;
    });

    function updateSummary() {
      const balance = Math.max(0, totalPriceRupees - state.payableRupees);
      if (payNowEl) payNowEl.textContent = formatINR(state.payableRupees);
      if (balanceEl) balanceEl.textContent = formatINR(balance);
    }

    function setPlanMode(mode) {
      state.planType = mode;
      modeTabs.forEach((t) => t.classList.toggle('is-active', t.dataset.payMode === mode));
      if (tokenPresetsEl) tokenPresetsEl.style.display = mode === 'token' ? 'flex' : 'none';
      if (downPresetsEl) downPresetsEl.style.display = mode === 'downpayment' ? 'flex' : 'none';

      if (mode === 'token') {
        state.planValue = 100000;
        state.payableRupees = 100000;
        tokenPresetsEl?.querySelectorAll('.preset-pill').forEach((b) => {
          b.classList.toggle('is-active', Number(b.dataset.tokenAmount) === 100000);
        });
      } else if (mode === 'downpayment') {
        state.planValue = 20;
        state.payableRupees = Math.round((totalPriceRupees * 20) / 100);
        downPresetsEl?.querySelectorAll('.preset-pill').forEach((b) => {
          b.classList.toggle('is-active', Number(b.dataset.downPct) === 20);
        });
      } else {
        state.planValue = 100;
        state.payableRupees = totalPriceRupees;
      }
      updateSummary();
    }

    modeTabs.forEach((tab) => {
      tab.addEventListener('click', () => setPlanMode(tab.dataset.payMode));
    });

    tokenPresetsEl?.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-token-amount]');
      if (!btn) return;
      tokenPresetsEl.querySelectorAll('.preset-pill').forEach((b) => b.classList.remove('is-active'));
      btn.classList.add('is-active');
      state.planValue = Number(btn.dataset.tokenAmount);
      state.payableRupees = state.planValue;
      updateSummary();
    });

    downPresetsEl?.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-down-pct]');
      if (!btn) return;
      downPresetsEl.querySelectorAll('.preset-pill').forEach((b) => b.classList.remove('is-active'));
      btn.classList.add('is-active');
      state.planValue = Number(btn.dataset.downPct);
      state.payableRupees = Math.round((totalPriceRupees * state.planValue) / 100);
      updateSummary();
    });

    const serverUser = await checkServerAuth();
    if (serverUser) {
      if (custEl) custEl.textContent = `${serverUser.name} (${serverUser.phone || serverUser.email})`;
      if (authNotice) authNotice.style.display = 'none';
    } else {
      if (custEl) custEl.textContent = 'Sign in required';
      if (authNotice) authNotice.style.display = 'block';
      if (signinLink) {
        const nextUrl = `${window.location.pathname}${window.location.search}`;
        signinLink.href = `/login.html?next=${encodeURIComponent(nextUrl)}`;
      }
    }

    updateSummary();

    function renderOutcome(result) {
      if (!receiptBox) return;
      receiptBox.style.display = 'block';
      const st = result.state || (result.verified ? 'SUCCESS' : 'PENDING');

      if (statusEl) statusEl.textContent = result.payment_status || st;

      if (st === 'SUCCESS' && result.verified) {
        receiptBox.innerHTML = `
          <div class="booking-receipt-card">
            <span class="eyebrow" style="margin-bottom: 4px; color: #4ade80;">Payment Successful &amp; Verified</span>
            <h3 style="font-family: var(--font-display); font-size: 1.15rem; text-transform: uppercase;">
              ${result.vehicle_name || car.model} — ${result.booking_code}
            </h3>
            <p style="font-size: 0.88rem; color: var(--text-silver); margin-top: 6px;">
              Type: <strong style="color: var(--text-white);">${result.booking_type}</strong> &bull;
              Amount Paid: <strong style="color: #4ade80;">${formatINR(result.booking_amount)}</strong>
            </p>
            <p style="font-size: 0.86rem; color: var(--text-silver); margin-top: 4px;">
              Cashfree Order ID: <strong style="color: var(--text-white);">${result.order_id}</strong> &bull;
              Cashfree Payment ID: <strong style="color: var(--text-white);">${result.payment_id || '—'}</strong>
            </p>
            <p style="font-size: 0.86rem; color: var(--text-silver); margin-top: 4px;">
              Method: <strong style="color: var(--text-white);">${result.payment_method || 'Cashfree'}</strong> &bull;
              Date: <strong style="color: var(--text-white);">${result.payment_date || ''}</strong>
            </p>
            <div style="margin-top: 12px; display: flex; gap: 12px; flex-wrap: wrap;">
              <a href="/payments/return/?order_id=${encodeURIComponent(result.order_id)}" class="btn btn-primary btn-sm">View Receipt</a>
              <a href="profile.html" class="btn btn-outline btn-sm">Client Portal</a>
            </div>
          </div>
        `;
        window.VelocityUI?.showToast(`Booking ${result.booking_code} confirmed!`);
        return;
      }

      const color = st === 'FAILED' ? '#f87171' : '#facc15';
      const title = st === 'CANCELLED' ? 'Payment Cancelled — Booking Unpaid' : st === 'FAILED' ? 'Payment Failed — Booking Unpaid' : 'Payment Verification Pending';
      receiptBox.innerHTML = `
        <div class="booking-receipt-card">
          <span class="eyebrow" style="margin-bottom: 4px; color: ${color};">${title}</span>
          <p style="font-size: 0.88rem; color: var(--text-silver); margin-top: 6px;">${result.message || 'Booking remains unpaid.'}</p>
          <div style="margin-top: 12px; display: flex; gap: 10px; flex-wrap: wrap;">
            ${st === 'PENDING' ? `<button type="button" class="btn btn-primary btn-sm" id="cf-recheck-btn">Recheck Status</button>` : ''}
            <a href="profile.html" class="btn btn-outline btn-sm">Client Portal</a>
          </div>
        </div>
      `;
      document.getElementById('cf-recheck-btn')?.addEventListener('click', async () => {
        const verifyRes = await fetch('/api/payments/verify/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'same-origin',
          body: JSON.stringify({ booking_id: result.booking_id, order_id: result.order_id })
        });
        const nextData = await verifyRes.json();
        renderOutcome(nextData);
      });
    }

    payBtn?.addEventListener('click', async () => {
      const activeUser = await checkServerAuth();
      if (!activeUser) {
        window.VelocityUI?.showToast('Please sign in to proceed to payment.');
        const nextUrl = `${window.location.pathname}${window.location.search}`;
        setTimeout(() => {
          window.location.href = `/login.html?next=${encodeURIComponent(nextUrl)}`;
        }, 700);
        return;
      }

      if (typeof window.Cashfree !== 'function') {
        window.VelocityUI?.showToast('Cashfree Checkout SDK failed to load. Please check your internet connection.');
        return;
      }

      payBtn.disabled = true;
      const originalText = payBtn.textContent;
      payBtn.textContent = 'Creating Cashfree Order...';

      let orderData;
      try {
        const res = await fetch('/api/payments/create-order/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'same-origin',
          body: JSON.stringify({
            vehicle_id: car.id,
            plan_type: state.planType,
            plan_value: state.planValue
          })
        });
        orderData = await res.json();
        if (!res.ok || !orderData.payment_session_id) {
          throw new Error(orderData.error || 'Unable to create Cashfree order.');
        }
      } catch (err) {
        payBtn.disabled = false;
        payBtn.textContent = originalText;
        window.VelocityUI?.showToast(err.message || 'Failed to initiate Cashfree order.');
        return;
      }

      if (refEl) refEl.textContent = orderData.booking_code;
      if (statusEl) statusEl.textContent = 'Pending';

      payBtn.textContent = 'Opening Cashfree Checkout...';

      try {
        const cashfree = window.Cashfree({ mode: orderData.cashfree_env || 'sandbox' });
        const result = await cashfree.checkout({
          paymentSessionId: orderData.payment_session_id,
          redirectTarget: '_self'
        });

        // If Cashfree returns without redirecting (e.g. closed or error), verify on backend
        if (result?.error) {
          const verifyRes = await fetch('/api/payments/verify/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({
              booking_id: orderData.booking_id,
              order_id: orderData.order_id
            })
          });
          const verifyData = await verifyRes.json();
          if (!verifyData.verified) {
            verifyData.message = result.error.message || verifyData.message;
          }
          renderOutcome(verifyData);
          payBtn.disabled = false;
          payBtn.textContent = originalText;
        }
      } catch (err) {
        window.VelocityUI?.showToast('Cashfree checkout could not be opened.');
        payBtn.disabled = false;
        payBtn.textContent = originalText;
      }
    });
  }

  window.VelocityPayment = { initPaymentPanel };
})();
