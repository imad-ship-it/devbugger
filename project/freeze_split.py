"""Write the versioned experiment assignments for the recovered opening records."""
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parent


def assignments(reports, filings):
    cohort = reports.merge(filings[["row_id", "filing_status"]], on="row_id",
                           validate="one_to_one", how="left").sort_values("row_id")
    if cohort.filing_status.isna().any():
        raise ValueError("Each report must have an explicit recovery status.")
    eligible = cohort.loc[cohort.filing_status.ne("original_unavailable")]
    strata = eligible.source + "|" + eligible.Bug_Type
    groups = ("so:" + eligible.row_id.astype(str)).where(
        eligible.source.eq("Stack Overflow"), "github:" + eligible.repository.str.casefold())
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    train, test = next(splitter.split(eligible, strata, groups))
    split = cohort[["row_id"]].copy()
    split["split"] = "excluded"
    split.loc[eligible.index[train], "split"] = "train"
    split.loc[eligible.index[test], "split"] = "test"
    return split


if __name__ == "__main__":
    split = assignments(pd.read_csv(ROOT / "devbugger_dataset_800.csv"),
                        pd.read_csv(ROOT / "devbugger_filings.csv"))
    with NamedTemporaryFile(mode="w", newline="", encoding="utf-8", dir=ROOT, delete=False) as out:
        split.to_csv(out, index=False, lineterminator="\n")
    Path(out.name).replace(ROOT / "devbugger_split.csv")
