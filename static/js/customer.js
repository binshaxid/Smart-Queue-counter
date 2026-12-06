/**
 * QueueFlow - Customer Portal Scripts
 * Token generation, live status tracking, position & wait time calculation
 */

let activeTokenNumber = null;
let trackingInterval = null;

document.addEventListener("DOMContentLoaded", () => {
  const tokenForm = document.getElementById("token-generation-form");
  const lookupForm = document.getElementById("token-lookup-form");
  const printBtn = document.getElementById("btn-print-token");
  const refreshBtn = document.getElementById("btn-refresh-token");

  // Check if an active token was saved in sessionStorage
  const savedToken = sessionStorage.getItem("queueflow_active_token");
  if (savedToken) {
    trackToken(savedToken, false);
  }

  // Handle Token Generation Form Submit
  if (tokenForm) {
    tokenForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const nameInput = document.getElementById("customer_name");
      const categorySelect = document.querySelector('input[name="category_id"]:checked');
      const phoneInput = document.getElementById("customer_phone");
      const submitBtn = document.getElementById("btn-generate-token");

      if (!nameInput || !nameInput.value.trim()) {
        showToast("Please enter your name.", "warning");
        if (nameInput) nameInput.focus();
        return;
      }

      if (!categorySelect) {
        showToast("Please select a service category.", "warning");
        return;
      }

      // UI Loading state
      const originalText = submitBtn.innerHTML;
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Generating Token...';

      try {
        const response = await fetch("/api/customer/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name: nameInput.value.trim(),
            category_id: categorySelect.value,
            phone: phoneInput ? phoneInput.value.trim() : ""
          })
        });

        const data = await response.json();
        if (data.success) {
          showToast(data.message, "success");
          activeTokenNumber = data.token.token_number;
          sessionStorage.setItem("queueflow_active_token", activeTokenNumber);
          renderTokenCard(data.token);
          startLiveTracking(activeTokenNumber);
          // Scroll smoothly to token card
          const cardEl = document.getElementById("token-card-wrapper");
          if (cardEl) {
            cardEl.scrollIntoView({ behavior: "smooth" });
          }
        } else {
          showToast(data.message || "Failed to generate token.", "danger");
        }
      } catch (err) {
        console.error("Token generation error:", err);
        showToast("Network error. Please check backend connection.", "danger");
      } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
      }
    });
  }

  // Handle Manual Token Lookup Form
  if (lookupForm) {
    lookupForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const lookupInput = document.getElementById("lookup_token_number");
      if (!lookupInput || !lookupInput.value.trim()) {
        showToast("Please enter a token number (e.g. Q001).", "warning");
        return;
      }
      trackToken(lookupInput.value.trim().toUpperCase(), true);
    });
  }

  // Print button
  if (printBtn) {
    printBtn.addEventListener("click", () => {
      window.print();
    });
  }

  // Manual Refresh button
  if (refreshBtn) {
    refreshBtn.addEventListener("click", () => {
      if (activeTokenNumber) {
        trackToken(activeTokenNumber, true);
      }
    });
  }

  // WebSocket event listeners for live updates
  if (typeof socket !== "undefined" && socket) {
    socket.on("queue_updated", (data) => {
      if (activeTokenNumber) {
        trackToken(activeTokenNumber, false);
      }
    });

    socket.on("token_called", (data) => {
      if (activeTokenNumber && data.token_number === activeTokenNumber) {
        playCounterChime();
        speakAnnouncement(`Token ${activeTokenNumber}, please proceed to ${data.counter_name}`);
        showToast(`🔔 It's your turn! Please proceed to ${data.counter_name}.`, "success");
        trackToken(activeTokenNumber, false);
      }
    });
  }
});

/**
 * Tracks and refreshes token status via API
 */
async function trackToken(tokenNumber, notify = false) {
  try {
    const res = await fetch(`/api/customer/status/${encodeURIComponent(tokenNumber)}`);
    const data = await res.json();
    if (data.success) {
      activeTokenNumber = tokenNumber;
      sessionStorage.setItem("queueflow_active_token", tokenNumber);
      renderTokenCard(data.token, data.current_serving, data.next_token, data.current_serving_counter);
      if (notify) showToast(`Token ${tokenNumber} refreshed.`, "info");
      startLiveTracking(tokenNumber);
    } else {
      if (notify) showToast(data.message || "Token not found.", "warning");
    }
  } catch (err) {
    console.warn("Failed to track token:", err);
  }
}

/**
 * Periodically polls status as fallback
 */
function startLiveTracking(tokenNumber) {
  if (trackingInterval) clearInterval(trackingInterval);
  trackingInterval = setInterval(() => {
    trackToken(tokenNumber, false);
  }, 5000); // Poll every 5s if socket isn't active
}

/**
 * Renders the interactive Digital Token Card
 */
function renderTokenCard(token, currentServing = "None", nextToken = "None", currentServingCounter = "") {
  const cardWrapper = document.getElementById("token-card-wrapper");
  if (!cardWrapper) return;

  cardWrapper.classList.remove("d-none");

  // Elements
  const elNumber = document.getElementById("card-token-number");
  const elName = document.getElementById("card-customer-name");
  const elCategory = document.getElementById("card-category-name");
  const elTime = document.getElementById("card-issue-time");
  const elStatus = document.getElementById("card-status-badge");
  const elPosition = document.getElementById("card-position-val");
  const elWait = document.getElementById("card-wait-val");
  const elServing = document.getElementById("card-serving-val");
  const elNext = document.getElementById("card-next-val");
  const elCounter = document.getElementById("card-assigned-counter");
  const elBanner = document.getElementById("card-notification-banner");

  if (elNumber) elNumber.textContent = token.token_number;
  if (elName) elName.textContent = token.customer_name;
  if (elCategory) elCategory.textContent = token.category_name;
  if (elTime) elTime.textContent = token.created_time || token.created_at;

  // Status mapping
  const statusClasses = {
    waiting: "badge-waiting",
    serving: "badge-serving",
    completed: "badge-completed",
    skipped: "badge-skipped",
    cancelled: "badge-cancelled"
  };

  const statusLabels = {
    waiting: "Waiting in Queue",
    serving: "Now Serving!",
    completed: "Service Completed",
    skipped: "Skipped",
    cancelled: "Cancelled"
  };

  if (elStatus) {
    elStatus.className = `badge-status ${statusClasses[token.status] || "badge-waiting"}`;
    elStatus.textContent = statusLabels[token.status] || token.status.toUpperCase();
  }

  // Position and Wait Time
  if (elPosition) {
    if (token.status === "waiting") {
      elPosition.textContent = token.position ? `#${token.position}` : "Next in line";
    } else if (token.status === "serving") {
      elPosition.textContent = "Your Turn Now!";
    } else {
      elPosition.textContent = "—";
    }
  }

  if (elWait) {
    if (token.status === "waiting") {
      elWait.textContent = `~${token.estimated_wait_time || 3} mins`;
    } else {
      elWait.textContent = "0 mins";
    }
  }

  if (elServing) elServing.textContent = currentServing || "None";
  if (elNext) elNext.textContent = nextToken || "None";
  if (elCounter) elCounter.textContent = token.counter_name || "Assigned when called";

  // Notification Banner
  if (elBanner) {
    if (token.status === "serving") {
      elBanner.className = "alert alert-success d-flex align-items-center mb-3 shadow-sm";
      elBanner.innerHTML = `
        <i class="bi bi-megaphone-fill fs-3 me-3 text-success"></i>
        <div>
          <h5 class="alert-heading mb-1 fw-bold">Now Serving Your Token!</h5>
          <p class="mb-0">Please proceed to <strong>${escapeHtml(token.counter_name || "Counter 1")}</strong> immediately.</p>
        </div>
      `;
      elBanner.classList.remove("d-none");
    } else if (token.status === "completed") {
      elBanner.className = "alert alert-info d-flex align-items-center mb-3 shadow-sm";
      elBanner.innerHTML = `
        <i class="bi bi-check-circle-fill fs-3 me-3 text-info"></i>
        <div>
          <h5 class="alert-heading mb-1 fw-bold">Service Completed</h5>
          <p class="mb-0">Thank you for visiting. Have a great day ahead!</p>
        </div>
      `;
      elBanner.classList.remove("d-none");
    } else {
      elBanner.classList.add("d-none");
    }
  }
}

