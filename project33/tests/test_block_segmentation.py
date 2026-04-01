import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cleaner.block_router import split_into_blocks


class BlockSegmentationTests(unittest.TestCase):
    def test_prose_paragraphs_split_by_blank_lines(self) -> None:
        text = "First paragraph line one.\nFirst paragraph line two.\n\nSecond paragraph starts here.\nStill second paragraph."
        blocks = split_into_blocks(text)

        self.assertEqual(len(blocks), 2)
        self.assertIn("First paragraph line one.", blocks[0])
        self.assertIn("Second paragraph starts here.", blocks[1])

    def test_poetry_stanzas_kept_in_single_block(self) -> None:
        poem = (
            "Senga aytar gapim bor\n"
            "Konglimda bir nido bor\n\n"
            "Tun jim, yulduzlar uygoq\n"
            "Yurakda hamon bahor"
        )
        blocks = split_into_blocks(poem)

        self.assertEqual(len(blocks), 1)
        self.assertIn("\n\n", blocks[0])
        self.assertGreaterEqual(len([line for line in blocks[0].splitlines() if line.strip()]), 4)

    def test_mixed_document_order_is_stable(self) -> None:
        text = (
            "# Heading\n\n"
            "Body paragraph first line.\nBody paragraph second line.\n\n"
            "Line one of poem\nLine two of poem\n\nLine three of poem\nLine four of poem\n\n"
            "[1] Author. 2020. Title."
        )
        blocks = split_into_blocks(text)

        self.assertEqual(len(blocks), 4)
        self.assertTrue(blocks[0].startswith("# Heading"))
        self.assertIn("Body paragraph first line.", blocks[1])
        self.assertIn("Line one of poem", blocks[2])
        self.assertIn("[1] Author. 2020. Title.", blocks[3])

    def test_crlf_and_extra_blank_lines_produce_no_empty_blocks(self) -> None:
        text = "First block\r\n\r\n\r\nSecond block\r\n\r\n\r\n\r\nThird block\r\n"
        blocks = split_into_blocks(text)

        self.assertEqual(blocks, ["First block", "Second block", "Third block"])


if __name__ == "__main__":
    unittest.main()
