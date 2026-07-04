"""Spider — Gwen's mascot and visual identity system.

Inspired by OpenClaw's lobster mascot, Gwen has a spider.
The spider represents Gwen's nature: weaver of solutions, 
patient architect, always spinning the next thread.

Dark mode = Miles Morales (black/red, angular, graffiti energy)
Light mode = Gwen Stacy (white/pink, elegant, punk-rock spirit)

This module provides the SVG mascots, animation states,
and helper functions for rendering across the dashboard.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional


class SpiderMood(Enum):
    """Spider emotional states."""
    DEFAULT = "default"
    THINKING = "thinking"
    HAPPY = "happy"
    BUSY = "busy"
    SASSY = "sassy"


MOOD_TAGLINES: dict[SpiderMood, str] = {
    SpiderMood.DEFAULT: "🕷️  Gwen, at your service.",
    SpiderMood.THINKING: "🕷️  Spinning threads...",
    SpiderMood.HAPPY: "🕸️  Another one woven.",
    SpiderMood.BUSY: "🕷️  Eight hands on deck.",
    SpiderMood.SASSY: "🕸️  Watch me weave.",
}


# ── Miles Morales Spider (Dark Mode) ──────────────────────────────────────────

MILES_SPIDER_SVG = """<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg" class="spider-mascot spider-miles">
  <!-- Web background — angular, graffiti-style -->
  <g class="web" opacity="0.12">
    <line x1="60" y1="60" x2="60" y2="5" stroke="var(--accent)" stroke-width="0.6"/>
    <line x1="60" y1="60" x2="115" y2="60" stroke="var(--accent)" stroke-width="0.6"/>
    <line x1="60" y1="60" x2="115" y2="5" stroke="var(--accent)" stroke-width="0.6"/>
    <line x1="60" y1="60" x2="5" y2="60" stroke="var(--accent)" stroke-width="0.6"/>
    <line x1="60" y1="60" x2="60" y2="115" stroke="var(--accent)" stroke-width="0.6"/>
    <line x1="60" y1="60" x2="5" y2="5" stroke="var(--accent)" stroke-width="0.6"/>
    <line x1="60" y1="60" x2="5" y2="115" stroke="var(--accent)" stroke-width="0.6"/>
    <line x1="60" y1="60" x2="115" y2="115" stroke="var(--accent)" stroke-width="0.6"/>
    <circle cx="60" cy="60" r="25" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
    <circle cx="60" cy="60" r="40" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
  </g>
  <!-- Angular, aggressive body — Miles energy -->
  <path d="M48 60 Q55 50 60 48 Q65 50 72 60 L74 72 Q68 82 60 86 Q52 82 46 72 Z" fill="var(--accent)" opacity="0.9"/>
  <ellipse cx="60" cy="94" rx="16" ry="12" fill="var(--accent)" opacity="0.65"/>
  <circle cx="60" cy="50" r="11" fill="var(--accent)" opacity="0.9"/>
  <!-- Eyes — compact, focused -->
  <g class="spider-eyes">
    <ellipse cx="54" cy="48" rx="3.5" ry="4" fill="#fff"/>
    <ellipse cx="66" cy="48" rx="3.5" ry="4" fill="#fff"/>
    <ellipse cx="54" cy="48" rx="1.8" ry="2.5" fill="#0e1015"/>
    <ellipse cx="66" cy="48" rx="1.8" ry="2.5" fill="#0e1015"/>
  </g>
  <!-- Legs — sharp, angled -->
  <g class="spider-legs" stroke="var(--accent)" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <polyline points="70,64 88,48 100,28"/>
    <polyline points="73,70 92,62 108,52"/>
    <polyline points="73,78 90,82 104,90"/>
    <polyline points="70,84 86,96 96,108"/>
    <polyline points="50,64 32,48 20,28"/>
    <polyline points="47,70 28,62 12,52"/>
    <polyline points="47,78 30,82 16,90"/>
    <polyline points="50,84 34,96 24,108"/>
  </g>
  <!-- Graffiti-style accent mark -->
  <path class="spider-graffiti" d="M38 38 L35 35 L42 36" fill="none" stroke="var(--accent)" stroke-width="1.5" opacity="0.3" stroke-linecap="round"/>
</svg>"""


# ── Gwen Stacy Spider (Light Mode) ───────────────────────────────────────────

GWEN_SPIDER_SVG = """<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg" class="spider-mascot spider-gwen">
  <!-- Web background — softer, elegant curves -->
  <g class="web" opacity="0.10">
    <path d="M60 60 Q90 30 115 5" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
    <path d="M60 60 Q90 60 115 60" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
    <path d="M60 60 Q90 90 115 115" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
    <path d="M60 60 Q30 30 5 5" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
    <path d="M60 60 Q30 60 5 60" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
    <path d="M60 60 Q30 90 5 115" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
    <path d="M60 5 Q60 30 60 60" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
    <path d="M60 60 Q60 90 60 115" fill="none" stroke="var(--accent)" stroke-width="0.4"/>
    <circle cx="60" cy="60" r="28" fill="none" stroke="var(--accent)" stroke-width="0.3"/>
    <circle cx="60" cy="60" r="42" fill="none" stroke="var(--accent)" stroke-width="0.3"/>
  </g>
  <!-- Sleek, elegant body — Gwen energy -->
  <ellipse cx="60" cy="72" rx="13" ry="17" fill="var(--accent)" opacity="0.85"/>
  <ellipse cx="60" cy="90" rx="17" ry="11" fill="var(--accent)" opacity="0.6"/>
  <circle cx="60" cy="56" r="10" fill="var(--accent)" opacity="0.85"/>
  <!-- Eyes — expressive, wider -->
  <g class="spider-eyes">
    <ellipse cx="54" cy="54" rx="3.5" ry="3.5" fill="#fff"/>
    <ellipse cx="66" cy="54" rx="3.5" ry="3.5" fill="#fff"/>
    <circle cx="54" cy="54" r="1.8" fill="#0e1015"/>
    <circle cx="66" cy="54" r="1.8" fill="#0e1015"/>
  </g>
  <!-- Legs — curved, elegant -->
  <g class="spider-legs" stroke="var(--accent)" stroke-width="1.4" fill="none" stroke-linecap="round">
    <path d="M70 68 Q92 52 108 32"/>
    <path d="M72 74 Q96 68 112 58"/>
    <path d="M72 80 Q96 84 110 92"/>
    <path d="M70 86 Q92 98 102 110"/>
    <path d="M50 68 Q28 52 12 32"/>
    <path d="M48 74 Q24 68 8 58"/>
    <path d="M48 80 Q24 84 10 92"/>
    <path d="M50 86 Q28 98 18 110"/>
  </g>
  <!-- Smile — subtle, knowing -->
  <path class="spider-smile" d="M55 60 Q60 64 65 60" fill="none" stroke="#fff" stroke-width="1" stroke-linecap="round" opacity="0.8"/>
</svg>"""


# ── Animated Variants ─────────────────────────────────────────────────────────

def get_miles_spider_html(mood: SpiderMood = SpiderMood.DEFAULT, size: int = 120) -> str:
    """Get the Miles Morales spider SVG with mood animation class."""
    mood_class = f"spider-{mood.value}"
    return f"""<div class="spider-container spider-container-{size} {mood_class}" style="width:{size}px;height:{size}px">
    {MILES_SPIDER_SVG}
</div>"""


def get_gwen_spider_html(mood: SpiderMood = SpiderMood.DEFAULT, size: int = 120) -> str:
    """Get the Gwen Stacy spider SVG with mood animation class."""
    mood_class = f"spider-{mood.value}"
    return f"""<div class="spider-container spider-container-{size} {mood_class}" style="width:{size}px;height:{size}px">
    {GWEN_SPIDER_SVG}
</div>"""


def get_spider_html(mood: SpiderMood = SpiderMood.DEFAULT, size: int = 120, dark: bool = True) -> str:
    """Get the appropriate spider SVG for the current theme."""
    if dark:
        return get_miles_spider_html(mood, size)
    return get_gwen_spider_html(mood, size)


def get_loading_spinner() -> str:
    """Get a loading indicator with the spider theme."""
    return """<div class="spider-loading">
    <div class="spider-loading-web">
        <svg viewBox="0 0 40 40" width="40" height="40">
            <circle cx="20" cy="20" r="18" fill="none" stroke="var(--accent)" stroke-width="2" 
                    stroke-dasharray="100" stroke-linecap="round">
                <animate attributeName="stroke-dashoffset" from="100" to="0" dur="1.5s" repeatCount="indefinite"/>
            </circle>
        </svg>
    </div>
    <span class="spider-loading-text">Spinning...</span>
</div>"""


# ── CSS for Spider Components ─────────────────────────────────────────────────

SPIDER_CSS = """.spider-container {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: transform var(--duration-normal) var(--ease-spring);
}
.spider-container svg { width: 100%; height: 100%; }

/* Miles Morales hover — sharp, explosive */
.spider-miles:hover {
    transform: scale(1.15) rotate(-8deg);
    filter: drop-shadow(0 0 8px var(--accent-glow));
}

/* Gwen Stacy hover — graceful, springy */
.spider-gwen:hover {
    transform: scale(1.1) rotate(-3deg);
}

/* Mood animations */
.spider-thinking .spider-legs { animation: leg-think 1s ease-in-out infinite; }
.spider-happy .spider-smile { d: path("M52 59 Q60 66 68 59"); }
.spider-busy .spider-legs { animation: leg-busy 0.4s ease-in-out infinite; }
.spider-sassy .spider-eyes { animation: eye-roll 2s ease-in-out infinite; }

@keyframes leg-think {
    0%, 100% { transform: rotate(0deg); }
    50% { transform: rotate(3deg); }
}
@keyframes leg-busy {
    0%, 100% { transform: rotate(0deg); }
    25% { transform: rotate(5deg); }
    75% { transform: rotate(-5deg); }
}
@keyframes eye-roll {
    0%, 90%, 100% { transform: translateX(0); }
    95% { transform: translateX(2px); }
}

/* Loading spinner */
.spider-loading {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    padding: 20px;
    color: var(--accent);
}
.spider-loading-text {
    font-size: 0.85rem;
    font-weight: 500;
}"""


# ── Dashboard HTML Components ────────────────────────────────────────────────

def render_brand_mark(dark: bool = True) -> str:
    """Render the spider brand mark for the sidebar (32px)."""
    if dark:
        return f"""<div class="spider-container spider-container-40" style="width:32px;height:32px">
    {MILES_SPIDER_SVG}
</div>"""
    return f"""<div class="spider-container spider-container-40" style="width:32px;height:32px">
    {GWEN_SPIDER_SVG}
</div>"""


# ── Integrated Banner ─────────────────────────────────────────────────────────

STARTUP_BANNER = """
    .--. .--. .--. .--. .--. .--. .--. .--.
  /     Y    Y    Y    Y    Y    Y    Y     \\
 /      '    '    '    '    '    '    '      \\
|  SPIDER-VERSE  G W E N  AGENT  HARNESS     |
 \\                                      /
  \\____.____.____.____.____.____.____.____/
      
      Dark Mode: Miles Morales Vibes
      Light Mode: Gwen Stacy Spirit
"""