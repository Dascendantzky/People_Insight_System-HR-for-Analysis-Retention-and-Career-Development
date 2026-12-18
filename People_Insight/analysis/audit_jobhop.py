"""Compare train/test overlap for the exported People Insights career rankings."""

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd


def load_experiences(path):
    return pd.read_parquet(path, columns=["resume_id", "matched_code", "start_date", "end_date"])


def parse_quarter(series):
    quarter = series.str.extract(r"Q([1-4])\s+(\d{4})").astype(float)
    return quarter[1] * 4 + quarter[0] - 1


def transitions(experiences, code_index):
    jobs = experiences.assign(
        start=parse_quarter(experiences.start_date), end=parse_quarter(experiences.end_date)
    ).dropna(subset=["start"])
    jobs = jobs.sort_values(["resume_id", "start", "end"], kind="stable")
    source = jobs.matched_code.map(code_index)
    target = jobs.groupby("resume_id").matched_code.shift(-1).map(code_index)
    valid = source.notna() & target.notna() & source.ne(target)
    return jobs.loc[valid, "resume_id"], source[valid].to_numpy(int), target[valid].to_numpy(int)


def metrics(reciprocal_rank, mask):
    scores = reciprocal_rank[mask]
    return {
        "n": len(scores),
        "mrr10": round(float(scores.mean()), 6) if len(scores) else None,
        "hit10": round(float((scores > 0).mean()), 6) if len(scores) else None,
    }


def audit(data, train, test):
    code_index = {row[0]: i for i, row in enumerate(data["occ"])}
    n = len(code_index)
    _, train_src, train_tgt = transitions(train, code_index)
    test_ids, test_src, test_tgt = transitions(test, code_index)
    if not np.array_equal(np.bincount(train_src, minlength=n), [row[3] for row in data["occ"]]):
        raise ValueError("Frekuensi okupasi asal pada train berbeda dari ekspor yang digunakan website.")
    shared_ids = pd.Index(train.resume_id.unique()).intersection(test.resume_id.unique())
    shared_pairs = np.unique(train_src * n + train_tgt)
    seen_pair = np.isin(test_src * n + test_tgt, shared_pairs)
    seen_resume = test_ids.isin(shared_ids).to_numpy()
    slices = {
        "all": np.ones(len(test_src), dtype=bool),
        "without_shared_ids": ~seen_resume,
        "without_seen_pairs": ~seen_pair,
        "seen_pairs_only": seen_pair,
    }
    comparisons = {}
    for mode, rankings in data["rec"].items():
        lookup = {(i, entry[0]): 1 / rank for i, row in enumerate(rankings) for rank, entry in enumerate(row, 1)}
        scores = np.fromiter((lookup.get(pair, 0.0) for pair in zip(test_src, test_tgt)), dtype=float)
        comparisons[mode] = {key: metrics(scores, mask) for key, mask in slices.items()}
    return {
        "train_count": len(train_src),
        "test_count": len(test_src),
        "shared_resume_ids": len(shared_ids),
        "shared_pairs": len(np.intersect1d(shared_pairs, test_src * n + test_tgt)),
        "popularity_counts": np.bincount(train_tgt, minlength=n).tolist(),
        "comparisons": comparisons,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--test", type=Path, required=True)
    parser.add_argument("--demo", type=Path, default=Path("demo_transisi_karier.html"))
    args = parser.parse_args()
    match = re.search(r"window\.__DATA__=(.*?);?</script>", args.demo.read_text())
    data = json.loads(match.group(1).rstrip(";"))
    print(json.dumps(audit(data, load_experiences(args.train), load_experiences(args.test)), separators=(",", ":")))


if __name__ == "__main__":
    main()
