import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import json_merge


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = json_merge.main(args)
    return code, out.getvalue(), err.getvalue()


class JsonMergeTests(unittest.TestCase):
    def test_sample_replace(self):
        code, out, err = run([str(ROOT / "samples" / "base.json"), str(ROOT / "samples" / "overlay.json")])
        self.assertEqual(code, 0)
        merged = json.loads(out)
        self.assertEqual(merged["retries"], 4)
        self.assertEqual(merged["sources"], ["payments"])
        self.assertEqual(merged["target"], {"format": "parquet", "schema": "curated", "table": "orders_v2"})
        self.assertEqual(merged["schedule"], "0 2 * * *")
        self.assertEqual(merged["tags"], {"env": "dev"})
        self.assertEqual(json.loads(err)["status"], "ok")

    def test_sample_concat(self):
        code, out, _ = run([
            "--arrays", "concat",
            str(ROOT / "samples" / "base.json"),
            str(ROOT / "samples" / "overlay.json"),
        ])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["sources"], ["orders", "customers", "payments"])

    def test_scalar_overlay_wins(self):
        self.assertEqual(json_merge.merge({"a": 1}, {"a": 2}, "replace"), {"a": 2})

    def test_type_change_replaces(self):
        self.assertEqual(json_merge.merge({"a": {"b": 1}}, {"a": [1]}, "concat"), {"a": [1]})

    def test_root_arrays_concat(self):
        self.assertEqual(json_merge.merge([1], [2, 3], "concat"), [1, 2, 3])

    def test_root_arrays_replace(self):
        self.assertEqual(json_merge.merge([1], [2], "replace"), [2])

    def test_null_overlay_wins(self):
        self.assertEqual(json_merge.merge({"a": 1}, {"a": None}, "replace"), {"a": None})

    def test_bad_indent(self):
        code, _, err = run(["--indent", "-1", str(ROOT / "samples" / "base.json"), str(ROOT / "samples" / "overlay.json")])
        self.assertEqual(code, 2)
        self.assertIn("--indent", err)

    def test_invalid_json(self):
        bad = ROOT / "tests" / "bad.json"
        bad.write_text("{", encoding="utf-8")
        try:
            code, _, err = run([str(bad), str(ROOT / "samples" / "overlay.json")])
        finally:
            bad.unlink()
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_missing_file(self):
        code, _, err = run([str(ROOT / "samples" / "missing.json"), str(ROOT / "samples" / "overlay.json")])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_cli_process(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "json_merge.py"),
                str(ROOT / "samples" / "base.json"),
                str(ROOT / "samples" / "overlay.json"),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(json.loads(proc.stdout)["pipeline"], "orders_daily")


if __name__ == "__main__":
    unittest.main()
