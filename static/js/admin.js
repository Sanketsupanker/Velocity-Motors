/* ==========================================================================
   VELOCITY MOTORS — ADMIN DASHBOARD (SELL-CAR APPROVALS & TRANSACTIONS)
   ========================================================================== */

(function () {
  const SELL_KEY = 'vm_sell_requests_v1';

  function getSellRequests() {
    try {
      const raw = localStorage.getItem(SELL_KEY);
      const list = raw ? JSON.parse(raw) : [];
      return Array.isArray(list) ? list : [];
    } catch {
      return [];
    }
  }

  function saveSellRequests(list) {
    try {
      localStorage.setItem(SELL_KEY, JSON.stringify(list));
    } catch {
      // Ignore storage errors
    }
  }

  function renderAdminDashboard() {
    const gateEl = document.getElementById('admin-auth-gate');
    const contentEl = document.getElementById('admin-content');
    if (!gateEl || !contentEl) return;

    if (!window.VelocityAuth?.isAdmin()) {
      gateEl.style.display = 'block';
      contentEl.style.display = 'none';
      const btn = document.getElementById('admin-signin-btn');
      if (btn) btn.href = window.VelocityAuth.getAdminLoginUrl('admin.html');
      return;
    }

    gateEl.style.display = 'none';
    contentEl.style.display = 'block';

    const requests = getSellRequests();
    const pending = requests.filter((r) => r.status === 'pending');
    const processed = requests.filter((r) => r.status !== 'pending');
    const approvedCount = requests.filter((r) => r.status === 'approved').length;
    const allBookings = window.VelocityPayment ? window.VelocityPayment.getBookings() : [];
    const totalLive = window.VelocityAPI ? window.VelocityAPI.getAllVehiclesSync().length : 60;

    document.getElementById('stat-pending').textContent = String(pending.length);
    document.getElementById('stat-approved').textContent = String(approvedCount);
    document.getElementById('stat-transactions').textContent = String(allBookings.length);
    document.getElementById('stat-live-cars').textContent = String(totalLive);

    const pendingEl = document.getElementById('admin-pending-list');
    const pendingEmpty = document.getElementById('admin-pending-empty');
    if (pendingEl) {
      if (!pending.length) {
        pendingEl.innerHTML = '';
        if (pendingEmpty) pendingEmpty.style.display = 'block';
      } else {
        if (pendingEmpty) pendingEmpty.style.display = 'none';
        pendingEl.innerHTML = pending
          .map(
            (r) => `
            <article class="details-panel" style="margin-bottom:0; padding:24px; display:flex; gap:24px; align-items:center; flex-wrap:wrap;">
              <img src="${r.image}" alt="${r.brand} ${r.model}" style="width:180px; height:112px; object-fit:cover; border:1px solid var(--border-medium);">
              <div style="flex:1; min-width:240px;">
                <span class="eyebrow" style="margin-bottom:6px;">Pending Verification &bull; ${r.submittedAt}</span>
                <h3 style="font-family:var(--font-display); font-size:1.15rem;">${r.year} ${r.brand} ${r.model}</h3>
                <p style="font-size:0.88rem; color:var(--text-silver); margin-top:4px;">
                  Asking: <strong style="color:#fff;">${r.priceDisplay}</strong> &bull;
                  ${r.bodyType} &bull; ${r.fuel} &bull; ${r.transmission} &bull; ${r.mileage} km
                </p>
                <p style="font-size:0.82rem; color:var(--text-muted); margin-top:6px;">
                  Seller: ${r.sellerName} (${r.sellerEmail}, ${r.sellerPhone})
                </p>
              </div>
              <div style="display:flex; gap:10px; flex-wrap:wrap;">
                <button type="button" class="btn btn-primary btn-sm" data-admin-action="approve" data-req-id="${r.id}">Approve &amp; Publish</button>
                <button type="button" class="btn btn-outline btn-sm" data-admin-action="reject" data-req-id="${r.id}">Reject</button>
              </div>
            </article>
          `
          )
          .join('');
      }
    }

    const procEl = document.getElementById('admin-processed-list');
    if (procEl) {
      if (!processed.length) {
        procEl.innerHTML = '<p style="color:var(--text-muted);">No processed user listings yet.</p>';
      } else {
        procEl.innerHTML = processed
          .map(
            (r) => `
            <article class="details-panel" style="margin-bottom:0; padding:20px 24px; display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap;">
              <div>
                <strong style="font-family:var(--font-display);">${r.year} ${r.brand} ${r.model}</strong>
                <span style="margin-left:10px; font-size:0.78rem; color:${r.status === 'approved' ? '#4ade80' : '#ff6b70'}; text-transform:uppercase; font-weight:700;">${r.status}</span>
                <p style="font-size:0.84rem; color:var(--text-muted); margin-top:4px;">${r.priceDisplay} &bull; Seller: ${r.sellerName}</p>
              </div>
              <div style="display:flex; gap:10px;">
                ${
                  r.status === 'approved'
                    ? `<a href="car_details.html?id=${encodeURIComponent(r.id)}" class="btn btn-outline btn-sm">View Live</a>
                       <button type="button" class="btn btn-outline btn-sm" data-admin-action="reject" data-req-id="${r.id}">Unpublish</button>`
                    : `<button type="button" class="btn btn-primary btn-sm" data-admin-action="approve" data-req-id="${r.id}">Re-Approve</button>`
                }
              </div>
            </article>
          `
          )
          .join('');
      }
    }

    const txEl = document.getElementById('admin-transactions-list');
    if (txEl) {
      if (!allBookings.length) {
        txEl.innerHTML = '<p style="color:var(--text-muted);">No Razorpay transactions recorded yet.</p>';
      } else {
        txEl.innerHTML = allBookings
          .map(
            (b) => `
            <article class="booking-receipt-card">
              <div style="display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap;">
                <strong>${b.vehicleName} (${b.paymentType})</strong>
                <span style="font-size:0.78rem; color:var(--text-muted);">${b.date}</span>
              </div>
              <p style="font-size:0.86rem; color:var(--text-silver);">
                Client: ${b.buyerName} (${b.buyerEmail}) &bull; Payment ID: <strong>${b.paymentId}</strong>
              </p>
              <p style="font-size:0.86rem; color:var(--text-silver);">
                Committed: <strong style="color:#4ade80;">${b.committedAmount}</strong> &bull;
                Gateway Charge: <strong>${b.paidOnline}</strong> &bull;
                <button type="button" class="btn btn-outline btn-sm" data-download-receipt="${b.paymentId}" style="margin-left:8px;">Download Receipt</button>
              </p>
            </article>
          `
          )
          .join('');
      }
    }
  }

  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-admin-action]');
    if (!btn) return;
    const action = btn.getAttribute('data-admin-action');
    const reqId = btn.getAttribute('data-req-id');
    const list = getSellRequests();
    const target = list.find((r) => r.id === reqId);
    if (!target) return;

    target.status = action === 'approve' ? 'approved' : 'rejected';
    saveSellRequests(list);
    window.VelocityUI?.showToast(
      action === 'approve'
        ? `${target.year} ${target.brand} ${target.model} approved and published to Explore Cars.`
        : `${target.year} ${target.brand} ${target.model} marked as ${target.status}.`
    );
    renderAdminDashboard();
  });

  document.addEventListener('DOMContentLoaded', renderAdminDashboard);
})();
