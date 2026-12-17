from pathlib import Path
import unittest

from data import load_usage, summarize


class DataHandlingTests(unittest.TestCase):
    def write_json(self, directory, content):
        path = Path(directory) / "sample.json"
        path.write_text(content, encoding="utf-8")
        return path

    def test_duplicate_and_invalid_rows_are_reported_and_excluded(self):
        import tempfile
        content = '''[
          {"date":"2026-01-01","service":"api","region":"x","requests":10,"errors":1,"cost_usd":2,"p95_ms":10},
          {"date":"2026-01-01","service":"API","region":"x","requests":10,"errors":1,"cost_usd":2,"p95_ms":10},
          {"date":"2026-01-02","service":"bad","region":"x","requests":5,"errors":0,"cost_usd":-1,"p95_ms":10}
        ]'''
        with tempfile.TemporaryDirectory() as directory:
            result = load_usage(self.write_json(directory, content))
        self.assertEqual(len(result["records"]), 1)
        self.assertEqual({issue["type"] for issue in result["issues"]}, {"duplicate", "invalid_record"})
        self.assertEqual(summarize(result)["kpis"]["total_requests"], 10)

    def test_missing_optional_latency_keeps_usage_and_reports_issue(self):
        import tempfile
        content = '''[{"date":"2026-01-01","service":"api","region":"x","requests":10,"errors":1,"cost_usd":2,"p95_ms":null}]'''
        with tempfile.TemporaryDirectory() as directory:
            result = load_usage(self.write_json(directory, content))
        self.assertEqual(len(result["records"]), 1)
        self.assertEqual(result["issues"][0]["type"], "missing_optional")

    def test_invalid_json_is_not_hidden(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("not json", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_usage(path)


if __name__ == "__main__":
    unittest.main()

