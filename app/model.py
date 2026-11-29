"""Fit and serve the estimators selected by the filing-time experiment."""
import json

from threadpoolctl import threadpool_limits

from project.experiment import DATASET, ROOT, filing_inputs, load_reports, new_report_inputs, selected_estimator


class DevBugger:
    def __init__(self, dataset=DATASET):
        self.evaluation = json.loads((ROOT / "evaluation.json").read_text(encoding="utf-8"))
        reports = load_reports(dataset)
        training = reports.loc[reports.split.eq("train")]
        held_out = reports.loc[reports.split.eq("test")].sort_values("row_id")
        if (len(training), len(held_out)) != (self.evaluation["train_count"], self.evaluation["test_count"]):
            raise ValueError("Run the final evaluation notebook for the current split.")
        inputs = filing_inputs(training)
        self.classifier = selected_estimator(self.evaluation["classifier"], regression=False)
        self.regressor = selected_estimator(self.evaluation["regressor"], regression=True)
        with threadpool_limits(limits=1):
            self.classifier.fit(inputs, training.Bug_Type)
            self.regressor.fit(inputs, training.resolution_hours)

        example = held_out.iloc[0]
        self.example = {"title": example.report_title, "body": example.body,
                        "source": example.source, "url": example.url}

    def predict(self, title, body, source):
        inputs = new_report_inputs(title, body, source)
        return {"bug_type": str(self.classifier.predict(inputs)[0]),
                "estimated_hours": float(self.regressor.predict(inputs)[0])}
