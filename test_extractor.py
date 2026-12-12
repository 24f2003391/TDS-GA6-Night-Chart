import json
import tempfile
import unittest
from pathlib import Path

from extractor import extract_structured
from validator import validate


class ExtractorTests(unittest.TestCase):
    def test_extracts_date_value_mapping_from_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "network_000.json").write_text(json.dumps({
                "body": json.dumps({"series": [{"data": [
                    {"label": "D01", "value": 1200},
                    {"label": "D02", "value": 1400},
                ]}]})
            }), encoding="utf-8")
            result = extract_structured(folder)
            self.assertEqual(result["status"], "candidate_found")
            self.assertEqual(result["values"], {"D01": 1200, "D02": 1400})

    def test_extracts_tooltip_pairs(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "tooltips.json").write_text(json.dumps([
                {"tooltip": ["D01", "Revenue: $1,200"]},
                {"tooltip": ["D02", "Revenue: $1,400"]},
            ]), encoding="utf-8")
            result = extract_structured(folder)
            self.assertEqual(result["values"], {"D01": 1200, "D02": 1400})

    def test_validator_rejects_non_integer_values(self):
        ok, errors = validate({"D01": 12.5})
        self.assertFalse(ok)
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
