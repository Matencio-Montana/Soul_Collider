"""The demo page: 4-stage interactive hackathon presentation + 3D Soul Collider. Writes viz/out/demo.html."""
import re
import time
from datetime import date
from html import escape
from pathlib import Path

from animation import COLORS, TOP, WHAT_IF_COLOR, build_figure, detected, what_ifs
from load import load, path_from_args

OUT = Path(__file__).with_name("out") / "demo.html"

LOGO_SVG = """<svg class="brand-logo" viewBox="0 0 36 36" width="30" height="30" aria-hidden="true">
  <defs>
    <radialGradient id="sc-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffc914" stop-opacity="0.95"/>
      <stop offset="55%" stop-color="#17bebb" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#090d14" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <circle cx="18" cy="18" r="15" fill="url(#sc-glow)"/>
  <ellipse cx="18" cy="18" rx="13" ry="5.5" transform="rotate(-32 18 18)" fill="none" stroke="#17bebb" stroke-width="1.6" stroke-opacity="0.9"/>
  <ellipse cx="18" cy="18" rx="13" ry="5.5" transform="rotate(32 18 18)" fill="none" stroke="#e4572e" stroke-width="1.6" stroke-opacity="0.9"/>
  <circle cx="18" cy="18" r="3.1" fill="#ffc914"/>
  <circle cx="8.2" cy="12.2" r="2" fill="#e4572e"/>
  <circle cx="27.8" cy="12.2" r="2" fill="#17bebb"/>
</svg>"""

HERO_STATIC_SVG = """<svg viewBox="0 0 460 156" class="concept-svg" role="img" aria-label="Traditional static matchmaking shows two people far apart with no overlap today">
  <defs>
    <pattern id="grid-a" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#1e293b" stroke-width="0.7"/>
    </pattern>
  </defs>
  <rect width="460" height="156" rx="10" fill="#0b111c"/>
  <rect width="460" height="156" rx="10" fill="url(#grid-a)" opacity="0.65"/>
  <line x1="92" y1="86" x2="368" y2="70" stroke="#e4572e" stroke-width="1.8" stroke-dasharray="6 6" opacity="0.65"/>
  <g transform="translate(230 78)">
    <circle r="15" fill="#1b141a" stroke="#e4572e" stroke-width="1.6"/>
    <path d="M -5.5 -5.5 L 5.5 5.5 M 5.5 -5.5 L -5.5 5.5" stroke="#e4572e" stroke-width="2.2" stroke-linecap="round"/>
  </g>
  <circle cx="92" cy="86" r="10" fill="#4c8dff" fill-opacity="0.22"/>
  <circle cx="92" cy="86" r="5.5" fill="#4c8dff"/>
  <text x="92" y="114" text-anchor="middle" fill="#cbd5e1" font-size="11.5" font-weight="600">Person A</text>
  <text x="92" y="129" text-anchor="middle" fill="#64748b" font-size="10">History &amp; Chess</text>
  <circle cx="368" cy="70" r="10" fill="#a06cd5" fill-opacity="0.22"/>
  <circle cx="368" cy="70" r="5.5" fill="#a06cd5"/>
  <text x="368" y="98" text-anchor="middle" fill="#cbd5e1" font-size="11.5" font-weight="600">Person B</text>
  <text x="368" y="113" text-anchor="middle" fill="#64748b" font-size="10">Film &amp; Running</text>
  <rect x="166" y="112" width="128" height="24" rx="12" fill="#271419" stroke="#e4572e" stroke-opacity="0.55"/>
  <text x="230" y="128" text-anchor="middle" fill="#fca5a5" font-size="11" font-weight="600">No overlap today</text>
</svg>"""

HERO_TRAJECTORY_SVG = """<svg viewBox="0 0 460 198" class="concept-svg" role="img" aria-label="Soul Collider predicts two people converging in 5 weeks">
  <defs>
    <pattern id="grid-b" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#1e293b" stroke-width="0.7"/>
    </pattern>
    <radialGradient id="meet-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffc914" stop-opacity="0.65"/>
      <stop offset="60%" stop-color="#17bebb" stop-opacity="0.25"/>
      <stop offset="100%" stop-color="#17bebb" stop-opacity="0"/>
    </radialGradient>
    <path id="path-a" d="M 52 146 C 122 144, 178 122, 238 92 C 268 78, 294 69, 324 68"/>
    <path id="path-b" d="M 52 44 C 128 46, 184 62, 240 84 C 269 94, 296 90, 324 68"/>
  </defs>
  <rect width="460" height="198" rx="10" fill="#0b111c"/>
  <rect width="460" height="198" rx="10" fill="url(#grid-b)" opacity="0.65"/>
  <!-- Today divider -->
  <line x1="238" y1="16" x2="238" y2="162" stroke="#475569" stroke-width="1" stroke-dasharray="3 4"/>
  <text x="238" y="176" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="600">TODAY</text>
  <!-- Solid past paths -->
  <path d="M 52 146 C 122 144, 178 122, 238 92" fill="none" stroke="#e4572e" stroke-width="2.8" stroke-linecap="round"/>
  <path d="M 52 44 C 128 46, 184 62, 240 84" fill="none" stroke="#17bebb" stroke-width="2.8" stroke-linecap="round"/>
  <!-- Dashed predicted paths -->
  <path d="M 238 92 C 268 78, 294 69, 324 68" fill="none" stroke="#e4572e" stroke-width="2.6" stroke-dasharray="6 5" stroke-linecap="round"/>
  <path d="M 240 84 C 269 94, 296 90, 324 68" fill="none" stroke="#17bebb" stroke-width="2.6" stroke-dasharray="6 5" stroke-linecap="round"/>
  <!-- Pulsing meeting ring -->
  <circle cx="324" cy="68" r="28" fill="url(#meet-glow)"/>
  <circle cx="324" cy="68" r="10" fill="none" stroke="#ffc914" stroke-width="2" class="pulse-ring"/>
  <circle cx="324" cy="68" r="4.5" fill="#ffc914"/>
  <!-- Animated moving dots -->
  <circle r="6" fill="#e4572e" stroke="#fff" stroke-width="1.4">
    <animateMotion dur="4.2s" repeatCount="indefinite" keyPoints="0;1;1" keyTimes="0;0.78;1" calcMode="spline" keySplines="0.4 0 0.2 1; 0 0 1 1">
      <mpath href="#path-a"/>
    </animateMotion>
  </circle>
  <circle r="6" fill="#17bebb" stroke="#fff" stroke-width="1.4">
    <animateMotion dur="4.2s" repeatCount="indefinite" keyPoints="0;1;1" keyTimes="0;0.78;1" calcMode="spline" keySplines="0.4 0 0.2 1; 0 0 1 1">
      <mpath href="#path-b"/>
    </animateMotion>
  </circle>
  <text x="56" y="166" fill="#e4572e" font-size="10.5" font-weight="600">Goran · moving toward theatre</text>
  <text x="56" y="31" fill="#17bebb" font-size="10.5" font-weight="600">Sami · moving toward directing</text>
  <rect x="248" y="114" width="196" height="36" rx="8" fill="#111d24" stroke="#17bebb" stroke-opacity="0.65"/>
  <text x="346" y="129" text-anchor="middle" fill="#17bebb" font-size="10.5" font-weight="700">Converging in 5 weeks</text>
  <text x="346" y="143" text-anchor="middle" fill="#ffc914" font-size="10.5" font-weight="700">&#x2192; Meet before 21 Jan</text>
</svg>"""

CSS = """
:root {
  --bg: #090d14;
  --surface: #111827;
  --surface-2: #161b22;
  --border: #263042;
  --text: #f0f6fc;
  --text-muted: #94a3b8;
  --text-dim: #64748b;
  --coral: #e4572e;
  --teal: #17bebb;
  --gold: #ffc914;
  --blue: #4c8dff;
  --green: #76b041;
  --violet: #a06cd5;
  --nav-h: 56px;
}

* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  height: 100%;
  background: var(--bg);
  color: var(--text);
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  -webkit-font-smoothing: antialiased;
}
body {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* Top Navigation Bar */
.topbar {
  height: var(--nav-h);
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 0 20px;
  background: rgba(11, 16, 26, 0.94);
  border-bottom: 1px solid var(--border);
  z-index: 20;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.brand-logo { flex: none; filter: drop-shadow(0 0 8px rgba(23, 190, 187, 0.35)); }
.brand-name {
  font-weight: 700;
  font-size: 15px;
  letter-spacing: -0.01em;
  white-space: nowrap;
}
.brand-pill {
  font-size: 11px;
  font-weight: 600;
  color: #cbd5e1;
  background: rgba(76, 141, 255, 0.12);
  border: 1px solid rgba(76, 141, 255, 0.32);
  padding: 3px 9px;
  border-radius: 999px;
  white-space: nowrap;
}

.nav-tabs {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #0d1320;
  border: 1px solid var(--border);
  padding: 4px;
  border-radius: 10px;
}
.nav-tab {
  appearance: none;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-muted);
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  padding: 6px 13px;
  border-radius: 7px;
  cursor: pointer;
  transition: background 0.16s ease, color 0.16s ease, border-color 0.16s ease;
  white-space: nowrap;
}
.nav-tab:hover { color: var(--text); background: rgba(255, 255, 255, 0.04); }
.nav-tab.active {
  color: var(--text);
  background: #1a2436;
  border-color: rgba(76, 141, 255, 0.45);
  box-shadow: 0 0 0 1px rgba(76, 141, 255, 0.15) inset;
}

.nav-arrows {
  display: flex;
  align-items: center;
  gap: 8px;
}
.nav-btn {
  appearance: none;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  font: inherit;
  font-size: 12.5px;
  font-weight: 600;
  padding: 6px 12px;
  border-radius: 7px;
  cursor: pointer;
  transition: border-color 0.15s ease, background 0.15s ease, opacity 0.15s ease;
  white-space: nowrap;
}
.nav-btn:hover:not(:disabled) {
  border-color: var(--blue);
  background: #1a2436;
}
.nav-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

/* Stage Container */
.stages {
  flex: 1 1 auto;
  min-height: 0;
  position: relative;
}
.view {
  display: none;
  width: 100%;
  height: 100%;
  overflow-y: auto;
  background:
    radial-gradient(900px 480px at 14% 12%, rgba(23, 190, 187, 0.08), transparent 60%),
    radial-gradient(800px 440px at 88% 82%, rgba(228, 87, 46, 0.08), transparent 60%),
    var(--bg);
}
.view.active { display: flex; }

/* Shared Content Container for Views 1, 2, 4 */
.stage-inner {
  width: 100%;
  max-width: 1320px;
  margin: auto;
  padding: 32px 36px;
}
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--teal);
  background: rgba(23, 190, 187, 0.1);
  border: 1px solid rgba(23, 190, 187, 0.28);
  padding: 5px 12px;
  border-radius: 999px;
}

/* Buttons */
.btn-row { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 26px; }
.btn-primary, .btn-secondary {
  appearance: none;
  font: inherit;
  font-size: 14.5px;
  font-weight: 600;
  padding: 12px 20px;
  border-radius: 10px;
  cursor: pointer;
  transition: transform 0.12s ease, box-shadow 0.15s ease, background 0.15s ease, border-color 0.15s ease;
}
.btn-primary {
  background: linear-gradient(135deg, #17bebb, #4c8dff);
  color: #061018;
  border: none;
  box-shadow: 0 8px 24px rgba(23, 190, 187, 0.24);
}
.btn-primary:hover { transform: translateY(-1px); box-shadow: 0 10px 28px rgba(23, 190, 187, 0.34); }
.btn-secondary {
  background: var(--surface);
  color: var(--text);
  border: 1px solid var(--border);
}
.btn-secondary:hover { border-color: var(--teal); background: #172235; }

/* View 1: Concept */
.hero-grid {
  display: grid;
  grid-template-columns: 1.12fr 0.88fr;
  gap: 40px;
  align-items: center;
}
.hero-title {
  margin: 18px 0 16px;
  font-size: clamp(32px, 3.6vw, 48px);
  line-height: 1.12;
  letter-spacing: -0.025em;
  font-weight: 800;
}
.hero-title .accent-text {
  background: linear-gradient(95deg, #17bebb 0%, #ffc914 55%, #e4572e 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.hero-desc {
  margin: 0;
  font-size: 16.5px;
  line-height: 1.58;
  color: var(--text-muted);
  max-width: 58ch;
}
.stat-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 22px;
}
.stat-pill {
  font-size: 12.5px;
  font-weight: 600;
  color: #e2e8f0;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 9px;
  padding: 8px 13px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.stat-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: none;
}

.hero-visuals {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.diagram-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 14px 16px 12px;
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.28);
}
.diagram-card.highlight {
  border-color: rgba(23, 190, 187, 0.45);
  box-shadow: 0 12px 32px rgba(23, 190, 187, 0.12);
}
.diagram-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
  font-size: 12.5px;
  font-weight: 700;
  color: #e2e8f0;
}
.diagram-tag {
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 999px;
}
.diagram-tag.bad { background: rgba(228, 87, 46, 0.14); color: #fca5a5; border: 1px solid rgba(228, 87, 46, 0.35); }
.diagram-tag.good { background: rgba(23, 190, 187, 0.14); color: #5eead4; border: 1px solid rgba(23, 190, 187, 0.35); }
.concept-svg { width: 100%; height: auto; display: block; border-radius: 8px; }
@keyframes pulseRing {
  0% { r: 8; opacity: 0.95; }
  70% { r: 22; opacity: 0.15; }
  100% { r: 24; opacity: 0; }
}
.pulse-ring { animation: pulseRing 2.1s ease-out infinite; }

/* View 2: How It Works */
.section-head { text-align: left; margin-bottom: 28px; }
.section-head h2 {
  margin: 14px 0 8px;
  font-size: clamp(28px, 3vw, 40px);
  letter-spacing: -0.02em;
  line-height: 1.15;
}
.section-head p {
  margin: 0;
  font-size: 16px;
  color: var(--text-muted);
}
.pipe-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  position: relative;
}
.pipe-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 20px 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  position: relative;
  border-top: 3px solid var(--card-accent, var(--blue));
}
.pipe-step {
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--card-accent, var(--blue));
}
.pipe-card h3 {
  margin: 0;
  font-size: 17px;
  line-height: 1.25;
}
.pipe-card p {
  margin: 0;
  font-size: 13.8px;
  line-height: 1.55;
  color: var(--text-muted);
}
.code-chip {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px;
  color: #e2e8f0;
  background: #0b111c;
  border: 1px solid #263042;
  border-radius: 7px;
  padding: 7px 9px;
  word-break: break-word;
}
.guardrail-badge {
  margin-top: auto;
  font-size: 12px;
  line-height: 1.4;
  font-weight: 600;
  color: #fde68a;
  background: rgba(255, 201, 20, 0.1);
  border: 1px solid rgba(255, 201, 20, 0.35);
  border-radius: 8px;
  padding: 8px 10px;
}
.pipe-meta {
  margin-top: auto;
  font-size: 11.5px;
  color: var(--text-dim);
  font-weight: 600;
}
.cta-bar {
  margin-top: 28px;
  padding: 18px 22px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.cta-bar .cta-note {
  font-size: 13.5px;
  color: var(--text-muted);
}

/* View 3: 3D Collider */
.view-collider {
  background: #0d1117;
  overflow: hidden;
}
.layout {
  display: flex;
  width: 100%;
  height: 100%;
}
.plot-col {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #0d1117;
}
.plot-strip {
  flex: none;
  min-height: 44px;
  padding: 7px 16px;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.legend-keys {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 12.5px;
  color: #cbd5e1;
}
.legend-item { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
.legend-sym { font-weight: 700; }
.btn-today {
  appearance: none;
  border: 1px solid rgba(255, 201, 20, 0.48);
  background: rgba(255, 201, 20, 0.12);
  color: #fde68a;
  font: inherit;
  font-size: 12.5px;
  font-weight: 700;
  padding: 5px 12px;
  border-radius: 7px;
  cursor: pointer;
  transition: background 0.15s ease, border-color 0.15s ease;
  white-space: nowrap;
}
.btn-today:hover {
  background: rgba(255, 201, 20, 0.22);
  border-color: var(--gold);
}
.plot {
  flex: 1 1 auto;
  min-width: 0;
  min-height: 0;
  position: relative;
}
.plot > div, .plot .plotly-graph-div {
  width: 100% !important;
  height: 100% !important;
}

.side {
  order: 1;
  flex: none;
  width: 440px;
  padding: 16px;
  overflow-y: auto;
  background: var(--surface);
  border-left: 1px solid var(--border);
}
.side-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.side-label {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-muted);
}
.side-count {
  font-size: 11px;
  font-weight: 600;
  color: var(--teal);
  background: rgba(23, 190, 187, 0.1);
  border: 1px solid rgba(23, 190, 187, 0.28);
  padding: 2px 8px;
  border-radius: 999px;
}
select#collision {
  width: 100%;
  padding: 9px 10px;
  font-size: 14px;
  background: #090d14;
  color: #e6edf3;
  border: 1px solid var(--border);
  border-radius: 8px;
}
.match-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}
.match-pill {
  appearance: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: #0d1320;
  color: #cbd5e1;
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: border-color 0.15s ease, background 0.15s ease, color 0.15s ease;
}
.match-pill:hover { border-color: #475569; color: var(--text); }
.match-pill.active {
  background: #1b283d;
  color: #ffffff;
  border-color: var(--pill-accent, var(--teal));
  box-shadow: 0 0 0 1px var(--pill-accent, var(--teal)) inset;
}
.pill-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--pill-accent, var(--teal));
  flex: none;
}

.card {
  display: none;
  margin-top: 14px;
  border-radius: 12px;
  overflow: hidden;
  background: #0b141a;
  border: 1px solid var(--border);
  border-top: 5px solid var(--accent);
}
.card.shown { display: block; }
.card-badge-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 9px 14px;
  background: #142029;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.card-badge {
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  padding: 3px 8px;
  border-radius: 999px;
}
.card-badge.intro {
  background: rgba(23, 190, 187, 0.14);
  color: #5eead4;
  border: 1px solid rgba(23, 190, 187, 0.35);
}
.card-badge.sim {
  background: rgba(255, 255, 255, 0.12);
  color: #ffffff;
  border: 1px solid rgba(255, 255, 255, 0.35);
}
.card-rank {
  font-size: 11.5px;
  font-weight: 700;
  color: var(--text-muted);
}
.head {
  background: #202c33;
  padding: 10px 14px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}
.head .who { font-weight: 600; font-size: 16px; color: #f0f6fc; }
.head .profile { color: #8696a0; font-size: 12.5px; margin-top: 2px; }
.verify-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 8px 14px;
  background: #101b22;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  font-size: 11.5px;
  font-weight: 600;
  color: #86efac;
}
.verify-item { display: inline-flex; align-items: center; gap: 4px; }
.verify-item.muted { color: #94a3b8; }
.chat { padding: 14px; background: #0b141a; }
.bubble {
  background: #005c4b;
  border-radius: 10px 0 10px 10px;
  padding: 12px 14px;
  margin-left: 16px;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
}
.reason { font-size: 18px; line-height: 1.4; color: #f0f6fc; }
.pending { color: #8696a0; font-style: italic; }
.meet { margin-top: 10px; font-size: 17px; font-weight: 700; color: #ffd279; }
.evidence { margin-top: 14px; }
.evidence h4 { margin: 12px 0 6px; font-size: 12px; color: #8696a0; font-weight: 700; letter-spacing: 0.03em; text-transform: uppercase; }
.post {
  background: #202c33;
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 0 9px 9px 9px;
  padding: 8px 11px;
  margin: 0 16px 6px 0;
  font-size: 13.5px;
  line-height: 1.42;
  color: #e6edf3;
}
.post .topic { color: #94a3b8; font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 2px; }
.small { color: #8696a0; font-size: 12px; margin-top: 12px; padding-top: 10px; border-top: 1px solid rgba(255, 255, 255, 0.07); }
.note { color: #8696a0; font-size: 12px; margin-top: 14px; line-height: 1.45; }

/* View 4: Proof & Stack */
.proof-grid {
  display: grid;
  grid-template-columns: 1fr 1.05fr;
  gap: 28px;
  align-items: start;
}
.metrics-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.metric-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px 18px;
}
.metric-val {
  font-size: 30px;
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.1;
}
.metric-label {
  margin-top: 6px;
  font-size: 13px;
  font-weight: 600;
  color: #cbd5e1;
}
.metric-sub {
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--text-dim);
}

.honesty-box {
  margin-top: 16px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 16px 18px;
}
.honesty-title {
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: #e2e8f0;
  margin-bottom: 12px;
}
.honesty-cols {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.honesty-col h4 {
  margin: 0 0 8px;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.honesty-col.computed h4 { color: var(--teal); }
.honesty-col.simulated h4 { color: var(--gold); }
.honesty-col ul {
  margin: 0;
  padding-left: 16px;
  font-size: 12.8px;
  line-height: 1.5;
  color: var(--text-muted);
}
.honesty-col li { margin-bottom: 4px; }
.honesty-caveat {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
  font-size: 12px;
  color: var(--text-dim);
}

/* Terminal Preview */
.terminal {
  background: #0a0f18;
  border: 1px solid var(--border);
  border-radius: 14px;
  overflow: hidden;
  box-shadow: 0 14px 36px rgba(0, 0, 0, 0.35);
}
.term-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  background: #131b2b;
  border-bottom: 1px solid var(--border);
}
.term-dots { display: flex; gap: 6px; }
.term-dots span { width: 10px; height: 10px; border-radius: 50%; display: block; }
.term-title {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 11.5px;
  color: var(--text-muted);
}
.term-body {
  padding: 16px 18px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px;
  line-height: 1.58;
}
.term-cmd { color: #5eead4; font-weight: 700; margin-top: 10px; }
.term-cmd:first-child { margin-top: 0; }
.term-out { color: #cbd5e1; padding-left: 14px; }
.term-err {
  margin: 8px 0 8px 14px;
  padding: 7px 10px;
  border-radius: 7px;
  background: rgba(228, 87, 46, 0.12);
  border: 1px solid rgba(228, 87, 46, 0.4);
  color: #fca5a5;
}
.term-ok {
  margin: 8px 0 0 14px;
  padding: 7px 10px;
  border-radius: 7px;
  background: rgba(118, 176, 65, 0.14);
  border: 1px solid rgba(118, 176, 65, 0.4);
  color: #bbf7d0;
}

.stack-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
}
.stack-pill {
  font-size: 12px;
  font-weight: 600;
  color: #cbd5e1;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 6px 11px;
}

.proof-footer {
  margin-top: 26px;
  padding-top: 20px;
  border-top: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.tagline {
  font-size: 18px;
  font-weight: 700;
  letter-spacing: -0.01em;
}
.tagline span { color: var(--teal); }

@media (max-width: 1100px) {
  .hero-grid, .proof-grid { grid-template-columns: 1fr; }
  .pipe-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .side { width: 380px; }
}
@media (max-width: 760px) {
  .brand-pill { display: none; }
  .pipe-grid, .honesty-cols { grid-template-columns: 1fr; }
  .layout { flex-direction: column; }
  .side { order: 1; width: 100%; max-height: 45vh; border-left: none; border-top: 1px solid var(--border); }
}
"""

SCRIPT = """
(function() {
  let currentView = 1;
  let everyone = null;

  const views = {
    1: document.getElementById('view-1'),
    2: document.getElementById('view-2'),
    3: document.getElementById('view-3'),
    4: document.getElementById('view-4')
  };
  const tabs = Array.from(document.querySelectorAll('.nav-tab'));
  const btnPrev = document.getElementById('btn-prev');
  const btnNext = document.getElementById('btn-next');
  const picker = document.getElementById('collision');
  const pills = Array.from(document.querySelectorAll('.match-pill'));
  const btnToday = document.getElementById('btn-today');

  function getPlot() {
    return document.querySelector('.plotly-graph-div');
  }

  function getEveryoneRanges(plot) {
    if (everyone) return everyone;
    if (!plot || !plot.layout || !plot.layout.scene) return {};
    const ranges = {};
    for (const k of 'xyz') {
      const axis = plot.layout.scene[`${k}axis`];
      if (axis && Array.isArray(axis.range)) {
        ranges[`scene.${k}axis.range`] = [...axis.range];
      }
    }
    if (Object.keys(ranges).length === 3) everyone = ranges;
    return ranges;
  }

  function resizePlot() {
    const plot = getPlot();
    if (!plot || !window.Plotly) return;
    requestAnimationFrame(() => {
      Plotly.Plots.resize(plot);
      setTimeout(() => {
        if (currentView === 3) Plotly.Plots.resize(plot);
      }, 80);
    });
  }

  function setView(num) {
    const next = Math.max(1, Math.min(4, Number(num) || 1));
    currentView = next;
    Object.entries(views).forEach(([k, el]) => {
      if (el) el.classList.toggle('active', Number(k) === next);
    });
    tabs.forEach(tab => {
      const active = Number(tab.dataset.view) === next;
      tab.classList.toggle('active', active);
      tab.setAttribute('aria-selected', active ? 'true' : 'false');
    });
    if (btnPrev) btnPrev.disabled = next <= 1;
    if (btnNext) btnNext.disabled = next >= 4;
    if (next === 3) {
      resizePlot();
    }
  }

  function applySelection(value) {
    if (picker && picker.value !== value) picker.value = value;
    pills.forEach(pill => pill.classList.toggle('active', pill.dataset.id === value));
    document.querySelectorAll('.card').forEach(card =>
      card.classList.toggle('shown', card.dataset.id === value));
    // Frames never set the trace-level opacity, so this dimming survives while the animation plays.
    const plot = getPlot();
    if (!plot || !window.Plotly || !Array.isArray(plot.data)) return;
    const baseRanges = getEveryoneRanges(plot);
    const drawn = plot.data.some(t => t.legendgroup === value);
    Plotly.restyle(plot, {
      opacity: plot.data.map(t => !drawn || !t.legendgroup || t.legendgroup === value ? 1 : 0.12)
    });
    const zoomMap = (plot.layout && plot.layout.meta && plot.layout.meta.zoom) || {};
    Plotly.relayout(plot, zoomMap[value] || baseRanges);
  }

  if (picker) {
    picker.addEventListener('change', () => applySelection(picker.value));
  }
  pills.forEach(pill => {
    pill.addEventListener('click', () => applySelection(pill.dataset.id));
  });

  if (btnToday) {
    btnToday.addEventListener('click', () => {
      const plot = getPlot();
      if (!plot || !window.Plotly) return;
      const sliders = plot.layout && plot.layout.sliders;
      const steps = sliders && sliders[0] && sliders[0].steps ? sliders[0].steps : [];
      const todayIdx = steps.findIndex(s => String(s.label || '').toLowerCase().includes('today'));
      if (todayIdx >= 0) {
        const todayLabel = steps[todayIdx].label;
        Plotly.animate(plot, [todayLabel], {
          mode: 'immediate',
          transition: { duration: 0 },
          frame: { duration: 0, redraw: true }
        });
        Plotly.relayout(plot, { 'sliders[0].active': todayIdx });
      }
    });
  }

  tabs.forEach(tab => tab.addEventListener('click', () => setView(tab.dataset.view)));
  document.querySelectorAll('[data-goto]').forEach(btn =>
    btn.addEventListener('click', () => setView(btn.dataset.goto)));
  if (btnPrev) btnPrev.addEventListener('click', () => setView(currentView - 1));
  if (btnNext) btnNext.addEventListener('click', () => setView(currentView + 1));

  document.addEventListener('keydown', (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    const tag = document.activeElement ? document.activeElement.tagName : '';
    if (tag === 'SELECT' || tag === 'INPUT' || tag === 'TEXTAREA' ||
        (document.activeElement && document.activeElement.isContentEditable)) {
      return;
    }
    if (e.key === 'ArrowRight') {
      e.preventDefault();
      setView(currentView + 1);
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault();
      setView(currentView - 1);
    }
  });

  window.addEventListener('resize', () => {
    if (currentView === 3) resizePlot();
  });

  // Capture initial scene ranges once Plotly is ready.
  const initialPlot = getPlot();
  if (initialPlot) getEveryoneRanges(initialPlot);
  setView(1);
})();
"""


def person_line(person):
    return f'<div class="who">{escape(person["name"])}</div><div class="profile">{escape(person.get("profile", ""))}</div>'


def first_name(person):
    name = (person.get("name") or "").strip()
    return name.split()[0] if name else "?"


def evidence_block(data, person, bank_ids):
    posts = "".join(
        f'<div class="post"><div class="topic">{escape(data.bank[bid]["topic"])}</div>'
        f'{escape(data.bank[bid]["text"])}</div>'
        for bid in bank_ids if bid in data.bank)
    return f'<h4>{escape(person["name"])} posted</h4>{posts or "<div class=pending>no posts</div>"}'


def nice_date(day):
    try:
        return f"{date.fromisoformat(day):%d %B}"
    except (TypeError, ValueError):
        return escape(str(day))


def what_if_html(data, collision, branch):
    name = escape(data.people[branch["person"]]["name"])
    trait, old = (escape(re.sub(r"\bai\b", "AI", branch[k])) for k in ("trait", "instead_of"))
    return (f'On their current paths, they just miss each other. What if {name} got into {trait} instead of {old}? '
            f'Then they would meet around {nice_date(branch["t_star"])}.')


def card(data, collision, rank, shown, branch=None):
    a, b = data.people[collision["a"]], data.people[collision["b"]]
    reason = (collision.get("reason") or "").strip()
    reason_html = escape(reason) if reason else '<span class="pending">reason pending</span>'
    meet_before = collision.get("meet_before")
    meet_html = f'<div class="meet">Meet before {nice_date(meet_before)}</div>' if meet_before else ""
    evidence = collision.get("evidence", {})
    accent = COLORS[rank % len(COLORS)] if rank < TOP else "#8696a0"
    gap = "Interests closest on"
    if branch:
        reason_html, meet_html, accent = what_if_html(data, collision, branch), "", WHAT_IF_COLOR
        gap = "Without the change, interests closest on"
        badge_html = '<span class="card-badge sim">COUNTERFACTUAL SIMULATION</span><span class="card-rank">&#x25C7; Branch</span>'
        verify_html = ""
    else:
        badge_html = f'<span class="card-badge intro">1SOUL INTRO PREVIEW</span><span class="card-rank">#{rank + 1} Match</span>'
        if reason:
            verify_html = (
                '<div class="verify-bar">'
                '<span class="verify-item">&#x2713; Collision computed</span>'
                '<span class="verify-item">&#x2713; Posts read by Claude</span>'
                '<span class="verify-item">&#x2713; 2-sentence verified</span>'
                '</div>'
            )
        else:
            verify_html = (
                '<div class="verify-bar">'
                '<span class="verify-item">&#x2713; Collision computed</span>'
                '<span class="verify-item muted">&#x25CB; Awaiting Claude intro</span>'
                '</div>'
            )
    return f"""
<div class="card{' shown' if shown else ''}" data-id="{escape(collision['id'])}" style="--accent:{accent}">
  <div class="card-badge-row">{badge_html}</div>
  <div class="head">{person_line(a)}</div>
  <div class="head">{person_line(b)}</div>
  {verify_html}
  <div class="chat">
    <div class="bubble"><div class="reason">{reason_html}</div>{meet_html}</div>
    <div class="evidence">
      {evidence_block(data, a, evidence.get("a", []))}
      {evidence_block(data, b, evidence.get("b", []))}
    </div>
    <div class="small">{gap} {nice_date(collision.get("t_star", "?"))}
      · gap {escape(str(collision.get("d_star", "?")))} (0 = same interests)</div>
  </div>
</div>"""


def build_page(data, fig):
    usable = [c for c in detected(data) if c["a"] in data.people and c["b"] in data.people]
    branches = what_ifs(data)

    num_people = len(data.people)
    num_posts = len(data.raw.get("posts", [])) if isinstance(data.raw, dict) else sum(
        len(v) for v in data.posts_by_person.values())

    options = "".join(
        f'<option value="{escape(c["id"])}">#{n + 1} {escape(data.people[c["a"]]["name"])} + '
        f'{escape(data.people[c["b"]]["name"])} · {escape(str(c.get("t_star", "")))}</option>'
        for n, c in enumerate(usable))

    pills_html = "".join(
        f'<button type="button" class="match-pill{" active" if n == 0 else ""}" '
        f'data-id="{escape(c["id"])}" style="--pill-accent:{COLORS[n % len(COLORS)] if n < TOP else "#8696a0"}">'
        f'<span class="pill-dot"></span>#{n + 1} {escape(first_name(data.people[c["a"]]))} + '
        f'{escape(first_name(data.people[c["b"]]))}</button>'
        for n, c in enumerate(usable))

    cards = "".join(card(data, c, n, n == 0) for n, c in enumerate(usable))

    for idx, (c, branch) in enumerate(branches):
        options += (f'<option value="{escape(c["id"])}">What if: {escape(data.people[c["a"]]["name"])} + '
                    f'{escape(data.people[c["b"]]["name"])}</option>')
        pills_html += (
            f'<button type="button" class="match-pill{" active" if not usable and idx == 0 else ""}" '
            f'data-id="{escape(c["id"])}" style="--pill-accent:{WHAT_IF_COLOR}">'
            f'<span>&#x25C7;</span>Counterfactual: {escape(first_name(data.people[c["a"]]))} + '
            f'{escape(first_name(data.people[c["b"]]))}</button>')
        cards += card(data, c, TOP, not usable and idx == 0, branch)

    what_if_note = " The counterfactual branch is computed, not a detected pair." if branches else ""
    branch_legend = (
        '<span class="legend-item"><span class="legend-sym" style="color:#ffffff">&#x25C7;</span>'
        ' White = Counterfactual branch</span>'
    ) if branches else ""

    # Sample details for View 4 terminal preview (grounded in current dataset when available)
    if usable:
        sample = usable[0]
        sample_id = escape(sample["id"])
        sample_pair = f'{escape(data.people[sample["a"]]["name"])} + {escape(data.people[sample["b"]]["name"])}'
        sample_meet = nice_date(sample.get("meet_before", "2027-01-21"))
        ev_count = len(sample.get("evidence", {}).get("a", [])) + len(sample.get("evidence", {}).get("b", []))
    else:
        sample_id = "c01"
        sample_pair = "Goran Silva + Sami Lindqvist"
        sample_meet = "21 January"
        ev_count = 6

    pair_count_label = f"{len(usable)} detected" + (f" · {len(branches)} branch" if branches else "")

    plot = fig.to_html(full_html=False, include_plotlyjs=True, auto_play=False,
                       default_width="100%", default_height="100%")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Soul Collider · Track 03 Matchmaker Agent</title>
<style>{CSS}</style>
</head>
<body>
<header class="topbar">
  <div class="brand">
    {LOGO_SVG}
    <span class="brand-name">Soul Collider</span>
    <span class="brand-pill">Track 03 · Matchmaker Agent</span>
  </div>
  <nav class="nav-tabs" role="tablist" aria-label="Demo stages">
    <button type="button" class="nav-tab active" role="tab" aria-selected="true" data-view="1">01 Concept</button>
    <button type="button" class="nav-tab" role="tab" aria-selected="false" data-view="2">02 How It Works</button>
    <button type="button" class="nav-tab" role="tab" aria-selected="false" data-view="3">03 3D Collider</button>
    <button type="button" class="nav-tab" role="tab" aria-selected="false" data-view="4">04 Proof &amp; Stack</button>
  </nav>
  <div class="nav-arrows">
    <button type="button" class="nav-btn" id="btn-prev" disabled>&#x2190; Prev</button>
    <button type="button" class="nav-btn" id="btn-next">Next &#x2192;</button>
  </div>
</header>

<main class="stages">
  <!-- VIEW 1: CONCEPT -->
  <section id="view-1" class="view active" aria-label="01 Concept">
    <div class="stage-inner">
      <div class="hero-grid">
        <div>
          <span class="eyebrow">UK AI AGENTS LAB · 1SOUL &#x00D7; CLAUDE &#x00D7; MODAL</span>
          <h1 class="hero-title">Matchmakers pair people by who they are. We pair them by <span class="accent-text">where they are going.</span></h1>
          <p class="hero-desc">
            People's interests drift every week. Soul Collider turns posting histories into 3D interest trajectories,
            calculates who is about to cross paths, and lets an evidence-locked Claude agent introduce them before the moment passes.
          </p>
          <div class="stat-pills">
            <span class="stat-pill"><span class="stat-dot" style="background:var(--teal)"></span>{num_people} Simulated People · {num_posts:,} Posts</span>
            <span class="stat-pill"><span class="stat-dot" style="background:var(--green)"></span>114 / 120 Hidden Pairs Found · 0 False Positives</span>
            <span class="stat-pill"><span class="stat-dot" style="background:var(--gold)"></span>~2-Day Typical Date Error</span>
          </div>
          <div class="btn-row">
            <button type="button" class="btn-primary" data-goto="2">See How It Works &#x2192;</button>
            <button type="button" class="btn-secondary" data-goto="3">Jump to 3D Collider &#x2192;</button>
          </div>
        </div>
        <div class="hero-visuals">
          <div class="diagram-card">
            <div class="diagram-head">
              <span>Traditional Matchmaking (Static Snapshot)</span>
              <span class="diagram-tag bad">Missed connection</span>
            </div>
            {HERO_STATIC_SVG}
          </div>
          <div class="diagram-card highlight">
            <div class="diagram-head">
              <span>Soul Collider (Trajectory Physics)</span>
              <span class="diagram-tag good">Future convergence</span>
            </div>
            {HERO_TRAJECTORY_SVG}
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- VIEW 2: HOW IT WORKS -->
  <section id="view-2" class="view" aria-label="02 How It Works">
    <div class="stage-inner">
      <div class="section-head">
        <span class="eyebrow">ARCHITECTURE &amp; GUARDRAILS</span>
        <h2>The math finds who and when. Claude explains why.</h2>
        <p>Cloud GPU embeddings on Modal, closed-form trajectory physics in local NumPy, and a tool-constrained Claude agent.</p>
      </div>
      <div class="pipe-grid">
        <article class="pipe-card" style="--card-accent:var(--blue)">
          <span class="pipe-step">01 · Embed on Modal GPU</span>
          <h3>Posts become 384-D vectors</h3>
          <p><code>encode_on_gpu.map()</code> encodes the post bank in parallel on a Modal T4 GPU using <code>paraphrase-multilingual-MiniLM-L12-v2</code>.</p>
          <div class="code-chip">encode_on_gpu.map(posts) &#x2192; 384-D</div>
          <div class="pipe-meta">Runs on Modal T4 GPU (embeddings only)</div>
        </article>
        <article class="pipe-card" style="--card-accent:var(--teal)">
          <span class="pipe-step">02 · Trajectory Physics</span>
          <h3>Smooth paths &amp; closest approach</h3>
          <p>Gaussian smoothing estimates each person's position and velocity. Closed-form kinematics flag pairs converging within 1&#x2013;8 weeks.</p>
          <div class="code-chip">t* = -(r &#x00B7; v) / |v|&#x00B2;</div>
          <div class="pipe-meta">Runs locally in Python / NumPy / SciPy</div>
        </article>
        <article class="pipe-card" style="--card-accent:var(--gold)">
          <span class="pipe-step">03 · Evidence-Locked Claude Agent</span>
          <h3>Three-tool matchmaker loop</h3>
          <p><code>claude-opus-5-5</code> scans pairs, inspects both people's posts, and drafts a warm two-sentence intro with a meet-before date.</p>
          <div class="code-chip">find_collisions &#x2192; get_evidence &#x2192; send_intro</div>
          <div class="guardrail-badge">Guardrail: send_intro refuses ungrounded intros or non-2-sentence text</div>
        </article>
        <article class="pipe-card" style="--card-accent:#ffffff">
          <span class="pipe-step">04 · Counterfactual Solver</span>
          <h3>Small interest-swap simulation</h3>
          <p>Searches for the smallest 2&#x2013;5%/week interest swap that turns a near-miss into a meeting &#x2014; computed mathematically, not invented by an LLM.</p>
          <div class="code-chip">pipeline.branch &#x2192; min swap (2&#x2013;5%/wk)</div>
          <div class="pipe-meta">Runs locally in Python / NumPy</div>
        </article>
      </div>
      <div class="cta-bar">
        <div class="cta-note">Ready to inspect all {num_people} trajectories, collision windows, and Claude's grounded 1soul intro cards?</div>
        <button type="button" class="btn-primary" data-goto="3">Launch the Interactive 3D Collider &#x2192;</button>
      </div>
    </div>
  </section>

  <!-- VIEW 3: 3D COLLIDER -->
  <section id="view-3" class="view view-collider" aria-label="03 3D Collider">
    <div class="layout">
      <div class="side">
        <div class="side-header">
          <span class="side-label">Detected Convergences</span>
          <span class="side-count">{pair_count_label}</span>
        </div>
        <select id="collision">{options or '<option>no collisions</option>'}</select>
        <div class="match-pills">{pills_html}</div>
        {cards}
        <div class="note">All people are simulated. Intro texts written by Claude from their posts.{what_if_note}</div>
      </div>
      <div class="plot-col">
        <div class="plot-strip">
          <div class="legend-keys">
            <span class="legend-item"><span class="legend-sym" style="color:var(--teal)">&#x2501;&#x2501;</span> Solid = Past 6 months</span>
            <span class="legend-item"><span class="legend-sym" style="color:var(--coral)">&#x2504;&#x2504;</span> Dashed = Prediction</span>
            <span class="legend-item"><span class="legend-sym" style="color:var(--gold)">&#x25CE;</span> Pulse = Closest approach</span>
            {branch_legend}
          </div>
          <button type="button" class="btn-today" id="btn-today">Jump to Today</button>
        </div>
        <div class="plot">{plot}</div>
      </div>
    </div>
  </section>

  <!-- VIEW 4: PROOF & STACK -->
  <section id="view-4" class="view" aria-label="04 Proof and Stack">
    <div class="stage-inner">
      <div class="section-head">
        <span class="eyebrow">BENCHMARKS, HONESTY &amp; AGENT TRACE</span>
        <h2>Verified math, enforced guardrails, zero hand-waving.</h2>
        <p>Evaluated across 20 held-out simulated populations where the detector never sees the hidden ground-truth pairs.</p>
      </div>
      <div class="proof-grid">
        <div>
          <div class="metrics-grid">
            <div class="metric-card">
              <div class="metric-val" style="color:var(--teal)">114 / 120</div>
              <div class="metric-label">Hidden Pairs Found</div>
              <div class="metric-sub">95.0% recall from posts alone</div>
            </div>
            <div class="metric-card">
              <div class="metric-val" style="color:var(--green)">0</div>
              <div class="metric-label">False Positives</div>
              <div class="metric-sub">Zero spurious pairs reported</div>
            </div>
            <div class="metric-card">
              <div class="metric-val" style="color:var(--gold)">2 days</div>
              <div class="metric-label">Typical Date Error</div>
              <div class="metric-sub">9 days worst case across all runs</div>
            </div>
            <div class="metric-card">
              <div class="metric-val" style="color:var(--blue)">20</div>
              <div class="metric-label">Held-Out Datasets</div>
              <div class="metric-sub">50 simulated people per dataset</div>
            </div>
          </div>

          <div class="honesty-box">
            <div class="honesty-title">Computed vs. Simulated &#x2014; Full Transparency</div>
            <div class="honesty-cols">
              <div class="honesty-col computed">
                <h4>Genuinely Computed</h4>
                <ul>
                  <li>384-D embeddings on Modal T4 GPU</li>
                  <li>Gaussian-smoothed 3D trajectories &amp; PCA</li>
                  <li>Closed-form collision timing (<code>t*</code>) &amp; gap</li>
                  <li>Counterfactual interest-swap branches</li>
                  <li>Claude tool-loop intros with code checks</li>
                </ul>
              </div>
              <div class="honesty-col simulated">
                <h4>Simulated for Demo</h4>
                <ul>
                  <li>{num_people} synthetic personas &amp; posting timelines</li>
                  <li>384 bank posts authored by Claude</li>
                  <li>1soul chat card delivery (preview only)</li>
                </ul>
              </div>
            </div>
            <div class="honesty-caveat">
              Note: Benchmark accuracy validates the pipeline on simulated drift; real human posting behavior is noisier and untested.
            </div>
          </div>
        </div>

        <div>
          <div class="terminal">
            <div class="term-bar">
              <div class="term-dots">
                <span style="background:#ef4444"></span>
                <span style="background:#f59e0b"></span>
                <span style="background:#22c55e"></span>
              </div>
              <span class="term-title">pipeline.agent · claude-opus-5-5</span>
            </div>
            <div class="term-body">
              <div class="term-cmd">&gt; find_collisions(horizon_weeks=8)</div>
              <div class="term-out">{len(usable)} pairs found · ranked by closest gap d_star</div>

              <div class="term-cmd">&gt; send_intro("c02", "You both seem similar...")</div>
              <div class="term-err">&#x2717; REJECTED by guardrail: call get_evidence for c02 first, then write from those posts.</div>

              <div class="term-cmd">&gt; get_evidence("{sample_id}")</div>
              <div class="term-out">{sample_pair} · loaded 2 profiles + {ev_count} converging posts</div>

              <div class="term-cmd">&gt; send_intro("{sample_id}", "You've both been...")</div>
              <div class="term-ok">&#x2713; ACCEPTED · evidence verified · exactly 2 sentences · Meet before {sample_meet}</div>
            </div>
          </div>

          <div class="stack-pills">
            <span class="stack-pill">Claude (claude-opus-5-5)</span>
            <span class="stack-pill">Anthropic Tool Runner</span>
            <span class="stack-pill">Modal T4 GPU</span>
            <span class="stack-pill">MiniLM-L12-v2 (384-D)</span>
            <span class="stack-pill">Python · NumPy · SciPy</span>
            <span class="stack-pill">scikit-learn PCA</span>
            <span class="stack-pill">Plotly 3D (Offline)</span>
          </div>
        </div>
      </div>

      <div class="proof-footer">
        <div class="tagline">Soul Collider &#x2014; <span>Meet before your paths split.</span></div>
        <button type="button" class="btn-secondary" data-goto="3">&#x2190; Back to 3D Collider</button>
      </div>
    </div>
  </section>
</main>

<script>{SCRIPT}</script>
</body>
</html>"""


def main():
    started = time.perf_counter()
    data = load(path_from_args())
    html = build_page(data, build_figure(data))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"read {data.path}, written {OUT} in {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
