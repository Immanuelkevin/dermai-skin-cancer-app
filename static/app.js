/* ============ DermAI Frontend Logic ============ */

"use strict";

// ─── DOM REFS ───────────────────────────────────────────────────────────────
const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const browseBtn = document.getElementById("browseBtn");
const dropContent = document.getElementById("dropContent");
const previewContainer = document.getElementById("previewContainer");
const previewImg = document.getElementById("previewImg");
const removeBtn = document.getElementById("removeBtn");
const analyzeBtn = document.getElementById("analyzeBtn");
const analyzeBtnText = document.getElementById("analyzeBtnText");
const ageInput = document.getElementById("ageInput");
const skinToneSelect = document.getElementById("skinToneSelect");
const regionInput = document.getElementById("regionInput");

// Results
const emptyState = document.getElementById("emptyState");
const loadingState = document.getElementById("loadingState");
const resultsContent = document.getElementById("resultsContent");
const errorState = document.getElementById("errorState");
const errorMsg = document.getElementById("errorMsg");

// Navbar / misc
const hamburger = document.getElementById("hamburger");
const navLinks = document.getElementById("navLinks");
const emergencyBtn = document.getElementById("emergencyBtn");
const emergencyModal = document.getElementById("emergencyModal");
const modalClose = document.getElementById("modalClose");
const printReportBtn = document.getElementById("printReportBtn");
const newAnalysisBtn = document.getElementById("newAnalysisBtn");
const retryBtn = document.getElementById("retryBtn");
const findSpecialistBtn = document.getElementById("findSpecialistBtn");

// ─── STATE ──────────────────────────────────────────────────────────────────
let selectedFile = null;

// ─── NAVBAR ─────────────────────────────────────────────────────────────────
hamburger.addEventListener("click", () => {
  navLinks.classList.toggle("open");
});

// Active nav link on scroll
const sections = document.querySelectorAll("section[id]");
window.addEventListener("scroll", () => {
  const scrollY = window.scrollY + 100;
  sections.forEach(sec => {
    const top = sec.offsetTop, h = sec.offsetHeight;
    const link = document.querySelector(`.nav-link[href="#${sec.id}"]`);
    if (link) {
      if (scrollY >= top && scrollY < top + h) {
        document.querySelectorAll(".nav-link").forEach(l => l.classList.remove("active"));
        link.classList.add("active");
      }
    }
  });

  // Navbar shadow on scroll
  const navbar = document.getElementById("navbar");
  navbar.style.boxShadow = window.scrollY > 20
    ? "0 4px 24px rgba(0,0,0,0.4)" : "none";
});

// ─── EMERGENCY MODAL ────────────────────────────────────────────────────────
emergencyBtn.addEventListener("click", () => {
  emergencyModal.style.display = "flex";
  document.body.style.overflow = "hidden";
});
modalClose.addEventListener("click", closeModal);
emergencyModal.addEventListener("click", e => {
  if (e.target === emergencyModal) closeModal();
});
function closeModal() {
  emergencyModal.style.display = "none";
  document.body.style.overflow = "";
}
document.addEventListener("keydown", e => {
  if (e.key === "Escape") closeModal();
});

// ─── IMAGE UPLOAD ───────────────────────────────────────────────────────────
browseBtn.addEventListener("click", (e) => {
  e.stopPropagation();   // prevent bubbling up to dropZone click handler
  fileInput.click();
});
dropZone.addEventListener("click", e => {
  // Only open dialog if clicking the zone background or drop-content, NOT the browse button
  if (e.target === dropZone || (e.target.closest(".drop-content") && !e.target.closest("#browseBtn"))) {
    fileInput.click();
  }
});

fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) handleFile(fileInput.files[0]);
});

// Drag & Drop
dropZone.addEventListener("dragover", e => {
  e.preventDefault();
  dropZone.classList.add("drag-over");
});
dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("drag-over");
});
dropZone.addEventListener("drop", e => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  const file = e.dataTransfer.files[0];
  if (file && file.type.startsWith("image/")) handleFile(file);
  else showTemporaryMessage("Please drop an image file.", "warning");
});

function handleFile(file) {
  if (file.size > 10 * 1024 * 1024) {
    showTemporaryMessage("Image must be under 10MB.", "error");
    return;
  }
  selectedFile = file;
  const reader = new FileReader();
  reader.onload = e => {
    previewImg.src = e.target.result;
    dropContent.style.display = "none";
    previewContainer.style.display = "block";
    analyzeBtn.disabled = false;
    analyzeBtn.style.opacity = "1";
  };
  reader.readAsDataURL(file);
}

removeBtn.addEventListener("click", e => {
  e.stopPropagation();
  resetUpload();
});

function resetUpload() {
  selectedFile = null;
  fileInput.value = "";
  previewImg.src = "";
  previewContainer.style.display = "none";
  dropContent.style.display = "flex";
  dropContent.style.flexDirection = "column";
  dropContent.style.alignItems = "center";
  analyzeBtn.disabled = true;
}

// ─── ANALYZE ────────────────────────────────────────────────────────────────
analyzeBtn.addEventListener("click", runAnalysis);
retryBtn.addEventListener("click", () => {
  showState("empty");
});

async function runAnalysis() {
  if (!selectedFile) return;

  showState("loading");
  await animateLoadingSteps();

  try {
    const formData = new FormData();
    formData.append("file", selectedFile);
    if (ageInput.value) formData.append("age", ageInput.value);
    if (skinToneSelect.value) formData.append("skin_tone", skinToneSelect.value);
    if (regionInput.value) formData.append("region", regionInput.value);

    const res = await fetch("/api/analyze", { method: "POST", body: formData });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Server error (${res.status})`);
    }
    const data = await res.json();
    renderResults(data);
    showState("results");
    document.getElementById("resultsPanel").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    console.error("Analysis error:", err);
    errorMsg.textContent = err.message || "An unexpected error occurred. Please try again.";
    showState("error");
  }
}

// ─── LOADING ANIMATION ──────────────────────────────────────────────────────
async function animateLoadingSteps() {
  const steps = ["ls1", "ls2", "ls3", "ls4"];
  const delays = [600, 1200, 1000, 800];
  for (let i = 0; i < steps.length; i++) {
    await sleep(delays[i]);
    const el = document.getElementById(steps[i]);
    el.classList.add("active");
    if (i > 0) document.getElementById(steps[i - 1]).classList.replace("active", "done");
  }
  await sleep(600);
  document.getElementById("ls4").classList.replace("active", "done");
}
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// ─── RENDER RESULTS ─────────────────────────────────────────────────────────
function renderResults(data) {
  const { ml_prediction, risk, analysis } = data;

  /* --- Detected Badge --- */
  const badge = document.getElementById("detectedBadge");
  badge.className = "detected-badge " + risk.color;
  document.getElementById("badgeIcon").textContent =
    risk.color === "red" ? "⚠️" : risk.color === "orange" ? "🟠" : "✅";
  document.getElementById("badgeCondition").textContent = ml_prediction.condition;
  document.getElementById("badgeConfidence").textContent = ml_prediction.confidence + "%";

  /* --- Risk Pill --- */
  const riskPill = document.getElementById("riskPill");
  riskPill.className = "risk-pill " + risk.color;
  document.getElementById("riskIcon").textContent = risk.icon;
  document.getElementById("riskLevelText").textContent = risk.level + " Risk";

  /* --- Predictions Bar --- */
  const pb = document.getElementById("predictionsBar");
  pb.innerHTML = "<strong style='font-size:0.75rem;color:var(--text-muted);display:block;margin-bottom:0.5rem'>TOP PREDICTIONS</strong>";
  const top5 = (ml_prediction.all_predictions || []).slice(0, 5);
  top5.forEach(pred => {
    const div = document.createElement("div");
    div.className = "pred-item";
    div.innerHTML = `
      <span class="pred-name">${pred.condition}</span>
      <div class="pred-bar-wrap">
        <div class="pred-bar-fill" style="width:${pred.probability}%"></div>
      </div>
      <span class="pred-val">${pred.probability}%</span>
    `;
    pb.appendChild(div);
  });

  /* --- Analysis Summary --- */
  document.getElementById("summaryText").textContent = analysis.summary || "—";

  /* --- Risk Interpretation + Meter --- */
  document.getElementById("riskInterpText").textContent = analysis.risk_interpretation || "—";
  const meterPos = risk.level === "Low" ? "10%" : risk.level === "Moderate" ? "47%" : "82%";
  document.getElementById("riskMeterFill").style.left = meterPos;

  /* --- Visual Patterns --- */
  const pl = document.getElementById("patternsList");
  pl.innerHTML = "";
  (analysis.visual_patterns || []).forEach(item => {
    const li = document.createElement("li");
    li.textContent = item;
    pl.appendChild(li);
  });

  /* --- Prevention Tips --- */
  const tl = document.getElementById("tipsList");
  tl.innerHTML = "";
  (analysis.prevention_tips || []).forEach(tip => {
    const li = document.createElement("li");
    li.textContent = tip;
    tl.appendChild(li);
  });

  /* --- Doctor Card --- */
  document.getElementById("doctorText").textContent =
    analysis.when_to_see_doctor || "Please consult a certified dermatologist for proper diagnosis.";

  /* --- Disclaimer --- */
  document.getElementById("disclaimerText").textContent =
    analysis.disclaimer || "This tool does not replace professional medical advice.";
}

// ─── STATE MANAGEMENT ───────────────────────────────────────────────────────
function showState(state) {
  emptyState.style.display = state === "empty" ? "flex" : "none";
  loadingState.style.display = state === "loading" ? "flex" : "none";
  resultsContent.style.display = state === "results" ? "flex" : "none";
  errorState.style.display = state === "error" ? "flex" : "none";

  if (state === "loading") {
    // Reset loading steps
    ["ls1", "ls2", "ls3", "ls4"].forEach(id => {
      const el = document.getElementById(id);
      el.classList.remove("active", "done");
    });
  }
}

// ─── ACTIONS ────────────────────────────────────────────────────────────────
newAnalysisBtn.addEventListener("click", () => {
  resetUpload();
  showState("empty");
  document.getElementById("uploadPanel").scrollIntoView({ behavior: "smooth" });
});

printReportBtn.addEventListener("click", () => window.print());

findSpecialistBtn.addEventListener("click", () => {
  const region = regionInput.value || "dermatologist near me";
  const url = `https://www.google.com/search?q=dermatologist+${encodeURIComponent(region)}`;
  window.open(url, "_blank");
});

// ─── FAQ ACCORDION ──────────────────────────────────────────────────────────
document.querySelectorAll(".faq-question").forEach(btn => {
  btn.addEventListener("click", () => {
    const item = btn.closest(".faq-item");
    const answer = item.querySelector(".faq-answer");
    const isOpen = item.classList.contains("open");

    // Close all
    document.querySelectorAll(".faq-item").forEach(i => {
      i.classList.remove("open");
      i.querySelector(".faq-answer").classList.remove("open");
      i.querySelector(".faq-question").setAttribute("aria-expanded", "false");
    });

    // Open clicked if it was closed
    if (!isOpen) {
      item.classList.add("open");
      answer.classList.add("open");
      btn.setAttribute("aria-expanded", "true");
    }
  });
});

// ─── SMOOTH NAV LINKS ───────────────────────────────────────────────────────
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener("click", e => {
    const target = document.querySelector(a.getAttribute("href"));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: "smooth" });
      navLinks.classList.remove("open");
    }
  });
});

// ─── TEMP MESSAGE (toast) ───────────────────────────────────────────────────
function showTemporaryMessage(msg, type = "info") {
  const toast = document.createElement("div");
  toast.textContent = msg;
  Object.assign(toast.style, {
    position: "fixed", bottom: "2rem", left: "50%",
    transform: "translateX(-50%)",
    padding: "0.75rem 1.5rem",
    background: type === "error" ? "rgba(239,68,68,0.9)" : "rgba(16,185,129,0.9)",
    color: "white", borderRadius: "50px",
    fontWeight: "600", fontSize: "0.875rem",
    zIndex: "9999", boxShadow: "0 8px 24px rgba(0,0,0,0.4)",
    transition: "opacity 0.3s ease",
  });
  document.body.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = "0";
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

// ─── INTERSECTION OBSERVER (Animations) ─────────────────────────────────────
const observer = new IntersectionObserver(entries => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      entry.target.style.opacity = "1";
      entry.target.style.transform = "translateY(0)";
    }
  });
}, { threshold: 0.1 });

document.querySelectorAll(".step-card, .tone-card, .faq-item, .result-card").forEach(el => {
  el.style.opacity = "0";
  el.style.transform = "translateY(20px)";
  el.style.transition = "opacity 0.5s ease, transform 0.5s ease";
  observer.observe(el);
});

// ─── HEALTH CHECK ───────────────────────────────────────────────────────────
fetch("/api/health").then(r => r.json()).then(d => {
  if (!d.gemini_configured) {
    console.info("ℹ️ Gemini API key not configured — using fallback analysis mode.");
    const note = document.createElement("div");
    note.style.cssText = "position:fixed;top:80px;right:1.5rem;background:rgba(245,158,11,0.15);border:1px solid rgba(245,158,11,0.3);color:#F59E0B;padding:0.5rem 1rem;border-radius:50px;font-size:0.75rem;font-weight:600;z-index:500;";
    note.textContent = "⚡ Demo Mode — AI analysis uses built-in fallback";
    document.body.appendChild(note);
    setTimeout(() => note.style.opacity = "0", 6000);
    setTimeout(() => note.remove(), 6500);
  }
}).catch(() => { });

console.log("%c🔬 DermAI Initialized", "color:#4FC3F7;font-weight:bold;font-size:14px");
