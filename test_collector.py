"""Offline checks for the GitHub collector shipped in the dataset archive."""
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch


ARCHIVE = Path(__file__).resolve().parent / "project" / "devbugger_pipeline_800.zip"


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = self.enterContext(tempfile.TemporaryDirectory())
        with zipfile.ZipFile(ARCHIVE) as archive:
            path = Path(archive.extract("github/fetch_github_issues.py", self.tmp))
        spec = importlib.util.spec_from_file_location("archived_collector", path)
        self.collector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.collector)
        self.collector.PLAN = [("api", "org/repo", "term", 1), ("auth", "org/repo", "term2", 1)]
        self.collector.PAUSE = 0
        self.collector.log = lambda message: None
        self.raw = path.parent / "raw_issues.json"
        self.raw.write_text('[{"html_url":"old","hints":["original_csv"]}]', encoding="utf-8")
        self.get = self.enterContext(patch.object(self.collector.requests, "get"))
        self.issue = {
            "html_url": "fresh", "number": 1, "repository_url": "https://api.github.com/repos/org/repo",
            "title": "new issue", "created_at": "2020-01-01", "closed_at": "2020-01-02",
        }

    def page(self, items):
        return Mock(status_code=200, json=lambda: {"items": items, "incomplete_results": False})

    def test_failed_run_preserves_prior_snapshot_and_reuses_good_page(self):
        original = self.raw.read_bytes()
        self.get.side_effect = [self.page([self.issue]), Mock(status_code=422, text="invalid query")]
        with self.assertRaises(RuntimeError):
            self.collector.main()
        self.assertEqual(self.raw.read_bytes(), original)

        self.get.side_effect = [self.page([self.issue])]
        self.collector.main()
        rows = {r["html_url"]: r for r in json.loads(self.raw.read_bytes())}
        self.assertEqual(set(rows), {"old", "fresh"})
        self.assertEqual(rows["old"]["hints"], ["original_csv"])
        self.assertEqual(rows["fresh"]["hints"], ["api", "auth"])
        self.assertEqual(self.get.call_count, 3)

    def test_successful_empty_search_preserves_prior_snapshot(self):
        original = self.raw.read_bytes()
        self.get.return_value = self.page([])
        self.collector.main()
        self.assertEqual(self.raw.read_bytes(), original)

    def test_incomplete_results_do_not_enter_cache_or_snapshot(self):
        original = self.raw.read_bytes()
        self.get.return_value = Mock(status_code=200, json=lambda: {"items": [], "incomplete_results": True})
        with self.assertRaises(RuntimeError):
            self.collector.main()
        self.assertEqual(self.raw.read_bytes(), original)
        self.assertEqual(list((self.raw.parent / "cache").iterdir()), [])

    def test_failed_recovery_preserves_prior_snapshot(self):
        original = self.raw.read_bytes()
        candidates = self.raw.with_name("candidates.csv")
        candidates.write_text("source,url,report_title,repository\nGitHub,fresh,first,org/repo\n"
                              "GitHub,missing,second,org/repo\n", encoding="utf-8")
        self.get.side_effect = [self.page([self.issue]), Mock(status_code=422, text="invalid query")]
        with self.assertRaises(RuntimeError):
            self.collector.recover(candidates)
        self.assertEqual(self.raw.read_bytes(), original)
