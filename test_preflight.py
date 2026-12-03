import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from preflight import assess, load

DIR = Path(__file__).parent
PLAN = {"areas": [{"floor":"F1", "zone":"Gallery", "minimum":1, "required":["photo"]}]}
ROW = {"id":"one","floor":"F1","zone":"Gallery","modalities":["photo"]}


def with_rows(*rows):
    return assess(PLAN, {"surveys": list(rows)})


class CoverageTests(unittest.TestCase):
    def test_ready(self):
        self.assertEqual(with_rows(ROW)["status"], "READY")

    def test_empty_manifest(self):
        self.assertEqual(with_rows()["area_gaps"], 1)

    def test_duplicates_drop_all(self):
        actual = with_rows(ROW, dict(ROW, floor="F2"))
        self.assertEqual(actual["eligible"], 0)
        self.assertEqual(actual["rejected"][1]["reasons"], ["DUPLICATE_ID", "WRONG_FLOOR"])

    def test_floor_and_zone_are_distinct(self):
        actual = with_rows(dict(ROW, id="a", floor="F2"), dict(ROW, id="b", zone="Lobby"))
        self.assertEqual([r["reasons"] for r in actual["rejected"]],
                         [["WRONG_FLOOR"], ["UNKNOWN_ZONE"]])

    def test_missing_and_invalid_modalities(self):
        actual = with_rows(dict(ROW, id="a", modalities=[]),
                           dict(ROW, id="b", modalities=["photo", []]),
                           dict(ROW, id="c", modalities=["photo", "photo"]))
        self.assertEqual([r["reasons"] for r in actual["rejected"]],
            [["MISSING_MODALITIES"], ["INVALID_MODALITIES"], ["INVALID_MODALITIES"]])
        self.assertEqual(actual["rejected"][0]["missing"], ["photo"])

    def test_invalid_row_does_not_crash(self):
        self.assertEqual(with_rows(None, ROW)["status"], "REVIEW")

    def test_same_zone_name_on_other_floor(self):
        other = dict(PLAN["areas"][0], floor="F2")
        result = assess({"areas": PLAN["areas"]+[other]}, {"surveys": [ROW]})
        self.assertEqual([r["shortfall"] for r in result["coverage"]], [0, 1])

    def test_duplicate_area_and_boolean_quota_fail(self):
        for areas in [PLAN["areas"]*2, [dict(PLAN["areas"][0], minimum=True)], []]:
            with self.subTest(areas=areas), self.assertRaises(ValueError):
                assess({"areas": areas}, {"surveys":[]})

    def test_cli_demo_matches_committed_report(self):
        result = subprocess.run([sys.executable, str(DIR/"preflight.py"),
            str(DIR/"plan.json"), str(DIR/"surveys.json")],
            capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, (DIR/"report.json").read_text())
        self.assertEqual(json.loads(result.stdout)["eligible"], 3)

    def test_cli_rejects_invalid_json_or_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp)/"bad.json"
            for data in [b'{"surveys":[],"surveys":[]}', b'{"surveys":[NaN]}', b'\xff']:
                fixture.write_bytes(data)
                result = subprocess.run([sys.executable, str(DIR/"preflight.py"),
                    str(DIR/"plan.json"), str(fixture)], capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
