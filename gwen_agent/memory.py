"""Memory management for Gwen — SOUL.md and MEMORY.md handling."""

import os
from datetime import datetime
from typing import List, Optional, Tuple


# ── File Paths ────────────────────────────────────────────────────────────────

SOUL_FILENAME = "SOUL.md"
MEMORY_FILENAME = "MEMORY.md"


def get_base_dir() -> str:
    """Get the directory where the Gwen package lives (for context files)."""
    return os.path.dirname(os.path.abspath(__file__))


def get_context_dir() -> str:
    """
    Get the context directory.
    Looks for SOUL.md / MEMORY.md first in CWD, then in the gwen package dir.
    """
    cwd = os.getcwd()
    # Check CWD first — user may have local context files
    if os.path.exists(os.path.join(cwd, SOUL_FILENAME)):
        return cwd
    return get_base_dir()


def load_context_files(base_dir: Optional[str] = None) -> List[Tuple[str, str]]:
    """Load SOUL.md and MEMORY.md context files if they exist."""
    search_dir = base_dir or get_context_dir()
    candidates = [SOUL_FILENAME, MEMORY_FILENAME]
    context_files: List[Tuple[str, str]] = []

    for filename in candidates:
        path = os.path.join(search_dir, filename)
        if not os.path.exists(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                content = handle.read().strip()
        except OSError:
            continue
        if content:
            context_files.append((path, content))

    return context_files


def read_memory() -> str:
    """Read the MEMORY.md file, returning empty string if not found."""
    path = os.path.join(get_context_dir(), MEMORY_FILENAME)
    if not os.path.exists(path):
        return ""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def write_memory(content: str) -> str:
    """Write to MEMORY.md, creating it if it doesn't exist."""
    path = os.path.join(get_context_dir(), MEMORY_FILENAME)
    header = f"# Gwen's Memory\n\n_Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_\n\n"
    full_content = header + content
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(full_content)
        return f"Memory written to {path}"
    except OSError as e:
        return f"Error writing memory: {e}"


def update_memory(section: str, entry: str) -> str:
    """Append a new entry to a section in MEMORY.md."""
    existing = read_memory()
    new_entry = f"## {section}\n\n- {entry} ({datetime.now().strftime('%Y-%m-%d')})\n"
    if not existing:
        return write_memory(new_entry)
    # Append to existing
    path = os.path.join(get_context_dir(), MEMORY_FILENAME)
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"\n{new_entry}")
        return f"Memory updated: {section} — {entry}"
    except OSError as e:
        return f"Error updating memory: {e}"