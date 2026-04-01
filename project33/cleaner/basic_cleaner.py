import re

MD_IMAGE_PATTERN = re.compile(r"!\[[^\]]*\]\([^\)]*\)")
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
URL_ONLY_LINE_PATTERN = re.compile(r"^\s*(?:https?://|www\.)\S+\s*$", flags=re.IGNORECASE)
REFERENCE_LINE_PATTERNS = [
    re.compile(r"^\s*\[\d+\]\s*.*$"),
    re.compile(r"^\s*\(\d+\)\s*.*$"),
    re.compile(r"^\s*(?:source|reference|references|источник|ссылка)\s*:\s*.*$", flags=re.IGNORECASE),
]
SUP_PATTERN = re.compile(r"<sup\b[^>]*>\s*\d+\s*</sup>", flags=re.IGNORECASE)

def clean_basic(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = remove_image_markdown(text)
    text = remove_sup_br_artifacts(text)
    text = remove_url_only_lines(text)
    text = remove_reference_lines(text)
    text = remove_html_entities(text)
    text = remove_html_tags(text)
    text = remove_html_entities(text)
    text = remove_html_tags(text)
    text = normalize_basic_whitespace(text)
    return text


def remove_image_markdown(text: str) -> str:
    return MD_IMAGE_PATTERN.sub("", text)

def remove_html_tags(text: str) -> str:
    return HTML_TAG_PATTERN.sub("", text)

def remove_url_only_lines(text: str) -> str:
    cleaned_lines = []
    for line in text.splitlines():
        if URL_ONLY_LINE_PATTERN.match(line):
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)

def remove_reference_lines(text: str) -> str:
    cleaned_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            cleaned_lines.append(line)
            continue

        match_line = normalize_reference_candidate(stripped)
        if any(pattern.match(match_line) for pattern in REFERENCE_LINE_PATTERNS):
            continue
        if is_bibliography_header_line(match_line):
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def normalize_reference_candidate(line: str) -> str:
    """Normalize common footnote prefixes before reference-line matching."""
    normalized = SUP_PATTERN.sub("", line)
    # Prefixes like '*', '**', or '* *' are frequent around OCR/reference markers.
    normalized = re.sub(r"^(?:\*\s*)+", "", normalized)
    normalized = re.sub(r"\s{2,}", " ", normalized).strip()
    return normalized


def is_bibliography_header_line(line: str) -> bool:
    """Detect bibliography-like single lines such as '*Арриан.* ... 1962. 128-бет.'"""
    plain = line.replace("*", "").strip()
    if not plain:
        return False

    starts_like_author = bool(re.match(r"^[A-ZА-ЯЁ][A-Za-zА-Яа-яЁё\-\s\.]{1,90}\.\s+\S", plain))
    if not starts_like_author:
        return False

    cue_count = 0
    if re.search(r"\b\d{4}\b", plain):
        cue_count += 1
    if re.search(r"\b\d+\s*[—\-]?\s*(?:бет(?:лар)?|стр|с)\.?\b", plain, flags=re.IGNORECASE):
        cue_count += 1
    if re.search(r"\b(?:изд-во|издательство|м\.:|т\.:)\b", plain, flags=re.IGNORECASE):
        cue_count += 1
    if plain.count(".") >= 2:
        cue_count += 1

    return cue_count >= 2

def remove_sup_br_artifacts(text: str) -> str:
    text = SUP_PATTERN.sub("", text)
    return re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)

def remove_html_entities(text: str) -> str:
    text = re.sub(r"&nbsp;?", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"&quot;?", '"', text, flags=re.IGNORECASE)
    text = re.sub(r"&amp;?", "&", text, flags=re.IGNORECASE)
    text = re.sub(r"&lt;?", "<", text, flags=re.IGNORECASE)
    text = re.sub(r"&gt;?", ">", text, flags=re.IGNORECASE)
    text = re.sub(r"&#\d+;", " ", text, flags=re.IGNORECASE)
    return text

def normalize_basic_whitespace(text: str) -> str:
    had_trailing_newline = text.endswith("\n")
    normalized_lines = []

    for line in text.splitlines():
        if line.strip() == "":
            # Preserve intentionally empty context lines.
            normalized_lines.append("")
            continue

        normalized_lines.append(re.sub(r"[ \t]+", " ", line).strip())

    result = "\n".join(normalized_lines)
    if had_trailing_newline:
        result += "\n"
    return result

def apply_basic_patterns(text: str, patterns: list[re.Pattern[str]]) -> str:
    for pattern in patterns:
        text = pattern.sub("", text)
    return text