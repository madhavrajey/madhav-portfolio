(function () {
  "use strict";

  const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

  async function postForm(url, formData) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "X-CSRFToken": csrfToken },
      body: formData,
    });
    let data = {};
    try { data = await res.json(); } catch { /* non-JSON response */ }
    return { ok: res.ok, data };
  }

  /* ---- Project / testimonial create+edit forms --------------------------- */
  const dataForm = document.getElementById("projectForm") || document.getElementById("testimonialForm");
  if (dataForm) {
    const statusEl = document.getElementById("formStatus");
    dataForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const submitBtn = dataForm.querySelector('button[type="submit"]');
      submitBtn.disabled = true;
      const originalLabel = submitBtn.textContent;
      submitBtn.textContent = "Saving…";

      const fd = new FormData(dataForm);
      const { ok, data } = await postForm(dataForm.dataset.url, fd);

      submitBtn.disabled = false;
      submitBtn.textContent = originalLabel;

      if (ok && data.success) {
        if (data.redirect) {
          window.location.href = data.redirect;
        } else {
          if (statusEl) { statusEl.textContent = "Saved."; statusEl.className = "form-status success"; }
          dataForm.reset();
        }
      } else if (statusEl) {
        statusEl.textContent = data.error || "Something went wrong. Please check the form and try again.";
        statusEl.className = "form-status error";
      }
    });
  }

  /* ---- Delete confirmation dialog ---------------------------------------- */
  const dialog = document.getElementById("confirmDialog");
  const confirmMessage = document.getElementById("confirmMessage");
  const confirmOk = document.getElementById("confirmOk");
  const confirmCancel = document.getElementById("confirmCancel");
  let pendingDelete = null;

  document.querySelectorAll(".delete-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!dialog) return;
      confirmMessage.textContent = btn.dataset.confirm || "Are you sure?";
      pendingDelete = btn;
      dialog.showModal();
    });
  });

  confirmCancel?.addEventListener("click", () => { pendingDelete = null; dialog.close(); });

  confirmOk?.addEventListener("click", async () => {
    if (!pendingDelete) return;
    const btn = pendingDelete;
    const row = btn.closest("tr, .message-card");
    btn.disabled = true;
    const { ok, data } = await postForm(btn.dataset.url, new FormData());
    dialog.close();
    if (ok && data.success && row) {
      row.remove();
    }
    pendingDelete = null;
  });

  /* ---- Publish/unpublish + hide/publish toggles ---------------------------- */
  document.querySelectorAll(".toggle-status-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      const { ok, data } = await postForm(btn.dataset.url, new FormData());
      btn.disabled = false;
      if (ok && data.success) {
        window.location.reload();
      }
    });
  });

  /* ---- Mark message as read ------------------------------------------------- */
  document.querySelectorAll(".mark-read-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const { ok, data } = await postForm(btn.dataset.url, new FormData());
      if (ok && data.success) {
        const card = btn.closest(".message-card");
        card?.classList.remove("unread");
        btn.remove();
      }
    });
  });
})();
