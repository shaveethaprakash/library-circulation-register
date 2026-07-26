// app.js
// Handles all client-side behaviour: fetching records, rendering the table,
// search/filter, the add/edit modal, and every loading/empty/error state
// (Task 4). The server is always the source of truth for status and
// days_overdue -- this file never computes or overrides those.

const els = {
  search: document.getElementById("search"),
  statusFilter: document.getElementById("status-filter"),
  resultCount: document.getElementById("result-count"),
  statsStrip: document.getElementById("stats-strip"),
  statsList: document.getElementById("stats-list"),
  loading: document.getElementById("state-loading"),
  error: document.getElementById("state-error"),
  errorMessage: document.getElementById("error-message"),
  empty: document.getElementById("state-empty"),
  table: document.getElementById("records-table"),
  tbody: document.getElementById("records-body"),
  btnNew: document.getElementById("btn-new"),
  btnRetry: document.getElementById("btn-retry"),
  modalBackdrop: document.getElementById("modal-backdrop"),
  modalTitle: document.getElementById("modal-title"),
  form: document.getElementById("record-form"),
  formErrors: document.getElementById("form-errors"),
  btnCancel: document.getElementById("btn-cancel"),
  fIssueId: document.getElementById("f-issue-id"),
  fBookId: document.getElementById("f-book-id"),
  fTitle: document.getElementById("f-title"),
  fMember: document.getElementById("f-member"),
  fIssueDate: document.getElementById("f-issue-date"),
  fDueDate: document.getElementById("f-due-date"),
  fReturnDate: document.getElementById("f-return-date"),
};

let searchDebounce = null;

function setState(state) {
  // state: 'loading' | 'error' | 'empty' | 'ready'
  els.loading.hidden = state !== "loading";
  els.error.hidden = state !== "error";
  els.empty.hidden = state !== "empty";
  els.table.hidden = state !== "ready";
}

function badgeClass(status) {
  switch (status) {
    case "Overdue": return "badge-overdue";
    case "Returned": return "badge-returned";
    case "Returned late": return "badge-late";
    default: return "badge-issued";
  }
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}

function renderRows(records) {
  els.tbody.innerHTML = records.map((r) => `
    <tr>
      <td data-label="Book">
        <span class="title-text">${escapeHtml(r.title)}</span>
        <span class="book-id">${escapeHtml(r.book_id)}</span>
      </td>
      <td data-label="Member">
        ${r.member_name
          ? escapeHtml(r.member_name)
          : `<span class="member-missing">Not recorded</span>`}
      </td>
      <td data-label="Issued" class="date-mono">${escapeHtml(r.issue_date)}</td>
      <td data-label="Due" class="date-mono">${escapeHtml(r.due_date)}</td>
      <td data-label="Status">
        <span class="badge ${badgeClass(r.status)}">${escapeHtml(r.status)}</span>
        ${r.status === "Overdue" ? `<span class="overdue-days">${r.days_overdue} day${r.days_overdue === 1 ? "" : "s"} overdue</span>` : ""}
      </td>
      <td data-label="Actions" class="row-actions">
        <button data-action="edit" data-id="${r.issue_id}">Edit</button>
        ${!r.return_date ? `<button data-action="return" data-id="${r.issue_id}">Mark returned</button>` : ""}
      </td>
    </tr>
  `).join("");
}

async function loadStats() {
  try {
    const res = await fetch("/api/stats");
    if (!res.ok) return; // stats are a nice-to-have; failure here shouldn't block the main view
    const data = await res.json();
    if (!data.most_borrowed || data.most_borrowed.length === 0) return;
    els.statsList.textContent = data.most_borrowed
      .map((t) => `${t.title} (${t.times_issued})`)
      .join("  ·  ");
    els.statsStrip.hidden = false;
  } catch (e) {
    // Silent on purpose -- this is a secondary panel, not a core state (Task 4 covers the core states).
  }
}

async function loadRecords() {
  setState("loading");
  const params = new URLSearchParams();
  const q = els.search.value.trim();
  const status = els.statusFilter.value;
  if (q) params.set("q", q);
  if (status && status !== "All") params.set("status", status);

  try {
    const res = await fetch(`/api/records?${params.toString()}`);
    if (!res.ok) {
      throw new Error(`Server responded with ${res.status}`);
    }
    const data = await res.json();
    els.resultCount.textContent = `${data.count} record${data.count === 1 ? "" : "s"}`;

    if (data.count === 0) {
      setState("empty");
      return;
    }
    renderRows(data.records);
    setState("ready");
  } catch (err) {
    els.errorMessage.textContent =
      "Could not load records. Check your connection and try again.";
    setState("error");
  }
}

function openModal(mode, record) {
  els.form.reset();
  els.formErrors.hidden = true;
  if (mode === "new") {
    els.modalTitle.textContent = "New issue";
    els.fIssueId.value = "";
    els.fIssueDate.valueAsDate = new Date();
  } else {
    els.modalTitle.textContent = `Edit issue — ${record.book_id}`;
    els.fIssueId.value = record.issue_id;
    els.fBookId.value = record.book_id;
    els.fTitle.value = record.title;
    els.fMember.value = record.member_name || "";
    els.fIssueDate.value = record.issue_date;
    els.fDueDate.value = record.due_date;
    els.fReturnDate.value = record.return_date || "";
  }
  els.modalBackdrop.hidden = false;
  els.fBookId.focus();
}

function closeModal() {
  els.modalBackdrop.hidden = true;
}

async function submitForm(e) {
  e.preventDefault();
  const payload = {
    book_id: els.fBookId.value,
    title: els.fTitle.value,
    member_name: els.fMember.value || null,
    issue_date: els.fIssueDate.value,
    due_date: els.fDueDate.value,
    return_date: els.fReturnDate.value || null,
  };
  const issueId = els.fIssueId.value;
  const isEdit = !!issueId;

  try {
    const res = await fetch(isEdit ? `/api/records/${issueId}` : "/api/records", {
      method: isEdit ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (!res.ok) {
      els.formErrors.textContent = (data.errors || [data.error || "Could not save this record."]).join("\n");
      els.formErrors.hidden = false;
      return;
    }

    closeModal();
    await loadRecords();
    await loadStats();
  } catch (err) {
    els.formErrors.textContent = "Could not reach the server. Your changes were not saved.";
    els.formErrors.hidden = false;
  }
}

async function handleRowAction(e) {
  const btn = e.target.closest("button[data-action]");
  if (!btn) return;
  const id = btn.dataset.id;
  const action = btn.dataset.action;

  if (action === "edit") {
    try {
      const res = await fetch(`/api/records/${id}`);
      if (!res.ok) {
        alert("This record could not be found. It may have been removed.");
        await loadRecords();
        return;
      }
      const record = await res.json();
      openModal("edit", record);
    } catch (err) {
      alert("Could not load this record. Check your connection and try again.");
    }
  }

  if (action === "return") {
    const today = new Date().toISOString().slice(0, 10);
    try {
      const res = await fetch(`/api/records/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ return_date: today }),
      });
      if (!res.ok) {
        alert("Could not mark this record as returned. Please try again.");
        return;
      }
      await loadRecords();
      await loadStats();
    } catch (err) {
      alert("Could not reach the server. Please try again.");
    }
  }
}

els.search.addEventListener("input", () => {
  clearTimeout(searchDebounce);
  searchDebounce = setTimeout(loadRecords, 250);
});
els.statusFilter.addEventListener("change", loadRecords);
els.btnNew.addEventListener("click", () => openModal("new"));
els.btnCancel.addEventListener("click", closeModal);
els.modalBackdrop.addEventListener("click", (e) => { if (e.target === els.modalBackdrop) closeModal(); });
els.form.addEventListener("submit", submitForm);
els.btnRetry.addEventListener("click", loadRecords);
els.tbody.addEventListener("click", handleRowAction);

loadRecords();
loadStats();
