import re

PAGE_ARTIFACT_PATTERN = re.compile(r"_page_\d+_[^\s]+", flags=re.IGNORECASE)
PICTURE_ARTIFACT_PATTERN = re.compile(r"\b(?:picture|figure|image)_?\d*\b", flags=re.IGNORECASE)
NUMBER_ONLY_LINE_PATTERN = re.compile(r"^[\s\*#>\-\._\(\)\[\]]*\d+[\s\*#>\-\._\(\)\[\]]*$")
FILE_ARTIFACT_PATTERN = re.compile(r"^[\w\-.]+\.(?:jpg|jpeg|png|gif|webp|svg|html|htm)$", flags=re.IGNORECASE)
HTML_GARBAGE_PATTERN = re.compile(r"^\s*</?\w+[^>]*>\s*$", flags=re.IGNORECASE)
ISOLATED_SYMBOL_TOKEN_PATTERN = re.compile(r"(?<!\S)[~`^*=_|/\\+]+(?!\S)")
SYMBOL_ONLY_LINE_PATTERN = re.compile(r"^[^\w\s]+$", flags=re.UNICODE)

def clean_artifacts(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = remove_page_artifacts(text)
    text = remove_picture_artifacts(text)
    text = remove_isolated_numbers(text)
    text = remove_symbol_lines(text)
    text = remove_conversion_artifacts(text)
    text = remove_duplicate_headers(text)
    text = apply_artifact_patterns(text, [])
    return text

def remove_page_artifacts(text: str) -> str:
    cleaned_lines = []
    for line in text.splitlines():
        stripped = line.strip().lower()
        if stripped.startswith("page "):
            continue
        if PAGE_ARTIFACT_PATTERN.search(line):
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def remove_picture_artifacts(text: str) -> str:
    cleaned_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        lowered = stripped.lower()

        if not stripped:
            cleaned_lines.append(line)
            continue

        if FILE_ARTIFACT_PATTERN.match(stripped):
            continue
        if HTML_GARBAGE_PATTERN.match(stripped):
            continue
        if "_picture_" in lowered or "_figure_" in lowered:
            continue
        if ".jpeg" in lowered or ".jpg" in lowered or ".html" in lowered:
            continue
        if PICTURE_ARTIFACT_PATTERN.search(lowered) and len(stripped.split()) <= 3:
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def remove_isolated_numbers(text: str) -> str:
    cleaned_lines = []
    for line in text.splitlines():
        if NUMBER_ONLY_LINE_PATTERN.fullmatch(line):
            continue

        # Keep meaningful numbers in headings, lists, and references.
        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def remove_symbol_lines(text: str) -> str:
    cleaned_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            cleaned_lines.append(line)
            continue

        if SYMBOL_ONLY_LINE_PATTERN.fullmatch(stripped):
            continue

        non_alnum_count = sum(1 for ch in stripped if not ch.isalnum() and not ch.isspace())
        ratio = non_alnum_count / max(len(stripped), 1)
        if len(stripped) >= 4 and ratio > 0.6:
            continue

        stripped = ISOLATED_SYMBOL_TOKEN_PATTERN.sub("", stripped)
        stripped = re.sub(r"\s{2,}", " ", stripped).strip()
        if not stripped:
            continue

        cleaned_lines.append(stripped)
    return "\n".join(cleaned_lines)


def remove_conversion_artifacts(text: str) -> str:
    patterns = [
        re.compile(r"�+"),
        re.compile(r"\b(?:l{3,}|i{4,}|\|{3,})\b", flags=re.IGNORECASE),
        re.compile(r"\{\{.*?\}\}"),
    ]
    text = apply_artifact_patterns(text, patterns)
    return text


def remove_duplicate_headers(text: str) -> str:
    lines = text.splitlines()
    freq: dict[str, int] = {}

    for line in lines:
        key = line.strip()
        if not key:
            continue
        if len(key) > 120:
            continue
        freq[key] = freq.get(key, 0) + 1

    seen: set[str] = set()
    cleaned_lines = []
    for line in lines:
        key = line.strip()
        if key and freq.get(key, 0) >= 3:
            if key in seen:
                continue
            seen.add(key)
        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def apply_artifact_patterns(text: str, patterns: list[re.Pattern[str]]) -> str:
    for pattern in patterns:
        text = pattern.sub("", text)
    return text


def compact_blank_lines(text: str) -> str:
    return text