from __future__ import annotations

import re

from cleaner.poetry_cleaner import is_poetry_block

BLOCK_DELIMITER_PATTERN = re.compile(r"\n\s*\n+")
HEADING_PATTERN = re.compile(r"^#{1,6}\s+\S")
METADATA_LINE_PATTERN = re.compile(r"^(?:title|author|date|tags|source)\s*:\s*.+$", flags=re.IGNORECASE)


def split_into_blocks(text: str) -> list[str]:
    """Split markdown text into logical blocks using blank lines.

    Empty lines remain the primary delimiter. A conservative post-pass merges
    adjacent short verse fragments to avoid breaking poem stanzas.
    """
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized:
        return []

    parts = BLOCK_DELIMITER_PATTERN.split(normalized.strip("\n"))
    blocks = [part.strip("\n") for part in parts if part.strip()]
    return merge_adjacent_poetry_fragments(blocks)


def merge_adjacent_poetry_fragments(blocks: list[str]) -> list[str]:
    """Merge neighboring short verse fragments that likely belong to one poem."""
    if len(blocks) < 2:
        return blocks

    merged: list[str] = []
    index = 0

    while index < len(blocks):
        current = blocks[index]
        if index + 1 < len(blocks) and should_merge_poetry_fragments(current, blocks[index + 1]):
            current = f"{current}\n\n{blocks[index + 1]}"
            index += 1
        merged.append(current)
        index += 1

    return merged


def should_merge_poetry_fragments(left: str, right: str) -> bool:
    """Return True only for conservative, low-risk stanza re-joins."""
    left_stripped = left.strip()
    right_stripped = right.strip()
    if not left_stripped or not right_stripped:
        return False

    if is_heading_block(left_stripped) or is_heading_block(right_stripped):
        return False
    if is_metadata_block(left_stripped) or is_metadata_block(right_stripped):
        return False

    left_lines = non_empty_lines(left_stripped)
    right_lines = non_empty_lines(right_stripped)
    combined_lines = left_lines + right_lines

    # Keep this strict to avoid merging normal prose paragraphs.
    if not (2 <= len(left_lines) <= 6 and 2 <= len(right_lines) <= 6):
        return False
    if any(len(line) > 80 for line in combined_lines):
        return False

    left_sentence_ratio = sentence_ending_ratio(left_lines)
    right_sentence_ratio = sentence_ending_ratio(right_lines)
    if left_sentence_ratio >= 0.5 or right_sentence_ratio >= 0.5:
        return False

    sentence_endings = sum(1 for line in combined_lines if line.endswith((".", "!", "?", ";", ":")))
    if sentence_endings >= len(combined_lines) / 2:
        return False

    candidate = f"{left_stripped}\n\n{right_stripped}"
    return is_poetry_block(candidate)


def non_empty_lines(block: str) -> list[str]:
    return [line.strip() for line in block.splitlines() if line.strip()]


def sentence_ending_ratio(lines: list[str]) -> float:
    if not lines:
        return 0.0
    sentence_endings = sum(1 for line in lines if line.endswith((".", "!", "?", ";", ":")))
    return sentence_endings / len(lines)


def classify_block(block: str) -> str:
    """Classify a block as poetry, prose, heading, or metadata."""
    stripped = block.strip()
    if not stripped:
        return "prose"

    if is_heading_block(stripped):
        return "heading"
    if is_metadata_block(stripped):
        return "metadata"
    if is_poetry_block(stripped):
        return "poetry"
    return "prose"


def is_heading_block(block: str) -> bool:
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    return len(lines) == 1 and bool(HEADING_PATTERN.match(lines[0]))


def is_metadata_block(block: str) -> bool:
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    if not lines:
        return False

    yaml_border_count = sum(1 for line in lines if line == "---")
    if yaml_border_count >= 2:
        return True

    metadata_hits = sum(1 for line in lines if METADATA_LINE_PATTERN.match(line))
    return metadata_hits >= max(2, len(lines) // 2)


def merge_blocks(blocks: list[str]) -> str:
    """Merge processed blocks back to markdown with stanza/paragraph gaps."""
    filtered = [block.strip("\n") for block in blocks if block.strip()]
    if not filtered:
        return ""
    return "\n\n".join(filtered) + "\n"
