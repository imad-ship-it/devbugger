"""Serving, input and published evaluation regression checks."""
import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, mean_absolute_error, root_mean_squared_error

from app.model import DevBugger
from app.server import AppServer
from project.experiment import DATASET, filing_inputs, load_reports, new_report_inputs


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = DevBugger()

    def test_published_metrics_match_served_models(self):
        test = load_reports().query("split == 'test'")
        x = filing_inputs(test)
        classified = test.Bug_Type.ne("Unclear")
        predictions = self.models.classifier.predict(x[classified])
        hours = self.models.regressor.predict(x)
        metrics = self.models.evaluation
        self.assertEqual(int(classified.sum()), metrics["classification_test_count"])
        self.assertAlmostEqual(accuracy_score(test.Bug_Type[classified], predictions), metrics["accuracy"])
        self.assertAlmostEqual(mean_absolute_error(test.resolution_hours, hours), metrics["mae"])
        self.assertAlmostEqual(root_mean_squared_error(test.resolution_hours, hours), metrics["rmse"])
        self.assertTrue(np.all(hours >= 0))

    def test_reordered_dataset_loads_same_example_and_predictions(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sorted.csv"
            pd.read_csv(DATASET).sort_values("row_id").to_csv(path, index=False)
            sorted_models = DevBugger(path)
        self.assertEqual(sorted_models.example, self.models.example)
        inputs = {k: self.models.example[k] for k in ("title", "body", "source")}
        self.assertEqual(sorted_models.predict(**inputs), self.models.predict(**inputs))

    def test_redaction_and_excerpt_parity(self):
        for body in ("Request [redacted] failed", "Request [REDACTED value] failed"):
            pd.testing.assert_frame_equal(new_report_inputs("Error", body, "GitHub"),
                                          new_report_inputs("Error", "Request failed", "GitHub"))
        data = new_report_inputs("Report", "x" * 3000 + " https://example.com", "Stack Overflow").iloc[0]
        self.assertEqual(data.body_len_chars, 3000)
        self.assertEqual(data.n_urls, 0)

    def test_api_rejects_reports_that_clean_to_empty(self):
        with AppServer(("127.0.0.1", 0), self.models) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for body in ("<!-- template -->", "![screenshot](example.png)", "[redacted]"):
                    conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
                    try:
                        conn.request("POST", "/api/predict", json.dumps({"title":"", "body":body, "source":"GitHub"}),
                                     {"Content-Type":"application/json"})
                        response = conn.getresponse()
                        self.assertEqual(response.status, 400)
                        self.assertIn("visible text", json.load(response)["error"])
                    finally:
                        conn.close()
            finally:
                server.shutdown()
                thread.join()
