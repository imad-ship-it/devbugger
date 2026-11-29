"""Shared training and serving inputs for the verified opening-version cohort."""
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, RegressorMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.svm import SVC, SVR
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

if __package__:
    from .keyword_rules import propose_label
else:
    from keyword_rules import propose_label

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "devbugger_dataset_800.csv"
SEED = 42


CODE_FENCE = re.compile(r"```.*?```", re.S)
URL_RE = re.compile(r"https?://\S+")
STACK_RE = re.compile(r"^\s*at\s+\S.*:\d+(?::\d+)?\)?\s*$|Traceback \(most recent call last\)", re.M)
ERRCODE_RE = re.compile(r"\b(?:ECONN[A-Z]+|ENOTFOUND|ETIMEDOUT|ETIMEOUT|EPIPE|EADDRINUSE|EACCES|EPERM|ENOENT|EAI_AGAIN|EHOSTUNREACH|ENETUNREACH|ERR_[A-Z0-9_]+)\b")
HTTP_RE = re.compile(
    r"(?:status(?: code)?|http|response|error|code)\D{0,12}\b([45]\d\d)\b"
    r"|\b[45]\d\d\s+(?:unauthorized|forbidden|not found|bad request|internal server error|bad gateway|"
    r"service unavailable|gateway time-?out|payload too large|too many requests|method not allowed)", re.I)
VERSION_RE = re.compile(r"\b\d+\.\d+\.\d+\b|\bversion\b", re.I)
REPRO_RE = re.compile(r"steps? to reproduce|to reproduce|reproduc|codesandbox|stackblitz|jsfiddle|minimal (?:example|repro)|\brepro\b", re.I)


counts = ["title_len_words", "body_len_chars", "n_code_blocks", "n_urls"]
flags = ["has_stack_trace", "has_error_code", "has_http_status", "has_version_info", "has_repro_steps"]


def preprocessing(regression):
    cat = ["source", "Bug_Type"] if regression else ["source"]
    return ColumnTransformer([
        ("text", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=5000,
                                 sublinear_tf=True), "text"),
        ("categorical", make_pipeline(SimpleImputer(strategy="constant", fill_value="Unknown"),
                                      OneHotEncoder(handle_unknown="ignore")), cat),
        ("counts", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), counts),
        ("flags", SimpleImputer(strategy="most_frequent"), flags),
    ], sparse_threshold=1.0)

def hours_from_log(values):
    return np.maximum(0.0, np.expm1(values))


def selected_estimator(spec, *, regression):
    """Recreate the exact fold-tested estimator from its saved selection."""
    name = spec["name"]
    baselines = ({"Source mean": SourceMeanRegressor(), "Global mean": DummyRegressor(strategy="mean")}
                 if regression else {"Rules": KeywordClassifier(), "Majority": DummyClassifier(strategy="most_frequent")})
    if name in baselines:
        return baselines[name]
    candidates = regressor_candidates() if regression else classifier_candidates()
    estimator = next(model for key, model, _ in candidates if key == name).set_params(**spec["params"])
    if regression:
        estimator = TransformedTargetRegressor(regressor=estimator, func=np.log1p, inverse_func=hours_from_log)
    return make_pipeline(preprocessing(False), estimator)


REDACTION = re.compile(r"\[\s*redacted\b[^\]\n]*\]|<\s*redacted\b[^>\n]*>|\{\s*redacted\s*\}|\bredacted\b", re.I)
COMMENTS = re.compile(r"<!--.*?(?:-->|$)", re.S)
IMAGES = re.compile(r"!\[[^\]]*\]\([^)]*\)")
NOISE = re.compile(r"https?://\S+|(?:[A-Za-z]:\\|/home/|/Users/)\S+|:\d+:\d+\b")
SOURCES = ("GitHub", "Stack Overflow")


def clean_markdown(value):
    value = COMMENTS.sub(" ", value.replace("\r\n", "\n").replace("\r", "\n"))
    value = IMAGES.sub(" ", value)
    value = REDACTION.sub("", value)
    value = re.sub(r"[ \t]+", " ", value)
    return re.sub(r"\n{3,}", "\n\n", value).strip()


def report_features(title, body, source):
    if source not in SOURCES:
        raise ValueError("Choose GitHub or Stack Overflow as the report source.")
    title = clean_markdown(title)
    # The frozen collection publishes up to 3,000 body characters per report.
    body = clean_markdown(body)[:3000].rstrip()
    if not (title or body):
        raise ValueError("Enter a report title or description containing visible text.")
    full_text = title + "\n" + body
    return {
        "title": title, "body": body, "source": source,
        "text": NOISE.sub(" ", title + " " + body),
        "title_len_words": len(title.split()), "body_len_chars": len(body),
        "n_code_blocks": len(CODE_FENCE.findall(body)), "n_urls": len(URL_RE.findall(body)),
        "has_stack_trace": int(bool(STACK_RE.search(body))),
        "has_error_code": int(bool(ERRCODE_RE.search(full_text))),
        "has_http_status": int(bool(HTTP_RE.search(full_text))),
        "has_version_info": int(bool(VERSION_RE.search(body))),
        "has_repro_steps": int(bool(REPRO_RE.search(body))),
    }


def new_report_inputs(title, body, source):
    return pd.DataFrame([report_features(title, body, source)])


def filing_inputs(reports):
    columns = reports[["report_title", "body", "source"]].fillna("")
    return pd.DataFrame([report_features(*row) for row in columns.itertuples(index=False, name=None)],
                        index=reports.index)


def load_reports(dataset=DATASET):
    """Join all frozen tables by stable ID and hide later text from every modeling caller."""
    raw = pd.read_csv(dataset).drop(columns=["report_title", "body"])
    filings = pd.read_csv(ROOT / "devbugger_filings.csv", keep_default_na=False)
    splits = pd.read_csv(ROOT / "devbugger_split.csv")
    labels = pd.read_csv(ROOT / "devbugger_test_labels.csv")
    ids = set(raw.row_id)
    if ids != set(filings.row_id) or ids != set(splits.row_id):
        raise ValueError("Dataset, filings and split must contain exactly the same report IDs.")
    reports = raw.merge(filings, on="row_id", validate="one_to_one").merge(
        splits, on="row_id", validate="one_to_one").sort_values("row_id").reset_index(drop=True)
    if not reports.split.isin(["train", "test", "excluded"]).all():
        raise ValueError("Invalid split assignment.")
    recovered = reports.filing_status.isin(["github_opened", "stackoverflow_revision_1"])
    if not recovered.equals(reports.split.ne("excluded")):
        raise ValueError("Every eligible report needs an original filing.")
    test = reports.split.eq("test")
    if set(reports.loc[test, "row_id"]) != set(labels.row_id) or not labels.row_id.is_unique:
        raise ValueError("Each held-out report needs one independent review.")
    categories = set(reports.loc[reports.split.eq("train"), "Bug_Type"])
    if not labels.label.isin(categories | {"Unclear"}).all():
        raise ValueError("Unknown blind-review category.")
    reports.loc[test, "Bug_Type"] = reports.loc[test, "row_id"].map(labels.set_index("row_id").label)
    gh = reports.loc[reports.source.eq("GitHub")]
    if set(gh.loc[gh.split.eq("train"), "repository"].str.casefold()) & set(
        gh.loc[gh.split.eq("test"), "repository"].str.casefold()
    ):
        raise ValueError("A GitHub repository occurs in both training and test data.")
    return reports


class KeywordClassifier(ClassifierMixin, BaseEstimator):
    def fit(self, X, y):
        self.classes_ = np.unique(y)
        return self

    def predict(self, X):
        return np.asarray([propose_label(title, body[:2000])[0]
                           for title, body in X[["title", "body"]].itertuples(index=False, name=None)])


class SourceMeanRegressor(RegressorMixin, BaseEstimator):
    def fit(self, X, y):
        hours = np.asarray(y, dtype=float)
        self.source_means_ = pd.Series(hours).groupby(np.asarray(X["source"])).mean().to_dict()
        self.global_mean_ = float(hours.mean())
        return self

    def predict(self, X):
        return X["source"].map(self.source_means_).fillna(self.global_mean_).to_numpy()




def classifier_candidates():
    return [
        ("Logistic", LogisticRegression(max_iter=1500, class_weight="balanced", random_state=SEED), {"C":[0.5, 1, 4, 16]}),
        ("KNN", KNeighborsClassifier(metric="cosine", algorithm="brute"), {"n_neighbors":[5, 15], "weights":["uniform","distance"]}),
        ("Tree", DecisionTreeClassifier(class_weight="balanced", random_state=SEED), {"max_depth":[10,None],"min_samples_split":[2,8]}),
        ("Forest", RandomForestClassifier(class_weight="balanced", random_state=SEED, n_jobs=1), {"n_estimators":[60,120],"max_depth":[20,None]}),
        ("SVM", SVC(class_weight="balanced",random_state=SEED), {"C":[1,10],"kernel":["linear","rbf"]}),
    ]


def regressor_candidates():
    return [
        ("Linear", LinearRegression(), {}),
        ("KNN", KNeighborsRegressor(metric="cosine", algorithm="brute"), {"n_neighbors":[5,15],"weights":["uniform","distance"]}),
        ("Tree", DecisionTreeRegressor(random_state=SEED), {"max_depth":[5,None],"min_samples_leaf":[2,8]}),
        ("Forest", RandomForestRegressor(random_state=SEED,n_jobs=1,max_features=0.15), {"n_estimators":[60,120],"max_depth":[8,None]}),
        ("SVR", SVR(kernel="rbf"), {"C":[1,10],"epsilon":[0.1,0.5]}),
    ]
