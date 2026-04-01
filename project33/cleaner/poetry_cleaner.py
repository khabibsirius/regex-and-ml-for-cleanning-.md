from __future__ import annotations

import re

POETRY_SHORT_LINE_LIMIT = 65
POETRY_MIN_LINES = 3
POETRY_SHORT_LINE_RATIO = 0.65
POETRY_SPLIT_PATTERN = re.compile(r",\s+(?=[A-ZА-ЯЁ])")
POETRY_ARTIFACT_PATTERNS = [
    re.compile(r"_page_\d+_[^\s]+", flags=re.IGNORECASE),
    re.compile(r"\b(?:picture|figure|image)_?\d*\b", flags=re.IGNORECASE),
    re.compile(r"\b[\w\-.]+\.(?:jpg|jpeg|png|gif|webp|svg|html|htm)\b", flags=re.IGNORECASE),
    re.compile(r"�+"),
]


def is_poetry_block(block: str) -> bool:
    """Heuristic poetry detection based on many short non-empty lines."""
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    if len(lines) == 1:
        return looks_like_single_line_stanza(lines[0])

    if len(lines) < POETRY_MIN_LINES:
        return False

    if all(len(line) > POETRY_SHORT_LINE_LIMIT for line in lines):
        return False

    short_lines = sum(1 for line in lines if len(line) <= POETRY_SHORT_LINE_LIMIT)
    short_ratio = short_lines / max(len(lines), 1)

    avg_words = sum(len(line.split()) for line in lines) / max(len(lines), 1)
    punctuation_ended = sum(1 for line in lines if line.endswith((".", ",", ";", ":")))

    if short_ratio < POETRY_SHORT_LINE_RATIO:
        return False

    # Poetry lines are often short and less sentence-final punctuation dense.
    if avg_words <= 9 and punctuation_ended <= max(1, len(lines) // 2):
        return True

    # Fallback: many short lines in a row are likely verse, not prose.
    return short_ratio >= 0.8


def clean_poetry_block(block: str) -> str:
    """Clean poetry while preserving line and stanza structure."""
    normalized = block.replace("\r\n", "\n").replace("\r", "\n")
    normalized = remove_poetry_artifacts(normalized)
    normalized = restore_poetry_line_breaks(normalized)
    normalized = normalize_poetry_lines(normalized)
    normalized = preserve_stanza_breaks(normalized)
    return normalized


def looks_like_single_line_stanza(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False

    word_count = len(stripped.split())
    split_candidates = POETRY_SPLIT_PATTERN.split(stripped)
    has_poetic_split_points = len(split_candidates) >= 4
    ends_like_verse = stripped.endswith((".", "!", "?", "..."))

    return has_poetic_split_points and 12 <= word_count <= 55 and ends_like_verse


def restore_poetry_line_breaks(block: str) -> str:
    """Recover likely verse line breaks from comma-compressed single-line stanzas."""
    output: list[str] = []

    for line in block.splitlines():
        stripped = line.strip()
        if not stripped:
            output.append("")
            continue

        if not looks_like_single_line_stanza(stripped):
            output.append(stripped)
            continue

        parts = POETRY_SPLIT_PATTERN.split(stripped)
        rebuilt = []
        for index, part in enumerate(parts):
            piece = part.strip()
            if not piece:
                continue
            if index < len(parts) - 1 and not piece.endswith(","):
                piece += ","
            rebuilt.append(piece)

        output.extend(rebuilt if rebuilt else [stripped])

    return "\n".join(output)


def normalize_poetry_lines(block: str) -> str:
    cleaned_lines: list[str] = []
    for line in block.splitlines():
        if not line.strip():
            cleaned_lines.append("")
            continue
        compact = re.sub(r"[ \t]+", " ", line).strip()
        cleaned_lines.append(compact)
    return "\n".join(cleaned_lines)


def preserve_stanza_breaks(block: str) -> str:
    lines = block.splitlines()
    output: list[str] = []
    blank_count = 0

    for line in lines:
        if not line.strip():
            blank_count += 1
            if blank_count <= 1:
                output.append("")
            continue

        blank_count = 0
        output.append(line)

    return "\n".join(output).strip("\n")


def remove_poetry_artifacts(block: str) -> str:
    cleaned_lines: list[str] = []

    for raw_line in block.splitlines():
        line = raw_line
        for pattern in POETRY_ARTIFACT_PATTERNS:
            line = pattern.sub("", line)

        line = re.sub(r"<sup\b[^>]*>\s*\d+\s*</sup>", "", line, flags=re.IGNORECASE)
        line = re.sub(r"<br\s*/?>", " ", line, flags=re.IGNORECASE)
        line = re.sub(r"<[^>]+>", "", line)
        line = re.sub(r"\s{2,}", " ", line)
        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)
