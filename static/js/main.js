/**
 * QueueFlow - Master Frontend Utilities
 * SocketIO connection, Web Audio chime synthesis, toasts, and UI helpers
 */

// Initialize Socket.IO with fallback safety
let socket = null;
try {
  if (typeof io !== "undefined") {
    socket = io();
    socket.on("connect", () => {
      console.log("[QueueFlow] Connected to real-time WebSocket server.");
      updateSocketStatusBadge(true);
    });
    socket.on("disconnect", () => {
      console.warn("[QueueFlow] Disconnected from WebSocket server. Relying on fallback polling.");
      updateSocketStatusBadge(false);
    });
  }
} catch (err) {
  console.warn("[QueueFlow] SocketIO initialization failed, using polling fallback:", err);
}

function updateSocketStatusBadge(connected) {
  const badge = document.getElementById("socket-status-badge");
  if (!badge) return;
  if (connected) {
    badge.className = "badge bg-success";
    badge.innerHTML = '<i class="bi bi-broadcast"></i> Live';
  } else {
    badge.className = "badge bg-secondary";
    badge.innerHTML = '<i class="bi bi-arrow-repeat"></i> Polling';
  }
}

// ----------------------------------------------------
// Web Audio API Synthesizer (No MP3 files needed!)
// Synthesizes a realistic 3-tone airport/hospital counter chime
// ----------------------------------------------------
let audioCtx = null;
let audioEnabled = false;

function initAudioContext() {
  if (!audioCtx) {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (AudioContext) {
      audioCtx = new AudioContext();
    }
  }
  if (audioCtx && audioCtx.state === "suspended") {
    audioCtx.resume();
  }
  audioEnabled = true;
}

function playCounterChime() {
  try {
    initAudioContext();
    if (!audioCtx) return;

    // Harmonic sequence: F5 (698Hz) -> A5 (880Hz) -> C6 (1046Hz)
    const tones = [
      { freq: 698.46, time: 0.0, dur: 0.4 },
      { freq: 880.00, time: 0.15, dur: 0.4 },
      { freq: 1046.50, time: 0.30, dur: 0.8 }
    ];

    const now = audioCtx.currentTime;

    tones.forEach((tone) => {
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();

      osc.type = "sine";
      osc.frequency.setValueAtTime(tone.freq, now + tone.time);

      gain.gain.setValueAtTime(0, now + tone.time);
      gain.gain.linearRampToValueAtTime(0.25, now + tone.time + 0.03);
      gain.gain.exponentialRampToValueAtTime(0.001, now + tone.time + tone.dur);

      osc.connect(gain);
      gain.connect(audioCtx.destination);

      osc.start(now + tone.time);
      osc.stop(now + tone.time + tone.dur);
    });
  } catch (e) {
    console.warn("Audio chime error:", e);
  }
}

// ----------------------------------------------------
// Voice Announcement using Web Speech API
// ----------------------------------------------------
function speakAnnouncement(text) {
  if (!("speechSynthesis" in window)) return;
  try {
    window.speechSynthesis.cancel(); // Cancel any ongoing speech
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.95;
    utterance.pitch = 1.05;
    utterance.lang = "en-US";
    window.speechSynthesis.speak(utterance);
  } catch (e) {
    console.warn("Speech synthesis error:", e);
  }
}

// ----------------------------------------------------
// Interactive Toast Notification
// ----------------------------------------------------
function showToast(message, type = "info") {
  let toastContainer = document.getElementById("toast-container");
  if (!toastContainer) {
    toastContainer = document.createElement("div");
    toastContainer.id = "toast-container";
    toastContainer.className = "toast-container position-fixed bottom-0 end-0 p-3";
    toastContainer.style.zIndex = "9999";
    document.body.appendChild(toastContainer);
  }

  const bgClass = {
    success: "bg-success text-white",
    danger: "bg-danger text-white",
    warning: "bg-warning text-dark",
    info: "bg-primary text-white"
  }[type] || "bg-dark text-white";

  const toastId = "toast_" + Date.now();
  const toastEl = document.createElement("div");
  toastEl.className = `toast align-items-center ${bgClass} border-0 shadow-lg`;
  toastEl.id = toastId;
  toastEl.setAttribute("role", "alert");
  toastEl.setAttribute("aria-live", "assertive");
  toastEl.setAttribute("aria-atomic", "true");

  toastEl.innerHTML = `
    <div class="d-flex">
      <div class="toast-body fw-medium">
        <i class="bi bi-info-circle me-1"></i> ${message}
      </div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
    </div>
  `;

  toastContainer.appendChild(toastEl);
  if (typeof bootstrap !== "undefined" && bootstrap.Toast) {
    const bsToast = new bootstrap.Toast(toastEl, { delay: 4000 });
    bsToast.show();
    toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
  } else {
    setTimeout(() => toastEl.remove(), 4000);
  }
}

// Helper to escape HTML safely
function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

