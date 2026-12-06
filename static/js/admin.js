/**
 * QueueFlow - Admin Dashboard Controller
 * Queue operations, filtering, search, audit history modal, and Chart.js analytics
 */

let hourlyChart = null;
let statusChart = null;
let currentStatusFilter = "all";
let currentCategoryFilter = "all";
let currentSearchQuery = "";
let adminPollTimer = null;

document.addEventListener("DOMContentLoaded", () => {
  // 1. Initialize Analytics Charts
  initCharts();

  // 2. Load Tokens and Metrics
  loadAdminTokens();
  loadAdminStats();

  // 3. Periodic Poll Fallback
  adminPollTimer = setInterval(() => {
    loadAdminTokens(false);
    loadAdminStats(false);
  }, 4000);

  // 4. Bind Control Buttons
  bindQueueActionButtons();
  bindFilterControls();
  bindWalkinTokenForm();
  bindResetQueueModal();

  // 5. SocketIO Real-time listeners
  if (typeof socket !== "undefined" && socket) {
    socket.on("queue_updated", () => {
      loadAdminTokens(false);
      loadAdminStats(false);
    });
    socket.on("token_called", (data) => {
      loadAdminTokens(false);
      loadAdminStats(false);
    });
  }
});

/**
 * Initializes Chart.js visualization widgets
 */
function initCharts() {
  const hourlyCanvas = document.getElementById("hourlyActivityChart");
  const statusCanvas = document.getElementById("statusDistributionChart");

  if (hourlyCanvas && typeof Chart !== "undefined") {
    hourlyChart = new Chart(hourlyCanvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00", "18:00"],
        datasets: [{
          label: "Tokens Issued",
          data: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
          backgroundColor: "#315EFB",
          borderRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, ticks: { stepSize: 1 } },
          x: { grid: { display: false } }
        }
      }
    });
  }

  if (statusCanvas && typeof Chart !== "undefined") {
    statusChart = new Chart(statusCanvas.getContext("2d"), {
      type: "doughnut",
      data: {
        labels: ["Waiting", "Serving", "Completed", "Skipped/Cancelled"],
        datasets: [{
          data: [0, 0, 0, 0],
          backgroundColor: ["#B7791F", "#315EFB", "#14845B", "#C24141"],
          borderWidth: 2
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom", labels: { boxWidth: 12, font: { size: 11 } } }
        },
        cutout: "70%"
      }
    });
  }
}

/**
 * Fetches dashboard stats & updates cards and graphs
 */
async function loadAdminStats(showLoading = false) {
  try {
    const res = await fetch("/api/admin/stats");
    const json = await res.json();
    if (json.success && json.stats) {
      const s = json.stats;

      // Update stat cards
      const elTotal = document.getElementById("stat-total-tokens");
      const elWaiting = document.getElementById("stat-waiting-tokens");
      const elServing = document.getElementById("stat-serving-tokens");
      const elCompleted = document.getElementById("stat-completed-tokens");
      const elSkipped = document.getElementById("stat-skipped-tokens");
      const elAvgWait = document.getElementById("stat-avg-wait");
      const elAvgService = document.getElementById("stat-avg-service");

      if (elTotal) elTotal.textContent = s.total_generated;
      if (elWaiting) elWaiting.textContent = s.currently_waiting;
      if (elServing) elServing.textContent = s.currently_serving;
      if (elCompleted) elCompleted.textContent = s.successfully_completed;
      if (elSkipped) elSkipped.textContent = s.skipped_cancelled;
      if (elAvgWait) elAvgWait.textContent = `${s.avg_wait_minutes}m`;
      if (elAvgService) elAvgService.textContent = `${s.avg_service_minutes}m`;

      // Update Charts
      if (hourlyChart && s.hourly_counts) {
        hourlyChart.data.labels = s.hourly_labels;
        hourlyChart.data.datasets[0].data = s.hourly_counts;
        hourlyChart.update();
      }

      if (statusChart) {
        statusChart.data.datasets[0].data = [
          s.currently_waiting,
          s.currently_serving,
          s.successfully_completed,
          s.skipped_cancelled
        ];
        statusChart.update();
      }
    }
  } catch (err) {
    console.warn("Failed to load admin stats:", err);
  }
}

/**
 * Fetches filtered tokens and renders the management table
 */
async function loadAdminTokens(showLoading = true) {
  const tableBody = document.getElementById("admin-tokens-table-body");
  if (!tableBody) return;

  if (showLoading && tableBody.children.length === 0) {
    tableBody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted"><span class="spinner-border spinner-border-sm me-2"></span> Loading queue data...</td></tr>`;
  }

  try {
    const params = new URLSearchParams();
    if (currentStatusFilter && currentStatusFilter !== "all") params.append("status", currentStatusFilter);
    if (currentCategoryFilter && currentCategoryFilter !== "all") params.append("category_id", currentCategoryFilter);
    if (currentSearchQuery) params.append("search", currentSearchQuery);

    const res = await fetch(`/api/admin/tokens?${params.toString()}`);
    const json = await res.json();

    if (json.success && json.tokens) {
      renderTokenRows(json.tokens);
    }
  } catch (err) {
    console.warn("Failed to load admin tokens:", err);
  }
}

/**
 * Renders HTML table rows for tokens
 */
function renderTokenRows(tokens) {
  const tableBody = document.getElementById("admin-tokens-table-body");
  const countBadge = document.getElementById("filtered-token-count");
  if (!tableBody) return;

  if (countBadge) countBadge.textContent = `${tokens.length} records`;

  if (tokens.length === 0) {
    tableBody.innerHTML = `
      <tr>
        <td colspan="7" class="text-center py-5 text-muted">
          <i class="bi bi-inbox fs-2 d-block mb-2"></i>
          No tokens match the current filter criteria.
        </td>
      </tr>
    `;
    return;
  }

  const statusClasses = {
    waiting: "badge-waiting",
    serving: "badge-serving",
    completed: "badge-completed",
    skipped: "badge-skipped",
    cancelled: "badge-cancelled"
  };

  const rowsHtml = tokens.map((t) => {
    // Action buttons based on status
    let actionButtons = "";

    if (t.status === "waiting") {
      actionButtons = `
        <button class="btn btn-sm btn-outline-primary me-1" onclick="callSpecificToken(${t.id})" title="Call this token">
          <i class="bi bi-megaphone"></i> Call
        </button>
        <button class="btn btn-sm btn-outline-danger" onclick="cancelSpecificToken(${t.id})" title="Cancel token">
          <i class="bi bi-x-circle"></i>
        </button>
      `;
    } else if (t.status === "serving") {
      actionButtons = `
        <button class="btn btn-sm btn-success me-1" onclick="completeSpecificToken(${t.id})" title="Complete service">
          <i class="bi bi-check2"></i> Complete
        </button>
        <button class="btn btn-sm btn-outline-warning me-1" onclick="recallSpecificToken(${t.id})" title="Recall again">
          <i class="bi bi-arrow-repeat"></i> Recall
        </button>
        <button class="btn btn-sm btn-outline-secondary me-1" onclick="skipSpecificToken(${t.id})" title="Skip customer">
          <i class="bi bi-skip-forward"></i> Skip
        </button>
      `;
    }

    actionButtons += `
      <button class="btn btn-sm btn-light border ms-1" onclick="viewTokenHistory(${t.id}, '${escapeHtml(t.token_number)}')" title="Audit Trail">
        <i class="bi bi-clock-history"></i>
      </button>
    `;

    return `
      <tr>
        <td>
          <span class="fw-bold font-monospace fs-6 text-primary">${escapeHtml(t.token_number)}</span>
          ${t.position ? `<br><small class="text-muted">Pos: #${t.position}</small>` : ''}
        </td>
        <td>
          <div class="fw-semibold">${escapeHtml(t.customer_name)}</div>
        </td>
        <td>
          <span class="badge bg-light text-dark border">${escapeHtml(t.category_name)}</span>
        </td>
        <td>
          <small class="text-muted">${escapeHtml(t.counter_name || '—')}</small>
        </td>
        <td>
          <small class="text-muted">${escapeHtml(t.created_time || t.created_at)}</small>
        </td>
        <td>
          <span class="badge-status ${statusClasses[t.status] || 'badge-waiting'}">
            ${escapeHtml(t.status)}
          </span>
        </td>
        <td class="text-end text-nowrap">
          ${actionButtons}
        </td>
      </tr>
    `;
  }).join("");

  tableBody.innerHTML = rowsHtml;
}

/**
 * Queue Action Button Bindings
 */
function bindQueueActionButtons() {
  // Call Next button (Main Bar)
  const callNextBtn = document.getElementById("btn-call-next");
  if (callNextBtn) {
    callNextBtn.addEventListener("click", async () => {
      const counterSelect = document.getElementById("control-counter-select");
      const counterId = counterSelect ? counterSelect.value : null;

      callNextBtn.disabled = true;
      try {
        const res = await fetch("/api/queue/call-next", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ counter_id: counterId || null })
        });
        const data = await res.json();
        if (data.success) {
          showToast(data.message, "success");
          loadAdminTokens(false);
          loadAdminStats(false);
        } else {
          showToast(data.message, "warning");
        }
      } catch (e) {
        showToast("Error calling next token.", "danger");
      } finally {
        callNextBtn.disabled = false;
      }
    });
  }

  // Complete Active Token Button
  const completeActiveBtn = document.getElementById("btn-complete-active");
  if (completeActiveBtn) {
    completeActiveBtn.addEventListener("click", async () => {
      // Find current serving token
      const res = await fetch("/api/admin/tokens?status=serving");
      const json = await res.json();
      if (json.tokens && json.tokens.length > 0) {
        completeSpecificToken(json.tokens[0].id);
      } else {
        showToast("No token is currently serving to complete.", "info");
      }
    });
  }

  // Skip Active Token Button
  const skipActiveBtn = document.getElementById("btn-skip-active");
  if (skipActiveBtn) {
    skipActiveBtn.addEventListener("click", async () => {
      const res = await fetch("/api/admin/tokens?status=serving");
      const json = await res.json();
      if (json.tokens && json.tokens.length > 0) {
        skipSpecificToken(json.tokens[0].id);
      } else {
        showToast("No token is currently serving to skip.", "info");
      }
    });
  }

  // Recall Active Token Button
  const recallActiveBtn = document.getElementById("btn-recall-active");
  if (recallActiveBtn) {
    recallActiveBtn.addEventListener("click", async () => {
      const res = await fetch("/api/admin/tokens?status=serving");
      const json = await res.json();
      if (json.tokens && json.tokens.length > 0) {
        recallSpecificToken(json.tokens[0].id);
      } else {
        showToast("No token is currently serving to recall.", "info");
      }
    });
  }
}

/**
 * Filter controls (Status tabs, Category dropdown, Search input)
 */
function bindFilterControls() {
  // Status filter buttons
  const statusFilterBtns = document.querySelectorAll(".btn-status-filter");
  statusFilterBtns.forEach((btn) => {
    btn.addEventListener("click", (e) => {
      statusFilterBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      currentStatusFilter = btn.dataset.status;
      loadAdminTokens(true);
    });
  });

  // Category filter select
  const catSelect = document.getElementById("filter-category-select");
  if (catSelect) {
    catSelect.addEventListener("change", (e) => {
      currentCategoryFilter = e.target.value;
      loadAdminTokens(true);
    });
  }

  // Search input with debounce
  const searchInput = document.getElementById("search-tokens-input");
  let searchTimer = null;
  if (searchInput) {
    searchInput.addEventListener("input", (e) => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        currentSearchQuery = e.target.value.trim();
        loadAdminTokens(false);
      }, 300);
    });
  }
}

/**
 * Issue Admin Walk-in Token Modal
 */
function bindWalkinTokenForm() {
  const form = document.getElementById("admin-walkin-token-form");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const nameInput = document.getElementById("walkin_customer_name");
    const categorySelect = document.getElementById("walkin_category_select");
    const phoneInput = document.getElementById("walkin_phone");
    const submitBtn = document.getElementById("btn-submit-walkin");

    if (!nameInput.value.trim()) {
      showToast("Please enter customer name.", "warning");
      return;
    }

    submitBtn.disabled = true;
    try {
      const res = await fetch("/api/queue/admin-generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: nameInput.value.trim(),
          category_id: categorySelect.value,
          phone: phoneInput ? phoneInput.value.trim() : ""
        })
      });
      const data = await res.json();
      if (data.success) {
        showToast(`Token ${data.token.token_number} generated for ${nameInput.value.trim()}!`, "success");
        form.reset();
        // Close modal
        const modalEl = document.getElementById("walkinTokenModal");
        if (modalEl && typeof bootstrap !== "undefined") {
          const bsModal = bootstrap.Modal.getInstance(modalEl);
          if (bsModal) bsModal.hide();
        }
        loadAdminTokens(false);
        loadAdminStats(false);
      } else {
        showToast(data.message, "danger");
      }
    } catch (err) {
      showToast("Error generating walk-in token.", "danger");
    } finally {
      submitBtn.disabled = false;
    }
  });
}

/**
 * Reset Queue Modal Confirmation
 */
function bindResetQueueModal() {
  const confirmBtn = document.getElementById("btn-confirm-queue-reset");
  if (!confirmBtn) return;

  confirmBtn.addEventListener("click", async () => {
    confirmBtn.disabled = true;
    try {
      const res = await fetch("/api/queue/reset", { method: "POST" });
      const data = await res.json();
      if (data.success) {
        showToast(data.message, "success");
        const modalEl = document.getElementById("resetQueueModal");
        if (modalEl && typeof bootstrap !== "undefined") {
          const bsModal = bootstrap.Modal.getInstance(modalEl);
          if (bsModal) bsModal.hide();
        }
        loadAdminTokens(false);
        loadAdminStats(false);
      } else {
        showToast(data.message, "danger");
      }
    } catch (e) {
      showToast("Error resetting queue.", "danger");
    } finally {
      confirmBtn.disabled = false;
    }
  });
}

// ----------------------------------------------------
// Action functions callable from table rows
// ----------------------------------------------------
async function callSpecificToken(tokenId) {
  try {
    const res = await fetch("/api/queue/call-next", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token_id: tokenId })
    });
    const data = await res.json();
    if (data.success) {
      showToast(data.message, "success");
      loadAdminTokens(false);
      loadAdminStats(false);
    } else {
      showToast(data.message, "warning");
    }
  } catch (e) {
    showToast("Error calling token.", "danger");
  }
}

async function completeSpecificToken(tokenId) {
  try {
    const res = await fetch("/api/queue/complete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token_id: tokenId })
    });
    const data = await res.json();
    if (data.success) {
      showToast(data.message, "success");
      loadAdminTokens(false);
      loadAdminStats(false);
    } else {
      showToast(data.message, "warning");
    }
  } catch (e) {
    showToast("Error completing token.", "danger");
  }
}

async function skipSpecificToken(tokenId) {
  try {
    const res = await fetch("/api/queue/skip", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token_id: tokenId })
    });
    const data = await res.json();
    if (data.success) {
      showToast(data.message, "info");
      loadAdminTokens(false);
      loadAdminStats(false);
    } else {
      showToast(data.message, "warning");
    }
  } catch (e) {
    showToast("Error skipping token.", "danger");
  }
}

async function recallSpecificToken(tokenId) {
  try {
    const res = await fetch("/api/queue/recall", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token_id: tokenId })
    });
    const data = await res.json();
    if (data.success) {
      showToast(data.message, "success");
      playCounterChime();
    } else {
      showToast(data.message, "warning");
    }
  } catch (e) {
    showToast("Error recalling token.", "danger");
  }
}

async function cancelSpecificToken(tokenId) {
  if (!confirm("Are you sure you want to cancel this token?")) return;
  try {
    const res = await fetch("/api/queue/cancel", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token_id: tokenId, reason: "Cancelled by Admin" })
    });
    const data = await res.json();
    if (data.success) {
      showToast(data.message, "info");
      loadAdminTokens(false);
      loadAdminStats(false);
    } else {
      showToast(data.message, "warning");
    }
  } catch (e) {
    showToast("Error cancelling token.", "danger");
  }
}

/**
 * Opens Audit Trail History Modal for a token
 */
async function viewTokenHistory(tokenId, tokenNumber) {
  const modalEl = document.getElementById("tokenHistoryModal");
  const modalTitle = document.getElementById("historyModalTokenNumber");
  const historyTimeline = document.getElementById("tokenHistoryTimeline");

  if (modalTitle) modalTitle.textContent = tokenNumber;
  if (historyTimeline) {
    historyTimeline.innerHTML = '<div class="text-center py-3"><span class="spinner-border spinner-border-sm me-2"></span> Loading audit history...</div>';
  }

  if (modalEl && typeof bootstrap !== "undefined") {
    const bsModal = new bootstrap.Modal(modalEl);
    bsModal.show();
  }

  try {
    const res = await fetch(`/api/admin/token/${tokenId}/history`);
    const data = await res.json();
    if (data.success && data.history) {
      if (data.history.length === 0) {
        historyTimeline.innerHTML = '<div class="text-muted text-center py-3">No history logs recorded.</div>';
        return;
      }

      historyTimeline.innerHTML = data.history.map((h) => `
        <li class="list-group-item d-flex justify-content-between align-items-start py-3">
          <div class="ms-2 me-auto">
            <div class="fw-bold">
              <span class="badge bg-primary me-2">${escapeHtml(h.action)}</span>
              <span class="text-muted small">by ${escapeHtml(h.performed_by)}</span>
            </div>
            <div class="mt-1 small text-dark">${escapeHtml(h.description || 'No additional details')}</div>
          </div>
          <span class="badge bg-light text-muted border">${escapeHtml(h.action_time)}</span>
        </li>
      `).join("");
    }
  } catch (e) {
    if (historyTimeline) historyTimeline.innerHTML = '<div class="text-danger py-2">Error loading history.</div>';
  }
}

