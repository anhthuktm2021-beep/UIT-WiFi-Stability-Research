from datetime import datetime, timedelta
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from markov_analysis import analyze_group


class AnalyzeGroupTests(unittest.TestCase):
    def test_excludes_transitions_across_abnormal_timestamp_gaps(self):
        start = datetime(2026, 12, 10, 10, 42, 0)
        rows = [
            {
                "session_id": "S1",
                "sequence": sequence,
                "status": status,
                "_timestamp": start + timedelta(seconds=offset),
            }
            for sequence, status, offset in [
                (1, "Good", 0),
                (2, "Fair", 1),
                (3, "Weak", 45.627),
            ]
        ]

        result = analyze_group(rows)

        self.assertEqual(result["n_transitions"], 1)
        self.assertEqual(result["n_timestamp_gaps"], 1)
        self.assertEqual(result["counts"][0][1], 1)
        self.assertEqual(result["counts"][1][2], 0)


if __name__ == "__main__":
    unittest.main()
