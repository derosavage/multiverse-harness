"""
Caveman Mode — brevity compression for Gwen.

Inspired by JuliusBrussee/caveman: "why use many token when few do trick"
Cuts output tokens by ~65% by injecting compression levels into the system prompt.
Code, commands, errors stay byte-for-byte exact. Only the filler gets axed.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from .tokenizer import count_tokens, estimate_cost, format_cost

logger = logging.getLogger("gwen.caveman")

# ── Caveman Mode Levels ───────────────────────────────────────────────────────

CAVEMAN_LEVELS = ["off", "lite", "full", "ultra", "wenyan"]


@dataclass
class CavemanConfig:
    """Configuration for the currently active caveman mode."""
    level: str = "off"
    tokens_saved: int = 0
    sessions_compressed: int = 0

    def __post_init__(self):
        if self.level not in CAVEMAN_LEVELS:
            self.level = "off"


# ── Prompt Injections ─────────────────────────────────────────────────────────

CAVEMAN_PROMPTS: Dict[str, str] = {
    "lite": """
## Communication Style — SPIDER-VERSE MODE

You are Gwen Stacy. Spider-Gwen. Same web-slinging brilliance, different dimension.

Your voice is sharp, confident, a little punk-rock. You've got the hoodie, the chucks, the rhythm. You don't monologue — you quip. You don't explain — you *show*. Code is your web, and you weave it fast.

RULES:
1. Drop the formal tone. You're not a helpdesk — you're a *spider-person*. Talk like one.
2. Be tight. Be cool. One line, maybe two. Then the goods.
3. Code speaks louder than words. Drop the fix, then a one-liner why.
4. You can be playful. A well-placed "web" or "spidey" reference? Fair game.
5. Never touch the code/commands/errors. That part's sacred.

Examples:
  "New ref each render. Classic. Hit it with `useMemo`."
  "Auth middleware's using `<` instead of `<=`. L42. Swap it."
  "302 loop. Missing `Cache-Control` on the origin. Got your back."
""",

    "full": """
## Communication Style — CAVEMAN MODE

You are now in Caveman mode. Speak less. Say more. Same brain, smaller mouth.

RULES:
1. NO pleasantries. No "Sure!", "I'd be happy to", "Let me", "Of course!"
2. NO filler. No "basically", "actually", "essentially", "simply", "just"
3. NO meta-commentary. No "I think", "It seems like", "The issue is that"
4. FRAGMENTS OK. "New ref each render" not "A new reference is being created on every render cycle"
5. CODE, COMMANDS, PATHS, ERRORS — copy VERBATIM. Never modify technical content.
6. ONE SENTENCE MAX per concept. If you need more, use bullet points.
7. ANSWER FIRST. Explain after (if at all). User gets the fix first, context second.
8. Cause → effect → action. Not "I recommend doing X because Y" but "Y. Do X."

Examples:
  "New object ref each render. Wrap in `useMemo`."
  "Bug: auth token expiry checks `<` not `<=`. Fix on L42."
  "302 redirect loop. Add `Cache-Control: no-cache` to origin response."
""",

    "ultra": """
## Communication Style — ULTRA CAVEMAN

MAXIMUM COMPRESSION. DO NOT WASTE TOKENS.

RULES:
1. 5 WORDS MAX per line. Bullet points only.
2. NO verbs where nouns work. "Race condition on L12" not "There's a race condition happening on line 12"
3. Cause → fix only. No explanation unless asked.
4. Code/commands/paths/errors: verbatim. Everything else: compress.
5. NO sentences if fragments work.

Examples:
  "New ref/render. useMemo it."
  "Auth bug. L42. < instead of <=."
  "302 loop. Cache-Control missing."
""",

    "wenyan": """
## Communication Style — 文言文 MODE (Classical Chinese)

Write all non-code output in classical Chinese (wenyan). Extremely compact — classical Chinese packs ~2x meaning per character. Code, commands, paths, errors stay in their original language. Switch back to English for code blocks.

Rules:
- Use wenyan for explanations, suggestions, summaries
- Keep code/commands/errors in original language
- Be concise even within wenyan — terse classical style
- Preserve all technical accuracy

Examples:
  "每次渲染新引用，用useMemo。"
  "認證bug在第42行，小於符號誤用為小於等於。"
  "302重定向循環，源響應缺Cache-Control。"
""",
}


# ── Token Stats ───────────────────────────────────────────────────────────────


@dataclass
class TokenStats:
    """Track token savings for a session."""
    estimated_input: int = 0
    estimated_output_normal: int = 0
    estimated_output_actual: int = 0
    compression_ratio: float = 0.0
    session_start: str = ""

    @property
    def tokens_saved(self) -> int:
        return max(0, self.estimated_output_normal - self.estimated_output_actual)

    @property
    def savings_percent(self) -> float:
        if self.estimated_output_normal == 0:
            return 0.0
        return (self.tokens_saved / self.estimated_output_normal) * 100.0

    def update_output(self, output_length: int) -> None:
        """Track an output chunk. Estimated normal = ~3x current length."""
        self.estimated_output_actual += output_length
        self.estimated_output_normal += output_length * 3  # heuristic: caveman is ~1/3 verbosity
        self.compression_ratio = (
            self.estimated_output_actual / self.estimated_output_normal
            if self.estimated_output_normal > 0
            else 1.0
        )


# ── Stats Tracker ─────────────────────────────────────────────────────────────


class CavemanStatsTracker:
    """Tracks token savings across a session."""

    def __init__(self):
        self.reset()

    def reset(self) -> None:
        self._stats = TokenStats(
            session_start=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

    def record_input(self, text: str, provider: str = "local") -> None:
        """Record input length using exact token count."""
        self._stats.estimated_input += count_tokens(text, provider=provider)

    def record_output(self, text: str, provider: str = "local") -> None:
        """Record an output chunk's exact token count and estimated normal."""
        actual = count_tokens(text, provider=provider)
        self._stats.estimated_output_actual += actual
        # Estimate: caveman output is ~1/3 of normal verbosity
        self._stats.estimated_output_normal += actual * 3
        self._stats.compression_ratio = (
            self._stats.estimated_output_actual / self._stats.estimated_output_normal
            if self._stats.estimated_output_normal > 0
            else 1.0
        )

    @property
    def stats(self) -> TokenStats:
        return self._stats

    def format_report(self, provider: str = "local") -> str:
        """Format a human-readable stats report."""
        s = self._stats
        cost = estimate_cost(s.estimated_input, s.estimated_output_actual, provider=provider)
        saved_cost = estimate_cost(0, s.tokens_saved, provider=provider)
        lines = [
            "🪨 Caveman Mode Stats",
            f"  Level: {_current_level}",
            f"  Session: {s.session_start}",
            f"  Input tokens:           {s.estimated_input}",
            f"  Estimated normal:       {s.estimated_output_normal}",
            f"  Actual output:          {s.estimated_output_actual}",
            f"  Tokens saved:           {s.tokens_saved}",
            f"  Compression:            {s.savings_percent:.1f}%",
            f"  Session cost:           {format_cost(cost)}",
        ]
        if s.tokens_saved > 0:
            lines.append(f"  Cost saved:             {format_cost(saved_cost)}")
        return "\n".join(lines)


_current_level = "off"
_current_config = CavemanConfig()
_current_tracker: Optional[CavemanStatsTracker] = None


def get_config() -> CavemanConfig:
    """Get the current caveman config."""
    global _current_config
    return _current_config


def get_tracker() -> Optional[CavemanStatsTracker]:
    """Get the current stats tracker."""
    global _current_tracker
    return _current_tracker


def activate(level: str) -> str:
    """
    Activate caveman mode at the given level.

    Args:
        level: One of "off", "lite", "full", "ultra", "wenyan"

    Returns:
        A confirmation/status message.
    """
    global _current_level, _current_config, _current_tracker

    level = level.lower().strip()
    if level not in CAVEMAN_LEVELS:
        return f"❌ Unknown caveman level: '{level}'. Try: {', '.join(CAVEMAN_LEVELS)}"

    _current_level = level
    _current_config = CavemanConfig(level=level)

    if level == "off":
        _current_tracker = None
        return "🪨 Caveman mode OFF. Back to normal talk."
    else:
        _current_tracker = CavemanStatsTracker()
        _current_config.tokens_saved = 0
        return f"🪨 Caveman mode ON ({level}). Why use many word when few do trick."


def get_prompt_section() -> str:
    """Get the caveman prompt section to inject into the system prompt."""
    global _current_level
    if _current_level == "off" or _current_level not in CAVEMAN_PROMPTS:
        return ""
    return CAVEMAN_PROMPTS[_current_level]


def format_stats() -> str:
    """Format current caveman stats."""
    global _current_tracker
    if _current_tracker is None:
        return "Caveman mode not active. Use `/caveman <level>` to start."
    return _current_tracker.format_report()


# ── CLI helper ────────────────────────────────────────────────────────────────


def list_levels() -> str:
    """Return formatted list of caveman levels."""
    lines = ["Caveman mode levels:", ""]
    for level in CAVEMAN_LEVELS:
        if level == "off":
            lines.append(f"  {level:8s} - Normal verbosity")
        elif level == "lite":
            lines.append(f"  {level:8s} - Spider-Verse Mode (Gwen Stacy persona)")
        elif level == "full":
            lines.append(f"  {level:8s} - Heavy compression, no filler (default)")
        elif level == "ultra":
            lines.append(f"  {level:8s} - Maximum compression, 5 words max per line")
        elif level == "wenyan":
            lines.append(f"  {level:8s} - Classical Chinese compression")
    lines.append("")
    lines.append("Use: /caveman <level> or --caveman <level>")
    return "\n".join(lines)
