/* ==========================================================================
   VELOCITY MOTORS — USER PROFILE, TRANSACTIONS & SELL-CAR STATUS TRACKER
   ========================================================================== */

(function () {
  function getStatusBadge(status) {
    if (status === 'approved') {
      return '<span style="padding:4px 10px; background:rgba(74,222,128,0.14); border:1px solid rgba(74,222,128,0.4); color:#4ade80; font-family:var(--font-display); font-size:0.68rem; font-weight:700; letter-spacing:0.1em; text-transform:uppercase;">Approved &amp; Live</span>';
    }
    if (status === 'rejected') {
      return '<span style="padding:4px 10px; background:rgba(215,25,32,0.14); border:1px solid rgba(215,25,32,0.45); color:#ff6b70; font-family:var(--font-display); font-size:0.68rem; font-weight:700; letter-spacing:0.1em; text-transform:uppercase;">Rejected</span>';
    }
    return '<span style="padding:4px 10px; background:rgba(250,204,21,0.12); border:1px solid rgba(250,204,21,0.38); color:#facc15; font-family:var(--font-display); font-size:0.68rem; font-weight:700; letter-spacing:0.1em; text-transform:uppercase;">Pending Admin Review</span>';
  }

  function initProfilePage() {
    const gateEl = document.getElementById('profile-auth-gate');
    const contentEl = document.getElementById('profile-content');
    if (!gateEl || !contentEl) return;

    const user = window.VelocityAuth?.getUser();
    if (!user) {
      gateEl.style.display = 'block';
      contentEl.style.display = 'none';
      const signInBtn = document.getElementById('profile-signin-btn');
      const regBtn = document.getElementById('profile-register-btn');
      if (signInBtn) signInBtn.href = window.VelocityAuth.getLoginUrl('profile.html');
      if (regBtn) regBtn.href = window.VelocityAuth.getRegisterUrl('profile.html');
      return;
    }

    gateEl.style.display = 'none';
    contentEl.style.display = 'block';

    document.getElementById('prof-name').textContent = user.name;
    document.getElementById('prof-email').textContent = user.email;
    document.getElementById('prof-phone').textContent = user.phone || 'Not provided';
    document.getElementById('prof-role').textContent = user.role === 'admin' ? 'Showroom Administrator' : 'Private Client';

    const adminShortcut = document.getElementById('prof-admin-link');
    if (adminShortcut) adminShortcut.style.display = user.role === 'admin' ? 'inline-flex' : 'none';

    document.getElementById('prof-logout-btn')?.addEventListener('click', () => {
      window.VelocityAuth.logout('home.html');
    });

    // Render Customer Payment History (Cashfree + preserved Razorpay archive)
    const txListEl = document.getElementById('profile-transactions-list');
    const txEmptyEl = document.getElementById('profile-transactions-empty');
    if (txListEl) {
      fetch('/api/payments/my-bookings/', { credentials: 'same-origin' })
        .then((r) => (r.ok ? r.json() : { bookings: [] }))
        .then((data) => {
          const items = Array.isArray(data.bookings) ? data.bookings : [];
          if (!items.length) {
            txListEl.innerHTML = '';
            if (txEmptyEl) txEmptyEl.style.display = 'block';
            return;
          }
          if (txEmptyEl) txEmptyEl.style.display = 'none';
          txListEl.innerHTML = items
            .map((b) => {
              const ok = b.payment_status === 'Successful';
              const badgeColor = ok ? '#4ade80' : (b.payment_status === 'Failed' || b.payment_status === 'Cancelled') ? '#f87171' : '#facc15';
              const orderId = b.cashfree_order_id || b.razorpay_order_id || '—';
              const payId = b.cashfree_payment_id || b.razorpay_payment_id || 'Pending';
              const orderLabel = b.cashfree_order_id ? 'Cashfree Order ID' : b.razorpay_order_id ? 'Razorpay Order ID' : 'Order ID';
              const payLabel = b.cashfree_payment_id ? 'Cashfree Payment ID' : b.razorpay_payment_id ? 'Razorpay Payment ID' : 'Payment ID';
              const receiptBtn = b.cashfree_order_id
                ? `<a href="/payments/return/?order_id=${encodeURIComponent(b.cashfree_order_id)}" class="btn btn-primary btn-sm">Receipt / Status</a>`
                : '';
              return `
                <article class="booking-receipt-card">
                  <div style="display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap; align-items:center;">
                    <span class="eyebrow" style="margin-bottom:0;">${b.booking_code} &bull; ${b.booking_type}</span>
                    <span style="font-size:0.78rem; color:var(--text-muted);">${b.booking_date}</span>
                  </div>
                  <h3 style="font-family:var(--font-display); font-size:1.12rem; text-transform:uppercase;">${b.vehicle_name}</h3>
                  <p style="font-size:0.88rem; color:var(--text-silver);">
                    Amount: <strong style="color:var(--text-white);">₹${Math.round(b.booking_amount).toLocaleString('en-IN')}</strong> &bull;
                    Method: <strong style="color:var(--text-white);">${b.payment_method || 'Cashfree'}</strong> &bull;
                    Status: <strong style="color:${badgeColor};">${b.payment_status}</strong>
                  </p>
                  <p style="font-size:0.84rem; color:var(--text-silver);">
                    ${orderLabel}: <strong style="color:var(--text-white);">${orderId}</strong> &bull;
                    ${payLabel}: <strong style="color:var(--text-white);">${payId}</strong>
                  </p>
                  <div style="margin-top:8px; display:flex; gap:10px; flex-wrap:wrap;">
                    ${receiptBtn}
                    <a href="car_details.html?id=${encodeURIComponent(b.vehicle_id)}" class="btn btn-outline btn-sm">View Vehicle</a>
                  </div>
                </article>
              `;
            })
            .join('');
        })
        .catch(() => {
          if (txEmptyEl) txEmptyEl.style.display = 'block';
        });
    }

    // Render User Sell-Car Requests
    const sellListEl = document.getElementById('profile-sell-list');
    const sellEmptyEl = document.getElementById('profile-sell-empty');
    if (sellListEl) {
      let requests = [];
      try {
        requests = JSON.parse(localStorage.getItem('vm_sell_requests_v1') || '[]');
      } catch {
        requests = [];
      }
      const mine = requests.filter((r) => r.sellerEmail?.toLowerCase() === user.email.toLowerCase());
      if (!mine.length) {
        sellListEl.innerHTML = '';
        if (sellEmptyEl) sellEmptyEl.style.display = 'block';
      } else {
        if (sellEmptyEl) sellEmptyEl.style.display = 'none';
        sellListEl.innerHTML = mine
          .map(
            (r) => `
            <article class="details-panel" style="margin-bottom:0; padding:24px; display:flex; gap:20px; align-items:center; flex-wrap:wrap;">
              <img src="${r.image}" alt="${r.brand} ${r.model}" style="width:140px; height:90px; object-fit:cover; border:1px solid var(--border-subtle);">
              <div style="flex:1; min-width:220px;">
                <div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap; margin-bottom:8px;">
                  ${getStatusBadge(r.status)}
                  <span style="font-size:0.78rem; color:var(--text-muted);">${r.submittedAt}</span>
                </div>
                <h3 style="font-family:var(--font-display); font-size:1.05rem;">${r.year} ${r.brand} ${r.model}</h3>
                <p style="font-size:0.86rem; color:var(--text-silver); margin-top:4px;">
                  ${r.priceDisplay} &bull; ${r.bodyType} &bull; ${r.fuel} &bull; ${r.transmission}
                </p>
              </div>
              ${
                r.status === 'approved'
                  ? `<a href="car_details.html?id=${encodeURIComponent(r.id)}" class="btn btn-primary btn-sm">View Live Listing</a>`
                  : ''
              }
            </article>
          `
          )
          .join('');
      }
    }
  }

  document.addEventListener('DOMContentLoaded', initProfilePage);
})();
