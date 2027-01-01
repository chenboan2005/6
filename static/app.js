(() => {
  const $ = (id) => document.getElementById(id);
  const q = (sel, el = document) => el.querySelector(sel);
  const qa = (sel, el = document) => Array.from(el.querySelectorAll(sel));

  const state = {
    vendors: [],
    materials: [],
    petty: [],
    rentals: [],
    selectedMaterialId: null,
  };

  // ---------- Utilities ----------
  function toast(msg, isError = false) {
    const el = $("toast");
    el.textContent = msg;
    el.className = "toast show" + (isError ? " error" : "");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("show"), 2600);
  }

  function fmtMoney(n) {
    const num = Number(n || 0);
    return num.toLocaleString("zh-TW", { minimumFractionDigits: 0, maximumFractionDigits: 2 });
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  async function api(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "操作失敗");
    return data;
  }

  function todayStr() {
    const d = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  }

  function setTodayDefaults() {
    $("today-pill").textContent = `今天 ${todayStr()}`;
    ["m-date", "p-date", "r-date"].forEach((id) => { if (!$(id).value) $(id).value = todayStr(); });
  }

  // ---------- Tabs ----------
  const tabMeta = {
    materials: { title: "材料進出貨管理", desc: "追蹤材料進出貨、庫存安全水位與請款對帳狀態。" },
    vendors: { title: "廠商管理", desc: "維護供應廠商資料，作為材料進出貨紀錄的關聯來源。" },
    petty: { title: "零用金收支管理", desc: "記錄工地日常零星收入與支出，掌握結餘狀況。" },
    rentals: { title: "機具租借管理", desc: "追蹤現場機具借用人、借出日期與歸還狀態。" },
  };

  function switchTab(name) {
    qa(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
    qa(".panel").forEach((p) => p.classList.toggle("active", p.id === `panel-${name}`));
    $("page-title").textContent = tabMeta[name].title;
    $("page-desc").textContent = tabMeta[name].desc;
  }

  qa(".tab").forEach((btn) => btn.addEventListener("click", () => switchTab(btn.dataset.tab)));

  // ---------- Vendors ----------
  async function loadVendors() {
    const qv = $("vendor-search").value.trim();
    const url = "/api/vendors" + (qv ? `?q=${encodeURIComponent(qv)}` : "");
    state.vendors = await api(url);
    renderVendors();
    syncVendorSelect();
  }

  function renderVendors() {
    $("vendor-count").textContent = state.vendors.length;
    const tbody = $("vendors-tbody");
    if (!state.vendors.length) {
      tbody.innerHTML = `<tr><td colspan="8" class="empty-row">目前沒有廠商資料</td></tr>`;
      return;
    }
    tbody.innerHTML = state.vendors.map((v) => `
      <tr>
        <td>${v.id}</td>
        <td><strong>${escapeHtml(v.name)}</strong></td>
        <td>${escapeHtml(v.category)}</td>
        <td>${escapeHtml(v.contact)}</td>
        <td>${escapeHtml(v.phone)}</td>
        <td>${escapeHtml(v.tax_id)}</td>
        <td><span class="badge ${v.rating === 'A' ? 'badge-ok' : v.rating === 'B' ? 'badge-warn' : 'badge-neutral'}">${escapeHtml(v.rating)}</span></td>
        <td>
          <div class="actions">
            <button class="btn btn-edit btn-mini" data-action="edit-vendor" data-id="${v.id}">編輯</button>
            <button class="btn btn-danger btn-mini" data-action="delete-vendor" data-id="${v.id}">刪除</button>
          </div>
        </td>
      </tr>
    `).join("");
  }

  function syncVendorSelect() {
    const sel = $("m-vendor");
    const current = sel.value;
    const options = ['<option value="">請選擇廠商</option>']
      .concat(state.vendors.map((v) => `<option value="${v.id}">${escapeHtml(v.name)}（${escapeHtml(v.category)}）</option>`));
    sel.innerHTML = options.join("");
    // Keep selection if possible (including when editing material)
    if (current && state.vendors.some(v => String(v.id) === String(current))) sel.value = current;
  }

  function resetVendorForm() {
    $("vendor-id").value = "";
    $("vendor-form").reset();
    $("v-rating").value = "A";
    $("vendor-form-title").textContent = "新增廠商";
    $("vendor-submit").textContent = "新增廠商";
  }

  function editVendor(id) {
    const v = state.vendors.find((x) => x.id === id);
    if (!v) return;
    $("vendor-id").value = v.id;
    $("v-name").value = v.name;
    $("v-category").value = v.category;
    $("v-contact").value = v.contact;
    $("v-phone").value = v.phone;
    $("v-tax").value = v.tax_id;
    $("v-rating").value = v.rating;
    $("vendor-form-title").textContent = "編輯廠商";
    $("vendor-submit").textContent = "儲存變更";
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  $("vendor-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = $("vendor-id").value;
    const payload = {
      name: $("v-name").value.trim(),
      category: $("v-category").value.trim(),
      contact: $("v-contact").value.trim(),
      phone: $("v-phone").value.trim(),
      tax_id: $("v-tax").value.trim(),
      rating: $("v-rating").value,
    };
    try {
      if (id) {
        await api(`/api/vendors/${id}`, { method: "PUT", body: JSON.stringify(payload) });
        toast("廠商資料已更新");
      } else {
        await api("/api/vendors", { method: "POST", body: JSON.stringify(payload) });
        toast("廠商已新增");
      }
      resetVendorForm();
      await loadVendors();
      await loadMaterials(); // refresh joined vendor names
    } catch (err) {
      toast(err.message, true);
    }
  });

  $("vendor-reset").addEventListener("click", resetVendorForm);
  $("vendor-refresh").addEventListener("click", loadVendors);
  $("vendor-search").addEventListener("input", debounce(loadVendors, 250));
  $("vendors-tbody").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;
    const id = Number(btn.dataset.id);
    if (btn.dataset.action === "edit-vendor") editVendor(id);
    if (btn.dataset.action === "delete-vendor") {
      if (!confirm("確定要刪除這筆廠商資料嗎？")) return;
      try {
        await api(`/api/vendors/${id}`, { method: "DELETE" });
        toast("廠商已刪除");
        if (String($("vendor-id").value) === String(id)) resetVendorForm();
        await loadVendors();
        await loadMaterials();
      } catch (err) { toast(err.message, true); }
    }
  });

  // ---------- Materials ----------
  async function loadMaterials() {
    const qv = $("material-search").value.trim();
    const url = "/api/materials" + (qv ? `?q=${encodeURIComponent(qv)}` : "");
    state.materials = await api(url);
    renderMaterials();
    // refresh detail if selected
    if (state.selectedMaterialId) {
      const found = state.materials.find((m) => m.id === state.selectedMaterialId);
      if (found) renderMaterialDetail(found);
      else { state.selectedMaterialId = null; renderMaterialDetail(null); }
    }
  }

  function isLowStock(m) {
    return Number(m.stock) < Number(m.safety_stock);
  }

  function renderMaterials() {
    const tbody = $("materials-tbody");
    if (!state.materials.length) {
      tbody.innerHTML = `<tr><td colspan="12" class="empty-row">目前沒有進出貨資料</td></tr>`;
      return;
    }
    tbody.innerHTML = state.materials.map((m) => {
      const low = isLowStock(m);
      const selected = state.selectedMaterialId === m.id ? "selected" : "";
      const alertClass = low ? "row-alert" : "";
      return `
        <tr class="material-row ${alertClass} ${selected}" data-id="${m.id}">
          <td>
            <span class="badge ${low ? 'badge-danger' : 'badge-ok'}">
              <span class="led ${low ? 'led-red' : 'led-green'}"></span>
              ${low ? '低於安全庫存' : '正常'}
            </span>
          </td>
          <td>${escapeHtml(m.date)}</td>
          <td>${escapeHtml(m.order_no)}</td>
          <td><strong>${escapeHtml(m.material_name)}</strong></td>
          <td>${fmtMoney(m.in_qty)} ${escapeHtml(m.unit)}</td>
          <td>${fmtMoney(m.out_qty)} ${escapeHtml(m.unit)}</td>
          <td class="${low ? 'stock-low' : 'stock-ok'}">${fmtMoney(m.stock)} ${escapeHtml(m.unit)}</td>
          <td>${fmtMoney(m.safety_stock)} ${escapeHtml(m.unit)}</td>
          <td>NT$ ${fmtMoney(m.unit_price)}</td>
          <td>${escapeHtml(m.vendor_name)}</td>
          <td>
            <span class="badge ${m.reconciled ? 'badge-ok' : 'badge-warn'}">${m.reconciled ? '已對帳' : '未對帳'}</span>
          </td>
          <td>
            <div class="actions">
              <button class="btn btn-edit btn-mini" data-action="edit-material" data-id="${m.id}">編輯</button>
              <button class="btn btn-danger btn-mini" data-action="delete-material" data-id="${m.id}">刪除</button>
            </div>
          </td>
        </tr>
      `;
    }).join("");
  }

  function renderMaterialDetail(m) {
    const box = $("material-detail");
    if (!m) {
      box.className = "detail-empty";
      box.innerHTML = `
        <div class="empty-icon">📋</div>
        <p>尚未選取紀錄。請從下方列表點擊一筆進貨紀錄，即可查看對應廠商資訊、單價與對帳狀態。</p>`;
      return;
    }
    const low = isLowStock(m);
    box.className = "detail-content";
    box.innerHTML = `
      <div class="detail-head">
        <div>
          <h4 class="detail-title">${escapeHtml(m.material_name)}</h4>
          <div class="detail-sub">進貨單號：${escapeHtml(m.order_no)}　|　日期：${escapeHtml(m.date)}</div>
        </div>
        <span class="badge ${low ? 'badge-danger' : 'badge-ok'}">
          <span class="led ${low ? 'led-red' : 'led-green'}"></span>${low ? '庫存不足，請叫料' : '庫存正常'}
        </span>
      </div>

      <div class="detail-block">
        <h4>廠商資訊（關聯 vendors）</h4>
        <div class="detail-grid">
          <div class="detail-item"><span class="label">廠商名稱</span><div class="value">${escapeHtml(m.vendor_name)}</div></div>
          <div class="detail-item"><span class="label">工種分類</span><div class="value">${escapeHtml(m.vendor_category || '-')}</div></div>
          <div class="detail-item"><span class="label">聯絡人</span><div class="value">${escapeHtml(m.vendor_contact)}</div></div>
          <div class="detail-item"><span class="label">電話</span><div class="value">${escapeHtml(m.vendor_phone)}</div></div>
          <div class="detail-item"><span class="label">統編</span><div class="value">${escapeHtml(m.vendor_tax_id)}</div></div>
          <div class="detail-item"><span class="label">評價</span><div class="value">${escapeHtml(m.vendor_rating || '-')}</div></div>
        </div>
      </div>

      <div class="detail-block">
        <h4>材料與庫存資訊</h4>
        <div class="detail-grid">
          <div class="detail-item"><span class="label">單價</span><div class="value big">NT$ ${fmtMoney(m.unit_price)}</div></div>
          <div class="detail-item"><span class="label">對帳狀態</span>
            <div class="value"><span class="badge ${m.reconciled ? 'badge-ok' : 'badge-warn'}">${m.reconciled ? '已請款對帳' : '未請款對帳'}</span></div>
          </div>
          <div class="detail-item"><span class="label">進貨數量</span><div class="value">${fmtMoney(m.in_qty)} ${escapeHtml(m.unit)}</div></div>
          <div class="detail-item"><span class="label">領料數量</span><div class="value">${fmtMoney(m.out_qty)} ${escapeHtml(m.unit)}</div></div>
          <div class="detail-item"><span class="label">目前庫存（進貨－領料）</span><div class="value ${low ? 'stock-low' : 'stock-ok'}">${fmtMoney(m.stock)} ${escapeHtml(m.unit)}</div></div>
          <div class="detail-item"><span class="label">安全庫存</span><div class="value">${fmtMoney(m.safety_stock)} ${escapeHtml(m.unit)}</div></div>
        </div>
      </div>

      <div class="detail-block">
        <div class="reconcile-row">
          <div>
            <div style="font-weight:700; color:#2f4440; margin-bottom:4px;">請款對帳操作</div>
            <div class="muted small" style="margin:0;">可在此快速切換此筆進貨紀錄的對帳狀態。</div>
          </div>
          <button class="btn ${m.reconciled ? 'btn-ghost' : 'btn-primary'} btn-sm" id="toggle-reconcile-btn" data-id="${m.id}" data-next="${m.reconciled ? 0 : 1}">
            ${m.reconciled ? '標記為未對帳' : '標記為已對帳'}
          </button>
        </div>
      </div>
    `;
  }

  function resetMaterialForm() {
    $("material-id").value = "";
    $("material-form").reset();
    $("m-date").value = todayStr();
    $("m-reconciled").checked = false;
    $("material-form-title").textContent = "新增進出貨紀錄";
    $("material-submit").textContent = "新增紀錄";
  }

  function editMaterial(id) {
    const m = state.materials.find((x) => x.id === id);
    if (!m) return;
    $("material-id").value = m.id;
    $("m-order").value = m.order_no;
    $("m-date").value = m.date;
    $("m-name").value = m.material_name;
    $("m-unit").value = m.unit;
    $("m-in").value = m.in_qty;
    $("m-out").value = m.out_qty;
    $("m-safety").value = m.safety_stock;
    $("m-price").value = m.unit_price;
    $("m-vendor").value = m.vendor_id;
    $("m-reconciled").checked = !!m.reconciled;
    $("material-form-title").textContent = "編輯進出貨紀錄";
    $("material-submit").textContent = "儲存變更";
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  $("material-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = $("material-id").value;
    const payload = {
      order_no: $("m-order").value.trim(),
      date: $("m-date").value,
      material_name: $("m-name").value.trim(),
      unit: $("m-unit").value.trim(),
      in_qty: Number($("m-in").value),
      out_qty: Number($("m-out").value),
      safety_stock: Number($("m-safety").value),
      unit_price: Number($("m-price").value),
      vendor_id: Number($("m-vendor").value),
      reconciled: $("m-reconciled").checked ? 1 : 0,
    };
    if (!payload.vendor_id) { toast("請選擇供應廠商", true); return; }
    try {
      if (id) {
        await api(`/api/materials/${id}`, { method: "PUT", body: JSON.stringify(payload) });
        toast("進出貨紀錄已更新");
      } else {
        await api("/api/materials", { method: "POST", body: JSON.stringify(payload) });
        toast("進出貨紀錄已新增");
      }
      resetMaterialForm();
      await loadMaterials();
    } catch (err) { toast(err.message, true); }
  });

  $("material-reset").addEventListener("click", resetMaterialForm);
  $("material-refresh").addEventListener("click", loadMaterials);
  $("material-search").addEventListener("input", debounce(loadMaterials, 250));

  $("materials-tbody").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action]");
    if (btn) {
      const id = Number(btn.dataset.id);
      if (btn.dataset.action === "edit-material") { editMaterial(id); return; }
      if (btn.dataset.action === "delete-material") {
        if (!confirm("確定要刪除這筆進出貨紀錄嗎？")) return;
        try {
          await api(`/api/materials/${id}`, { method: "DELETE" });
          toast("進出貨紀錄已刪除");
          if (state.selectedMaterialId === id) { state.selectedMaterialId = null; renderMaterialDetail(null); }
          if (String($("material-id").value) === String(id)) resetMaterialForm();
          await loadMaterials();
        } catch (err) { toast(err.message, true); }
        return;
      }
    }
    const row = e.target.closest("tr.material-row");
    if (!row) return;
    const id = Number(row.dataset.id);
    state.selectedMaterialId = id;
    const m = state.materials.find((x) => x.id === id);
    renderMaterials(); // update selected highlight
    renderMaterialDetail(m || null);
  });

  // Detail panel toggle reconcile
  $("material-detail").addEventListener("click", async (e) => {
    const btn = e.target.closest("#toggle-reconcile-btn");
    if (!btn) return;
    const id = Number(btn.dataset.id);
    const next = Number(btn.dataset.next);
    try {
      const updated = await api(`/api/materials/${id}/reconciled`, { method: "PATCH", body: JSON.stringify({ reconciled: next }) });
      toast(next ? "已標記為已對帳" : "已標記為未對帳");
      // update local state
      const idx = state.materials.findIndex((m) => m.id === id);
      if (idx >= 0) state.materials[idx] = updated;
      renderMaterials();
      renderMaterialDetail(updated);
    } catch (err) { toast(err.message, true); }
  });

  // ---------- Petty cash ----------
  async function loadPetty() {
    const qv = $("petty-search").value.trim();
    const url = "/api/petty-cash" + (qv ? `?q=${encodeURIComponent(qv)}` : "");
    const data = await api(url);
    state.petty = data.items || [];
    renderPetty(data.summary || { income: 0, expense: 0, balance: 0 });
  }

  function renderPetty(summary) {
    $("petty-income").textContent = fmtMoney(summary.income);
    $("petty-expense").textContent = fmtMoney(summary.expense);
    $("petty-balance").textContent = fmtMoney(summary.balance);
    const tbody = $("petty-tbody");
    if (!state.petty.length) {
      tbody.innerHTML = `<tr><td colspan="7" class="empty-row">目前沒有零用金資料</td></tr>`;
      return;
    }
    tbody.innerHTML = state.petty.map((p) => `
      <tr>
        <td>${escapeHtml(p.date)}</td>
        <td><span class="badge ${p.type === '收入' ? 'badge-ok' : 'badge-warn'}">${escapeHtml(p.type)}</span></td>
        <td>${escapeHtml(p.item)}</td>
        <td class="${p.type === '收入' ? 'stock-ok' : 'stock-low'}">${p.type === '收入' ? '+' : '-'} NT$ ${fmtMoney(p.amount)}</td>
        <td>${escapeHtml(p.handler)}</td>
        <td>${escapeHtml(p.note || '')}</td>
        <td>
          <div class="actions">
            <button class="btn btn-edit btn-mini" data-action="edit-petty" data-id="${p.id}">編輯</button>
            <button class="btn btn-danger btn-mini" data-action="delete-petty" data-id="${p.id}">刪除</button>
          </div>
        </td>
      </tr>
    `).join("");
  }

  function resetPettyForm() {
    $("petty-id").value = "";
    $("petty-form").reset();
    $("p-date").value = todayStr();
    $("p-type").value = "支出";
    $("petty-form-title").textContent = "新增零用金紀錄";
    $("petty-submit").textContent = "新增紀錄";
  }

  function editPetty(id) {
    const p = state.petty.find((x) => x.id === id);
    if (!p) return;
    $("petty-id").value = p.id;
    $("p-date").value = p.date;
    $("p-type").value = p.type;
    $("p-item").value = p.item;
    $("p-amount").value = p.amount;
    $("p-handler").value = p.handler;
    $("p-note").value = p.note || "";
    $("petty-form-title").textContent = "編輯零用金紀錄";
    $("petty-submit").textContent = "儲存變更";
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  $("petty-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = $("petty-id").value;
    const payload = {
      date: $("p-date").value,
      type: $("p-type").value,
      item: $("p-item").value.trim(),
      amount: Number($("p-amount").value),
      handler: $("p-handler").value.trim(),
      note: $("p-note").value.trim(),
    };
    try {
      if (id) {
        await api(`/api/petty-cash/${id}`, { method: "PUT", body: JSON.stringify(payload) });
        toast("零用金紀錄已更新");
      } else {
        await api("/api/petty-cash", { method: "POST", body: JSON.stringify(payload) });
        toast("零用金紀錄已新增");
      }
      resetPettyForm();
      await loadPetty();
    } catch (err) { toast(err.message, true); }
  });

  $("petty-reset").addEventListener("click", resetPettyForm);
  $("petty-refresh").addEventListener("click", loadPetty);
  $("petty-search").addEventListener("input", debounce(loadPetty, 250));
  $("petty-tbody").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;
    const id = Number(btn.dataset.id);
    if (btn.dataset.action === "edit-petty") editPetty(id);
    if (btn.dataset.action === "delete-petty") {
      if (!confirm("確定要刪除這筆零用金紀錄嗎？")) return;
      try {
        await api(`/api/petty-cash/${id}`, { method: "DELETE" });
        toast("零用金紀錄已刪除");
        if (String($("petty-id").value) === String(id)) resetPettyForm();
        await loadPetty();
      } catch (err) { toast(err.message, true); }
    }
  });

  // ---------- Rentals ----------
  async function loadRentals() {
    const qv = $("rental-search").value.trim();
    const url = "/api/rentals" + (qv ? `?q=${encodeURIComponent(qv)}` : "");
    state.rentals = await api(url);
    renderRentals();
  }

  function renderRentals() {
    const outCount = state.rentals.filter((r) => r.status === "借出中").length;
    const backCount = state.rentals.filter((r) => r.status === "已歸還").length;
    $("rental-out-count").textContent = outCount;
    $("rental-back-count").textContent = backCount;

    const tbody = $("rentals-tbody");
    if (!state.rentals.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty-row">目前沒有機具租借資料</td></tr>`;
      return;
    }
    tbody.innerHTML = state.rentals.map((r) => `
      <tr>
        <td><strong>${escapeHtml(r.equipment_name)}</strong></td>
        <td>${escapeHtml(r.borrower)}</td>
        <td>${escapeHtml(r.borrow_date)}</td>
        <td><span class="badge ${r.status === '借出中' ? 'badge-warn' : 'badge-ok'}">${escapeHtml(r.status)}</span></td>
        <td>
          <div class="actions">
            <button class="btn btn-ghost btn-mini" data-action="toggle-rental" data-id="${r.id}" data-next="${r.status === '借出中' ? '已歸還' : '借出中'}">${r.status === '借出中' ? '標記歸還' : '標記借出'}</button>
            <button class="btn btn-edit btn-mini" data-action="edit-rental" data-id="${r.id}">編輯</button>
            <button class="btn btn-danger btn-mini" data-action="delete-rental" data-id="${r.id}">刪除</button>
          </div>
        </td>
      </tr>
    `).join("");
  }

  function resetRentalForm() {
    $("rental-id").value = "";
    $("rental-form").reset();
    $("r-date").value = todayStr();
    $("r-status").value = "借出中";
    $("rental-form-title").textContent = "新增機具租借紀錄";
    $("rental-submit").textContent = "新增紀錄";
  }

  function editRental(id) {
    const r = state.rentals.find((x) => x.id === id);
    if (!r) return;
    $("rental-id").value = r.id;
    $("r-name").value = r.equipment_name;
    $("r-borrower").value = r.borrower;
    $("r-date").value = r.borrow_date;
    $("r-status").value = r.status;
    $("rental-form-title").textContent = "編輯機具租借紀錄";
    $("rental-submit").textContent = "儲存變更";
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  $("rental-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = $("rental-id").value;
    const payload = {
      equipment_name: $("r-name").value.trim(),
      borrower: $("r-borrower").value.trim(),
      borrow_date: $("r-date").value,
      status: $("r-status").value,
    };
    try {
      if (id) {
        await api(`/api/rentals/${id}`, { method: "PUT", body: JSON.stringify(payload) });
        toast("機具租借紀錄已更新");
      } else {
        await api("/api/rentals", { method: "POST", body: JSON.stringify(payload) });
        toast("機具租借紀錄已新增");
      }
      resetRentalForm();
      await loadRentals();
    } catch (err) { toast(err.message, true); }
  });

  $("rental-reset").addEventListener("click", resetRentalForm);
  $("rental-refresh").addEventListener("click", loadRentals);
  $("rental-search").addEventListener("input", debounce(loadRentals, 250));
  $("rentals-tbody").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;
    const id = Number(btn.dataset.id);
    if (btn.dataset.action === "edit-rental") { editRental(id); return; }
    if (btn.dataset.action === "delete-rental") {
      if (!confirm("確定要刪除這筆機具租借紀錄嗎？")) return;
      try {
        await api(`/api/rentals/${id}`, { method: "DELETE" });
        toast("機具租借紀錄已刪除");
        if (String($("rental-id").value) === String(id)) resetRentalForm();
        await loadRentals();
      } catch (err) { toast(err.message, true); }
      return;
    }
    if (btn.dataset.action === "toggle-rental") {
      const r = state.rentals.find((x) => x.id === id);
      if (!r) return;
      const next = btn.dataset.next;
      try {
        await api(`/api/rentals/${id}`, {
          method: "PUT",
          body: JSON.stringify({ equipment_name: r.equipment_name, borrower: r.borrower, borrow_date: r.borrow_date, status: next }),
        });
        toast(`狀態已更新為「${next}」`);
        await loadRentals();
      } catch (err) { toast(err.message, true); }
    }
  });

  // ---------- Helpers ----------
  function debounce(fn, ms) {
    let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
  }

  // ---------- Init ----------
  async function init() {
    setTodayDefaults();
    try {
      // load vendors first so material form select is ready
      await loadVendors();
      await Promise.all([loadMaterials(), loadPetty(), loadRentals()]);
      // auto-select first low-stock material to demonstrate the feature
      const low = state.materials.find(isLowStock);
      if (low) {
        state.selectedMaterialId = low.id;
        renderMaterials();
        renderMaterialDetail(low);
      }
    } catch (err) {
      console.error(err);
      toast("初始化載入失敗：" + err.message, true);
    }
  }

  init();
})();
