/**
 * QueueFlow - Public Token Display Screen (TV / Kiosk)
 * High contrast, large typography, audio chime synthesis, speech announcement & live sync
 */

let soundEnabled = false;
let displayPollTimer = null;
let lastServingToken = null;

document.addEventListener("DOMContentLoaded", () => {
  // 1. Live Clock
  updateLiveClock();
  setInterval(updateLiveClock, 1000);

  // 2. Sound Toggle & Auto-unlock audio context on user interaction
  const soundBtn = document.getElementById("btn-toggle-sound");
  const audioBanner = document.getElementById("audio-permission-banner");
  const fullscreenBtn = document.getElementById("btn-toggle-fullscreen");

  const enableAudio = () => {
    initAudioContext();
    soundEnabled = true;
    if (soundBtn) {
      soundBtn.innerHTML = '<i class="bi bi-volume-up-fill me-1"></i> Sound: ON';
      soundBtn.className = "btn btn-sm btn-outline-success";
    }
    if (audioBanner) {
      audioBanner.classList.add("d-none");
    }
  };

  if (soundBtn) {
    soundBtn.addEventListener("click", () => {
      if (!soundEnabled) {
        enableAudio();
        playCounterChime();
        showToast("Audio announcements enabled.", "success");
      } else {
        soundEnabled = false;
        soundBtn.innerHTML = '<i class="bi bi-volume-mute-fill me-1"></i> Sound: OFF';
        soundBtn.className = "btn btn-sm btn-outline-secondary";
        showToast("Audio muted.", "info");
      }
    });
  }

  // Dismiss banner and enable audio on first click anywhere
  document.body.addEventListener("click", () => {
    if (!soundEnabled) enableAudio();
  }, { once: true });

  // 3. Fullscreen Toggle
  if (fullscreenBtn) {
    fullscreenBtn.addEventListener("click", () => {
      if (!document.fullscreenElement) {
        document.documentElement.requestFullscreen().catch((err) => {
          console.warn("Fullscreen request error:", err);
        });
        fullscreenBtn.innerHTML = '<i class="bi bi-fullscreen-exit me-1"></i> Exit Fullscreen';
      } else {
        if (document.exitFullscreen) document.exitFullscreen();
        fullscreenBtn.innerHTML = '<i class="bi bi-arrows-fullscreen me-1"></i> Fullscreen';
      }
    });
  }

  // 4. Initial fetch and periodic polling fallback
  fetchPublicDisplayData();
  displayPollTimer = setInterval(fetchPublicDisplayData, 4000);

  // 5. Real-time WebSocket Listeners
  if (typeof socket !== "undefined" && socket) {
    socket.on("token_called", (data) => {
      console.log("[Display] Token called event:", data);
      handleTokenCallEvent(data);
      fetchPublicDisplayData();
    });

    socket.on("queue_updated", () => {
      fetchPublicDisplayData();
    });

    socket.on("queue_reset", () => {
      fetchPublicDisplayData();
      showToast("Queue session has been reset by administrator.", "warning");
    });
  }
});

/**
 * Updates live time and date
 */
function updateLiveClock() {
  const timeEl = document.getElementById("display-live-clock");
  const dateEl = document.getElementById("display-live-date");
  const now = new Date();

  if (timeEl) {
    timeEl.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true });
  }
  if (dateEl) {
    dateEl.textContent = now.toLocaleDateString([], { weekday: 'long', month: 'short', day: 'numeric', year: 'numeric' });
  }
}

/**
 * Handles Token Called alert: sound chime, voice announcement, visual flash
 */
function handleTokenCallEvent(data) {
  const tokenNumber = data.token_number;
  const counterName = data.counter_name || "Counter 1";

  // Flash highlight animation on hero card
  const heroCard = document.getElementById("display-hero-card");
  if (heroCard) {
    heroCard.classList.remove("token-flash-animation");
    void heroCard.offsetWidth; // Trigger reflow
    heroCard.classList.add("token-flash-animation");
  }

  if (soundEnabled) {
    playCounterChime();
    setTimeout(() => {
      // Voice synthesis announcement
      // Speak numbers with slight spaces for clarity (e.g., "Q 0 0 1")
      const formattedToken = tokenNumber.split("").join(" ");
      speakAnnouncement(`Token number ${formattedToken}, please proceed to ${counterName}`);
    }, 450);
  }
}

/**
 * Fetches latest display screen state from REST API
 */
async function fetchPublicDisplayData() {
  try {
    const res = await fetch("/api/queue/public-display");
    const json = await res.json();
    if (json.success && json.data) {
      updateDisplayUI(json.data);
    }
  } catch (err) {
    console.warn("[Display] Poll error:", err);
  }
}

/**
 * Updates all DOM elements with the newest state
 */
function updateDisplayUI(data) {
  // Hero Current Serving Token
  const heroTokenEl = document.getElementById("hero-token-number");
  const heroCounterEl = document.getElementById("hero-counter-name");
  const heroCategoryEl = document.getElementById("hero-category-name");

  if (data.current_serving) {
    const curr = data.current_serving;
    if (heroTokenEl) heroTokenEl.textContent = curr.token_number;
    if (heroCounterEl) heroCounterEl.textContent = curr.counter_name || "Counter 1";
    if (heroCategoryEl) heroCategoryEl.textContent = curr.category_name || "General Service";

    // Detect if newly changed via polling
    if (lastServingToken && lastServingToken !== curr.token_number) {
      handleTokenCallEvent({
        token_number: curr.token_number,
        counter_name: curr.counter_name
      });
    }
    lastServingToken = curr.token_number;
  } else {
    if (heroTokenEl) heroTokenEl.textContent = "—";
    if (heroCounterEl) heroCounterEl.textContent = "All Counters Idle";
    if (heroCategoryEl) heroCategoryEl.textContent = "Waiting for next customer...";
  }

  // Next Token
  const nextTokenEl = document.getElementById("stat-next-token");
  if (nextTokenEl) {
    nextTokenEl.textContent = data.next_token ? data.next_token.token_number : "None";
  }

  // Waiting Count
  const waitingEl = document.getElementById("stat-waiting-count");
  if (waitingEl) {
    waitingEl.textContent = data.waiting_count || 0;
  }

  // Estimated Wait
  const waitEl = document.getElementById("stat-estimated-wait");
  if (waitEl) {
    waitEl.textContent = data.estimated_wait_time ? `${data.estimated_wait_time}m` : "0m";
  }

  // Recently Completed List
  const recentListEl = document.getElementById("recent-completed-list");
  if (recentListEl) {
    if (data.recently_completed && data.recently_completed.length > 0) {
      recentListEl.innerHTML = data.recently_completed.map((t) => `
        <div class="display-recent-item">
          <div>
            <span class="fw-bold fs-5 text-white">${escapeHtml(t.token_number)}</span>
            <small class="text-secondary ms-2">${escapeHtml(t.category_name)}</small>
          </div>
          <span class="badge bg-success-subtle text-success border border-success-subtle">
            <i class="bi bi-check2 me-1"></i> Completed
          </span>
        </div>
      `).join("");
    } else {
      recentListEl.innerHTML = `
        <div class="text-secondary text-center py-3">
          <i class="bi bi-clock-history fs-4 d-block mb-1"></i>
          No completed tokens yet today.
        </div>
      `;
    }
  }

  // Counters Grid
  const countersGridEl = document.getElementById("counters-status-grid");
  if (countersGridEl && data.counters) {
    countersGridEl.innerHTML = data.counters.map((c) => {
      const isIdle = c.current_token === "Idle";
      return `
        <div class="col-md-4 col-sm-6 mb-3">
          <div class="card bg-dark border-secondary p-3 h-100">
            <div class="d-flex justify-content-between align-items-center mb-1">
              <span class="fw-bold text-info">${escapeHtml(c.counter_name)}</span>
              <span class="badge ${isIdle ? 'bg-secondary' : 'bg-primary'}">${escapeHtml(c.current_token)}</span>
            </div>
            <small class="text-secondary">${escapeHtml(c.category_name)}</small>
          </div>
        </div>
      `;
    }).join("");
  }
}

