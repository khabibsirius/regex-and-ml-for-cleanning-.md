import re
from pathlib import Path

import config
from cleaner.artifact_cleaner import apply_artifact_patterns, clean_artifacts
from cleaner.basic_cleaner import apply_basic_patterns, clean_basic
from cleaner.block_router import classify_block, merge_blocks, split_into_blocks
from cleaner.poetry_cleaner import clean_poetry_block
from cleaner.structure_cleaner import normalize_structure
from utils.file_io import build_output_path, get_md_files, read_text_file, write_text_file
from utils.logger import (
    log_error,
    log_file_result,
    log_file_start,
    log_pipeline_start,
    log_pipeline_summary,
    setup_logger,
)
from utils.metrics import build_metrics, merge_metrics_with_validation
from validator.final_validator import validate_final_output
from validator.validator import validate_cleaning


def main() -> None:
    input_dir = config.get_input_dir()
    output_dir = config.get_output_dir()
    run_pipeline(input_dir, output_dir)


def run_pipeline(input_dir: Path, output_dir: Path) -> list[dict]:
    logger = setup_logger(config.get_log_dir() / "pipeline.log")
    log_pipeline_start(logger, input_dir)

    files = get_md_files(input_dir, config.get_supported_extensions())
    results = []

    for file_path in files:
        log_file_start(logger, file_path)
        try:
            result = process_file(file_path, output_dir)
            results.append(result)
            log_file_result(logger, file_path, result)
        except Exception as error:
            log_error(logger, file_path, error)
            results.append(
                {
                    "file": str(file_path),
                    "status": "error",
                    "error": str(error),
                }
            )

    print_pipeline_summary(results)
    log_pipeline_summary(
        logger,
        {
            "total": len(results),
            "cleaned": sum(1 for r in results if r.get("status") == "cleaned"),
        },
    )

    return results


def process_file(file_path: Path, output_dir: Path) -> dict:
    original_text = read_text_file(file_path)
    cleaned_text = clean_markdown(original_text)

    validation = validate_file(original_text, cleaned_text)
    final_validation = validate_final_output(original_text, cleaned_text)

    output_path = save_cleaned_file(file_path, cleaned_text, output_dir)
    metrics = build_metrics(original_text, cleaned_text)
    report = merge_metrics_with_validation(metrics, validation)

    result_status = "cleaned"
    if validation.get("status") != "cleaned" or final_validation.get("status") != "safe":
        result_status = "review"

    return {
        "file": str(file_path),
        "output": str(output_path),
        "status": result_status,
        "validation": validation,
        "final_validation": final_validation,
        "metrics": report,
    }


def clean_markdown(text: str) -> str:
    blocks = split_into_blocks(text)
    if not blocks:
        return ""

    cleaned_blocks = []
    for block in blocks:
        block_type = classify_block(block)
        cleaned_blocks.append(clean_block_by_type(block, block_type))

    return merge_blocks(cleaned_blocks)


def clean_block_by_type(block: str, block_type: str) -> str:
    if block_type == "poetry":
        return clean_poetry_block(block)
    if block_type == "heading":
        return clean_heading_block(block)
    if block_type == "metadata":
        return clean_metadata_block(block)
    return clean_prose_block(block)


def clean_prose_block(block: str) -> str:
    text = clean_basic(block)
    text = apply_basic_patterns(
        text,
        [re.compile(p, flags=re.IGNORECASE | re.MULTILINE) for p in config.get_basic_patterns()],
    )
    text = clean_artifacts(text)
    text = apply_artifact_patterns(
        text,
        [re.compile(p, flags=re.IGNORECASE | re.MULTILINE) for p in config.get_artifact_patterns()],
    )
    text = normalize_structure(text)
    return text.strip("\n")


def clean_heading_block(block: str) -> str:
    text = clean_basic(block)
    text = clean_artifacts(text)
    return normalize_structure(text).strip("\n")


def clean_metadata_block(block: str) -> str:
    text = clean_basic(block)
    text = clean_artifacts(text)
    return text.strip("\n")


def validate_file(original_text: str, cleaned_text: str) -> dict:
    result = validate_cleaning(original_text, cleaned_text)
    thresholds = config.get_validation_thresholds()

    if len(cleaned_text.strip()) < thresholds["min_chars"]:
        result["status"] = "review"
        if "too_short_after_cleaning" not in result["flags"]:
            result["flags"].append("too_short_after_cleaning")

    if result["removed_ratio"] > thresholds["max_removed_ratio"]:
        result["status"] = "review"
        if "too_much_content_removed" not in result["flags"]:
            result["flags"].append("too_much_content_removed")

    return result


def save_cleaned_file(file_path: Path, cleaned_text: str, output_dir: Path) -> Path:
    output_path = build_output_path(config.get_input_dir(), file_path, output_dir)
    write_text_file(output_path, cleaned_text)
    return output_path


def print_pipeline_summary(results: list[dict]) -> None:
    total = len(results)
    cleaned = sum(1 for item in results if item.get("status") == "cleaned")
    review = sum(1 for item in results if item.get("status") == "review")
    errors = sum(1 for item in results if item.get("status") == "error")

    print("Pipeline summary")
    print(f"Total files: {total}")
    print(f"Cleaned: {cleaned}")
    print(f"Review: {review}")
    print(f"Errors: {errors}")


if __name__ == "__main__":
    main()
