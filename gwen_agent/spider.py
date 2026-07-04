"""Spider — Gwen's mascot and visual identity system.

Inspired by OpenClaw's lobster mascot, Gwen has a spider.
The spider represents Gwen's nature: weaver of solutions, 
patient architect, always spinning the next thread.

This module provides the SVG mascot, animation states,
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


# ── SVG Spider Mascot ────────────────────────────────────────────────────────

SPIDER_SVG = """<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg" class="spider-mascot">
  <!-- Web background -->
  <g class="web" opacity="0.15">
    <line x1="60" y1="60" x2="60" y2="5" stroke="var(--accent)" stroke-width="0.5"/>
    <line x1="60" y1="60" x2="115" y2="60" stroke="var(--accent)" stroke-width="0.5"/>
    <line x1="60" y1="60" x2="115" y2="5" stroke="var(--accent)" stroke-width="0.5"/>
    <line x1="60" y1="60" x2="5" y2="60" stroke="var(--accent)" stroke-width="0.5"/>
    <line x1="60" y1="60" x2="60" y2="115" stroke="var(--accent)" stroke-width="0.5"/>
    <line x1="60" y1="60" x2="5" y2="5" stroke="var(--accent)" stroke-width="0.5"/>
    <line x1="60" y1="60" x2="5" y2="115" stroke="var(--accent)" stroke-width="0.5"/>
    <line x1="60" y1="60" x2="115" y2="115" stroke="var(--accent)" stroke-width="0.5"/>
    <circle cx="60" cy="60" r="25" fill="none" stroke="var(--accent)" stroke-width="0.3"/>
    <circle cx="60" cy="60" r="40" fill="none" stroke="var(--accent)" stroke-width="0.3"/>
  </g>
  
  <!-- Body -->
  <ellipse cx="60" cy="70" rx="14" ry="18" fill="var(--accent)" opacity="0.9"/>
  
  <!-- Abdomen -->
  <ellipse cx="60" cy="88" rx="18" ry="14" fill="var(--accent)" opacity="0.7"/>
  
  <!-- Head -->
  <circle cx="60" cy="56" r="10" fill="var(--accent)" opacity="0.9"/>
  
  <!-- Eyes -->
  <g class="spider-eyes">
    <circle cx="55" cy="54" r="3" fill="#fff"/>
    <circle cx="65" cy="54" r="3" fill="#fff"/>
    <circle cx="55" cy="54" r="1.5" fill="#0e1015"/>
    <circle cx="65" cy="54" r="1.5" fill="#0e1015"/>
  </g>
  
  <!-- Legs -->
  <g class="spider-legs" stroke="var(--accent)" stroke-width="1.5" fill="none" stroke-linecap="round">
    <!-- Right legs -->
    <path d="M70 66 Q90 50 105 30" class="leg leg-r1"/>
    <path d="M72 72 Q95 65 110 55" class="leg leg-r2"/>
    <path d="M72 78 Q95 80 108 85" class="leg leg-r3"/>
    <path d="M70 84 Q90 95 100 105" class="leg leg-r4"/>
    <!-- Left legs -->
    <path d="M50 66 Q30 50 15 30" class="leg leg-l1"/>
    <path d="M48 72 Q25 65 10 55" class="leg leg-l2"/>
    <path d="M48 78 Q25 80 12 85" class="leg leg-l3"/>
    <path d="M50 84 Q30 95 20 105" class="leg leg-l4"/>
  </g>
  
  <!-- Smile (DEFAULT) -->
  <path class="spider-smile" d="M55 59 Q60 63 65 59" fill="none" stroke="#fff" stroke-width="1" stroke-linecap="round" opacity="0.8"/>
</svg>"""


# ── Animated Variants ─────────────────────────────────────────────────────────

def get_spider_html(mood: SpiderMood = SpiderMood.DEFAULT, size: int = 120) -> str:
    """Get the spider mascot HTML/SVG with optional mood animation class."""
    mood_class = f"spider-{mood.value}"
    return f"""<div class="spider-container spider-container-{size} {mood_class}" style="width:{size}px;height:{size}px">
    {SPIDER_SVG}
</div>"""


def get_loading_spider() -> str:
    """Get a loading indicator with the spider mascot."""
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
.spider-container:hover { transform: scale(1.1) rotate(-5deg); }

/* Mood animations */
.spider-thinking .spider-legs { animation: leg-think 1s ease-in-out infinite; }
.spider-happy .spider-smile { d: path("M52 59 Q60 66 68 59"); }
.spider-busy .spider-legs { animation: leg-busy 0.4s ease-in-out infinite; }
.spider-sassy .spider-smile { d: path("M52 58 Q60 63 68 58"); }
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

def render_brand_mark() -> str:
    """Render the spider brand mark for the sidebar."""
    return get_spider_html(size=40)


def render_page_title(title: str = "Gwen") -> str:
    """Render a page title with the spider mascot."""
    return f"""
    <div class="page-title-with-spider">
        {get_spider_html(size=32)}
        <h1>{title}</h1>
    </div>"""


# ── Integrated Banner ─────────────────────────────────────────────────────────

STARTUP_BANNER = """
    .--. .--. .--. .--. .--. .--. .--. .--.
  /     Y    Y    Y    Y    Y    Y    Y     \\
 /      '    '    '    '    '    '    '      \\
|  🕸️   G W E N   A I   A G E N T   🕷️       |
 \\                                      /
  \\____.____.____.____.____.____.____.____/
      
      \"I don't just help — I elevate.\"
"""