import unittest
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cleaner.block_router import classify_block, split_into_blocks
from cleaner.poetry_cleaner import clean_poetry_block, is_poetry_block
from main import clean_markdown
from validator.final_validator import detect_poetry_structure_loss, validate_final_output


class PoetryAwarePipelineTests(unittest.TestCase):
    def test_split_into_blocks_keeps_poetry_stanzas_together(self) -> None:
        poem = (
            "Birinchi satr\n"
            "Ikkinchi satr\n\n"
            "Uchinchi satr\n"
            "Tortinchi satr"
        )

        blocks = split_into_blocks(poem)
        self.assertEqual(len(blocks), 1)
        self.assertIn("\n\n", blocks[0])

    def test_is_poetry_block_detects_short_line_verse(self) -> None:
        block = "Senga aytar gapim bor\nKo'nglimda bir nido bor\nTun jim, yulduzlar uyg'oq\nYurakda hamon bahor"
        self.assertTrue(is_poetry_block(block))
        self.assertEqual(classify_block(block), "poetry")

    def test_clean_poetry_preserves_line_and_stanza_breaks(self) -> None:
        poetry = "  Birinchi satr   \nIkkinchi satr\n\n  Uchinchi satr  \nTo'rtinchi satr  "
        cleaned = clean_poetry_block(poetry)

        self.assertIn("Birinchi satr\nIkkinchi satr\n\nUchinchi satr\nTo'rtinchi satr", cleaned)
        self.assertEqual(cleaned.count("\n\n"), 1)

    def test_clean_markdown_routes_mixed_blocks(self) -> None:
        text = (
            "# Sarlavha\n\n"
            "Bu  oddiy   matn  <b>tozalash</b>  uchun.\n"
            "Unda  ortiqcha   bo'shliqlar bor.\n\n"
            "Senga aytar gapim bor\n"
            "Ko'nglimda bir nido bor\n"
            "Tun jim, yulduzlar uyg'oq\n"
            "Yurakda hamon bahor\n"
        )

        cleaned = clean_markdown(text)
        blocks = split_into_blocks(cleaned)

        self.assertEqual(classify_block(blocks[0]), "heading")
        self.assertIn("Bu oddiy matn tozalash uchun.", blocks[1])
        self.assertEqual(classify_block(blocks[2]), "poetry")
        self.assertGreaterEqual(len(blocks[2].splitlines()), 3)

    def test_prose_cleanup_remains_active(self) -> None:
        prose = "Bu <i>matn</i>  sinov uchun.\n\nhttps://example.com"
        cleaned = clean_markdown(prose)

        self.assertIn("Bu matn sinov uchun.", cleaned)
        self.assertNotIn("https://example.com", cleaned)

    def test_prose_cleanup_removes_biblio_header_lines(self) -> None:
        text = (
            "*Арриан.* Поход Александра. М.: изд-во АН, 1962. 128-бет.\n"
            "*<sup>2</sup> *Курций Руф.* История Александра Македонского. 269-бет.\n"
            "\n"
            "Бу асосий матн қолиши керак."
        )

        cleaned = clean_markdown(text)
        self.assertNotIn("*Арриан.*", cleaned)
        self.assertNotIn("Поход Александра", cleaned)
        self.assertNotIn("Курций Руф", cleaned)
        self.assertIn("Бу асосий матн қолиши керак.", cleaned)

    def test_final_validator_flags_poetry_collapse(self) -> None:
        original = (
            "Senga aytar gapim bor\n"
            "Ko'nglimda bir nido bor\n"
            "Tun jim, yulduzlar uyg'oq\n"
            "Yurakda hamon bahor\n"
        )
        collapsed = "Senga aytar gapim bor Ko'nglimda bir nido bor Tun jim, yulduzlar uyg'oq Yurakda hamon bahor"

        self.assertTrue(detect_poetry_structure_loss(original, collapsed))
        result = validate_final_output(original, collapsed)
        self.assertEqual(result["status"], "review")
        self.assertIn("possible_poetry_structure_loss", result["flags"])


if __name__ == "__main__":
    unittest.main()
