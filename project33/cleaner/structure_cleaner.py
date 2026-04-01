import re


def normalize_structure(text: str) -> str:
	text = text.replace("\r\n", "\n").replace("\r", "\n")
	text = strip_trailing_spaces(text)
	text = strip_line_edges(text)
	text = normalize_headings(text)
	text = normalize_lists(text)
	text = finalize_structure(text)
	return text


def normalize_blank_lines(text: str) -> str:
	return collapse_multiple_blank_lines(text)


def strip_line_edges(text: str) -> str:
	return "\n".join(line.strip() for line in text.splitlines())


def strip_trailing_spaces(text: str) -> str:
	return "\n".join(line.rstrip() for line in text.splitlines())


def normalize_headings(text: str) -> str:
	normalized_lines = []
	for line in text.splitlines():
		stripped = line.lstrip()
		if stripped.startswith("#"):
			content = stripped.lstrip("#").strip()
			level = max(1, min(stripped.count("#", 0, stripped.find(" ") if " " in stripped else len(stripped)), 6))
			if not content:
				normalized_lines.append(line)
				continue
			normalized_lines.append(f"{'#' * level} {content}")
			continue
		normalized_lines.append(line)
	return "\n".join(normalized_lines)


def normalize_lists(text: str) -> str:
	normalized_lines = []
	list_pattern = re.compile(r"^(\s*)([-*+] |\d+\.)\s*(.*)$")

	for line in text.splitlines():
		match = list_pattern.match(line)
		if not match:
			normalized_lines.append(line)
			continue

		indent, marker, content = match.groups()
		normalized_lines.append(f"{indent}{marker} {content.strip()}")

	return "\n".join(normalized_lines)


def merge_wrapped_lines(text: str) -> str:
	lines = text.splitlines()
	merged: list[str] = []
	paragraph_parts: list[str] = []

	def flush_paragraph() -> None:
		if not paragraph_parts:
			return
		paragraph = " ".join(part for part in paragraph_parts if part)
		paragraph = re.sub(r"\s+", " ", paragraph).strip()
		paragraph = re.sub(r"\s+([,.;:!?])", r"\1", paragraph)
		if paragraph:
			merged.append(paragraph)
		paragraph_parts.clear()

	for line in lines:
		stripped = line.strip()
		if not stripped:
			flush_paragraph()
			merged.append("")
			continue

		if is_structural_line(stripped):
			flush_paragraph()
			merged.append(stripped)
			continue

		paragraph_parts.append(stripped)

	flush_paragraph()
	return "\n".join(merged)


def is_structural_line(line: str) -> bool:
	if re.match(r"^#{1,6}\s", line):
		return True
	if re.match(r"^[-*+]\s", line):
		return True
	if re.match(r"^\d+\.\s", line):
		return True
	if re.match(r"^[—-]\s", line):
		return True
	if re.match(r"^>\s", line):
		return True
	return False


def collapse_multiple_blank_lines(text: str) -> str:
	lines = text.splitlines()
	compact = []
	blank_count = 0

	for line in lines:
		if line.strip() == "":
			blank_count += 1
			if blank_count > 2:
				continue
		else:
			blank_count = 0
		compact.append(line)

	return "\n".join(compact)


def finalize_structure(text: str) -> str:
	if not text:
		return ""
	return text if text.endswith("\n") else text + "\n"
