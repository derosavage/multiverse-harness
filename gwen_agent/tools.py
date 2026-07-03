"""Gwen's tool definitions — filesystem operations for the agent."""

import base64
import mimetypes
import os
import subprocess
import tempfile
from collections import deque
from typing import Any, Callable, Dict, Optional

from pydantic import BaseModel

from fury import create_tool

# ── Constants ─────────────────────────────────────────────────────────────────

MAX_LINES = 2000
MAX_BYTES = 100 * 1024
IMAGE_MIME_PREFIXES = {"image/png", "image/jpeg", "image/gif", "image/webp"}
ToolUiEmitter = Optional[Callable[[Dict[str, Any]], None]]


# ── Input Schemas ─────────────────────────────────────────────────────────────


class ReadInput(BaseModel):
    path: str
    offset: Optional[int] = None
    limit: Optional[int] = None


class BashInput(BaseModel):
    command: str
    timeout: Optional[int] = None


class WriteInput(BaseModel):
    path: str
    content: str


class EditInput(BaseModel):
    path: str
    old_text: str
    new_text: str


class CodeInput(BaseModel):
    language: str
    code: str
    description: Optional[str] = None


# ── Output Schemas ────────────────────────────────────────────────────────────

READ_OUTPUT_SCHEMA = {"oneOf": [{"type": "string"}, {"type": "object"}]}
BASH_OUTPUT_SCHEMA = {"type": "string"}
WRITE_OUTPUT_SCHEMA = {"type": "string"}
EDIT_OUTPUT_SCHEMA = {"type": "string"}
CODE_OUTPUT_SCHEMA = {"type": "string"}


# ── Helpers ───────────────────────────────────────────────────────────────────


def get_model_schema(model: type[BaseModel]) -> Dict[str, Any]:
    """Convert a Pydantic model to a JSON schema dict."""
    if hasattr(model, "model_json_schema"):
        return model.model_json_schema()
    return model.schema()


def resolve_path(path: str) -> str:
    """Resolve a relative or home-tilde path to an absolute path."""
    return os.path.abspath(os.path.expanduser(path))


def emit_tool_ui(
    emit: ToolUiEmitter,
    event_id: str,
    title: str,
    event_type: str = "tool_call",
) -> None:
    """Emit a structured UI event if an emitter is available."""
    if emit is None:
        return
    emit({"id": event_id, "title": title, "type": event_type})


def truncate_text(text: str) -> tuple[str, bool, int, int]:
    """Truncate text to fit within MAX_LINES and MAX_BYTES."""
    lines = text.splitlines()
    total_lines = len(lines)
    total_bytes = len(text.encode("utf-8"))
    truncated = False

    if total_lines > MAX_LINES:
        lines = lines[-MAX_LINES:]
        truncated = True

    truncated_text = "\n".join(lines)
    if len(truncated_text.encode("utf-8")) > MAX_BYTES:
        truncated = True
        truncated_text = truncated_text.encode("utf-8")[-MAX_BYTES:].decode(
            "utf-8", errors="replace"
        )

    return truncated_text, truncated, total_lines, total_bytes


# ── Core Tool Functions ───────────────────────────────────────────────────────


def read_tool(
    path: str,
    offset: Optional[int] = None,
    limit: Optional[int] = None,
    emit: ToolUiEmitter = None,
):
    """Read a file. Supports text files (with offset/limit) and images."""
    resolved_path = resolve_path(path)
    emit_tool_ui(emit, f"read:{resolved_path}", f"📖 Reading {resolved_path}")

    if not os.path.exists(resolved_path):
        return f"Error: path not found: {resolved_path}"

    mime_type, _ = mimetypes.guess_type(resolved_path)
    if mime_type in IMAGE_MIME_PREFIXES:
        with open(resolved_path, "rb") as handle:
            encoded = base64.b64encode(handle.read()).decode("utf-8")
        return {
            "description": f"Image read from {resolved_path}.",
            "image_base64": encoded,
        }

    # Read text file
    with open(resolved_path, "r", encoding="utf-8", errors="replace") as handle:
        if offset is not None or limit is not None:
            start_line = max(offset or 1, 1)
            end_line = start_line + (limit - 1) if limit else None
            selected = []
            for index, line in enumerate(handle, start=1):
                if index < start_line:
                    continue
                if end_line is not None and index > end_line:
                    break
                selected.append(line)
            return "".join(selected) or "(no content)"

        # Full file with tail trimming
        tail_lines: deque[str] = deque()
        total_lines = 0
        kept_bytes = 0
        for line in handle:
            total_lines += 1
            line_bytes = len(line.encode("utf-8"))
            tail_lines.append(line)
            kept_bytes += line_bytes
            while len(tail_lines) > MAX_LINES or kept_bytes > MAX_BYTES:
                removed = tail_lines.popleft()
                kept_bytes -= len(removed.encode("utf-8"))

        content = "".join(tail_lines) or "(empty file)"
        if total_lines > len(tail_lines):
            start_line = total_lines - len(tail_lines) + 1
            content += (
                f"\n\n[Showing lines {start_line}-{total_lines} of {total_lines}. "
                "Use offset/limit to view earlier lines.]"
            )
        return content


def bash_tool(
    command: str,
    timeout: Optional[int] = None,
    emit: ToolUiEmitter = None,
):
    """Execute a shell command and return its output."""
    resolved_cmd = command.strip()
    emit_tool_ui(emit, f"bash:{resolved_cmd[:60]}", f"⚡ Running: {resolved_cmd[:60]}")

    try:
        result = subprocess.run(
            resolved_cmd,
            shell=True,
            cwd=os.getcwd(),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = (result.stdout or "") + (result.stderr or "")
        exit_code = result.returncode
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or "") + (exc.stderr or "")
        output += f"\n\nCommand timed out after {timeout} seconds"
        return output

    output = output or "(no output)"
    truncated_text, truncated, total_lines, _ = truncate_text(output)
    if truncated:
        with tempfile.NamedTemporaryFile(
            delete=False,
            prefix="gwen-bash-",
            suffix=".log",
            mode="w",
            encoding="utf-8",
        ) as handle:
            handle.write(output)
            full_path = handle.name
        truncated_text += (
            f"\n\n[Showing last {MAX_LINES} lines. Full output: {full_path}]"
        )

    if exit_code != 0:
        truncated_text += f"\n\nCommand exited with code {exit_code}"

    return truncated_text


def write_tool(
    path: str,
    content: str,
    emit: ToolUiEmitter = None,
):
    """Write content to a file, creating parent directories if needed."""
    resolved_path = resolve_path(path)
    emit_tool_ui(emit, f"write:{resolved_path}", f"✏️ Writing {resolved_path}")

    os.makedirs(os.path.dirname(resolved_path) or ".", exist_ok=True)
    with open(resolved_path, "w", encoding="utf-8") as handle:
        handle.write(content)

    return f"Wrote {len(content)} characters to {resolved_path}"


def edit_tool(
    path: str,
    old_text: str,
    new_text: str,
    emit: ToolUiEmitter = None,
):
    """Replace exact text in a file with new text (surgical edit)."""
    resolved_path = resolve_path(path)
    emit_tool_ui(emit, f"edit:{resolved_path}", f"🔧 Editing {resolved_path}")

    if not os.path.exists(resolved_path):
        return f"Error: path not found: {resolved_path}"

    with open(resolved_path, "r", encoding="utf-8") as handle:
        content = handle.read()

    if old_text not in content:
        return "Error: old_text not found in file."

    occurrences = content.count(old_text)
    updated = content.replace(old_text, new_text)
    with open(resolved_path, "w", encoding="utf-8") as handle:
        handle.write(updated)

    return f"Replaced {occurrences} occurrence(s) in {resolved_path}"


# ── Tool Registration ─────────────────────────────────────────────────────────


def get_gwen_tools() -> list[Any]:
    """Return the list of Fury Tool objects for Gwen."""
    return [
        create_tool(
            id="read",
            description="Read file contents (text or image). Supports offset/limit for text files.",
            execute=read_tool,
            input_schema=get_model_schema(ReadInput),
            output_schema=READ_OUTPUT_SCHEMA,
        ),
        create_tool(
            id="bash",
            description="Execute a shell command in the current working directory. Pass timeout (seconds) for long-running commands.",
            execute=bash_tool,
            input_schema=get_model_schema(BashInput),
            output_schema=BASH_OUTPUT_SCHEMA,
        ),
        create_tool(
            id="write",
            description="Write content to a file, creating parent directories if needed. Use for new files or complete rewrites.",
            execute=write_tool,
            input_schema=get_model_schema(WriteInput),
            output_schema=WRITE_OUTPUT_SCHEMA,
        ),
        create_tool(
            id="edit",
            description="Replace exact text in a file with new text. Use for surgical edits — old_text must match exactly.",
            execute=edit_tool,
            input_schema=get_model_schema(EditInput),
            output_schema=EDIT_OUTPUT_SCHEMA,
        ),
    ]