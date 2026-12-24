import csv
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from markov_analysis import (
    analyze_group,
    build_transition_audit,
    read_input,
    run,
)


class MarkovAnalysisTests(unittest.TestCase):
    def make_rows(self):
        return pd.DataFrame(
            [
                {
                    "timestamp": timestamp,
                    "timestamp_parsed": pd.Timestamp(timestamp),
                    "session_id": "S1",
                    "location_id": "L01",
                    "time_slot": "Morning",
                    "sequence": sequence,
                    "status": status,
                }
                for sequence, status, timestamp in [
                    (1, "Good", "2026-12-10 10:42:00"),
                    (2, "Fair", "2026-12-10 10:42:01"),
                    (3, "Weak", "2026-12-10 10:42:45.627"),
                ]
            ]
        )

    def write_input(self, path, sequences):
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "timestamp", "session_id", "location_id", "time_slot",
                    "sequence", "status", "target",
                ],
            )
            writer.writeheader()
            for sequence in sequences:
                writer.writerow(
                    {
                        "timestamp": "2026-12-10 10:42:00",
                        "session_id": "S1",
                        "location_id": "L01",
                        "time_slot": "Morning",
                        "sequence": sequence,
                        "status": "Good",
                        "target": "Internet",
                    }
                )

    def test_excludes_transitions_across_abnormal_timestamp_gaps(self):
        rows = self.make_rows()
        audit = build_transition_audit(rows)
        result = analyze_group(rows, audit)

        self.assertEqual(result["n_transitions"], 1)
        self.assertEqual(audit["decision"].tolist(), [
            "INCLUDED",
            "EXCLUDED_TIMESTAMP_GAP_GT_1_5S",
        ])
        self.assertEqual(result["counts"][0][1], 1)
        self.assertEqual(result["counts"][1][2], 0)

    def test_read_input_rejects_fractional_and_duplicate_sequences(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "input.csv"
            for sequences, message in [
                (["1.5"], "sequence phải chứa số nguyên"),
                (["1", "1"], "Trùng sequence"),
            ]:
                with self.subTest(sequences=sequences):
                    self.write_input(input_path, sequences)
                    with self.assertRaisesRegex(ValueError, message):
                        read_input(input_path)

    def test_run_creates_a_new_output_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "input.csv"
            output_dir = Path(temp_dir) / "new-results"
            self.write_input(input_path, ["1", "2"])

            run(input_path, output_dir)

            self.assertTrue((output_dir / "markov_timestamp_transition_audit.csv").exists())
            self.assertTrue((output_dir / "markov_data_quality.csv").exists())


if __name__ == "__main__":
    unittest.main()
