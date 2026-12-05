# DevBugger

DevBugger triages English-language MERN bug reports from GitHub and Stack Overflow. The current classifier uses keyword rules. Its time estimate is the average elapsed time among training reports from the same platform.

Use **Bug Analyser** to classify a report and estimate elapsed hours. Open **Model Performance** to see how often the classifier matched the reviewed labels and how far the time estimates were from the observed outcomes, overall and by platform.

## Run the app in VS Code

Open the DevBugger repository folder in VS Code and choose **Terminal → New Terminal**. If this is your first run on this computer, complete the [one-time setup](#one-time-setup) below. Otherwise, run this command in PowerShell from the repository root (the folder containing `app` and `project`).

```powershell
npm.cmd --prefix app start
```

The launcher builds the React interface and fits the estimators selected in the evaluation notebook. When the terminal prints **DevBugger is ready at http://127.0.0.1:8765**, [open DevBugger](http://127.0.0.1:8765). Keep the terminal open while using the app. Press **Ctrl+C** to stop it.

### Try the example

1. On the landing page, choose **Try this report** to open the bug analyser with the verified example filled in. Within the analyser, **Load example** loads the same report.
2. Choose **Analyse Bug** to see its category and the estimated elapsed time. The included GitHub example returns **API error** and **3,413.23 hours**.
3. Select a platform and enter a title, description, or both to analyze another report.

GitHub time runs from filing until an issue closes as completed. Stack Overflow time runs from posting a question until its accepted answer is posted. These estimates apply to reports that eventually reach the corresponding outcome. Both include waiting. The average absolute timing error was **5,556 hours** across the 139 held-out reports.

### One-time setup

Use Python 3.13 and Node.js 24 to match the project environment. Run these commands from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\project\requirements.txt
npm.cmd --prefix app ci
```

The launcher automatically uses the Python environment in `.venv`. After setup, use the start command above each time you want to run the app.

## Semester project and Assignment 3

The [final training and evaluation notebook](./project/main_model_training_and_evaluation.ipynb) compares classifiers and time estimators with the archived keyword rules, the majority category, the global mean and a per-platform mean. To reproduce the results offline, open the notebook in VS Code, select the project virtual environment as the kernel and run all cells with `project/` as the working directory. The notebook writes the model selections and held-out metrics used by the app to [evaluation.json](./project/evaluation.json).

The frozen dataset contains 800 reports. The current experiment uses 667 verified opening versions. We recovered 417 GitHub opening events and 250 Stack Overflow first revisions. The other 133 reports lack a verified original in the queried archive and are excluded. We retain original text spans that also appear in the published excerpt to avoid restoring removed material. Shared preprocessing strips redaction placeholders and computes all body features on the same 3,000-character window.

All three modeling notebooks read a [saved split by report ID](./project/devbugger_split.csv). It assigns 528 reports to training and 139 to testing. GitHub repositories stay together across partitions. Three AI reviewers independently relabeled disjoint batches of held-out filing excerpts without the original labels, repository metadata or model predictions. One report had insufficient evidence for a category and remains in the timing evaluation. The selected keyword classifier matched 125 of the 138 scored labels (90.58%).

The [filing excerpts and provenance](./project/devbugger_filings.csv) and [blinded labels](./project/devbugger_test_labels.csv) are versioned alongside the split. [recover_filings.py](./project/recover_filings.py) queries the public archives when preparing a new dataset version. [freeze_split.py](./project/freeze_split.py) reproduces the assignments from the frozen files. If the eligible cohort changes, review the new test IDs and their labels before rerunning the experiment.

Run the regression tests from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

| Project resource | What it contains |
| --- | --- |
| [React app and Python service](./app) | The browser interface, prediction code and local launcher. |
| [Dataset](./project/devbugger_dataset_800.csv) and [data dictionary](./project/devbugger_data_dictionary_800.csv) | The 800 reports and definitions for all 37 stored columns. |
| [Collection pipeline](./project/devbugger_pipeline_800.zip) | Frozen inputs and scripts for rebuilding the dataset. |
| [Data audit](./project/data_audit.ipynb) and [data preparation](./project/data_preparation.ipynb) | Checks on labels, timestamps and duplicates, followed by the early feature preparation exercise. |

The local PDFs in `project/output/pdf/` and the presentation in `project/output/slides/` document the original semester submission. The notebook and evaluation JSON above contain the revised results.
