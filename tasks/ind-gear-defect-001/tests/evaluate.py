"""Strict offline evaluator for a single integer count."""
import argparse
import json
from pathlib import Path


def one_count(pairs):
    if len(pairs) != 1 or pairs[0][0] != "count":
        raise ValueError("expected exactly one count")
    return dict(pairs)


def read_count(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected regular file")
    data = json.loads(path.read_bytes().decode("utf-8"), object_pairs_hook=one_count)
    if type(data) is not dict or type(data["count"]) is not int or data["count"] < 0:
        raise ValueError("expected nonnegative integer")
    return data["count"]


def grade(key, prediction):
    expected = read_count(key)
    try:
        actual = read_count(prediction)
    except (OSError, ValueError, RecursionError, OverflowError, TypeError):
        return {"reward": 0, "reason": "missing or invalid answer"}
    if actual != expected:
        return {"reward": 0, "reason": "count mismatch"}
    return {"reward": 1, "reason": "exact match"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("gt", "pred", "report", "reward"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = grade(args.gt, args.pred)
    for path, value in ((args.report, report), (args.reward, report["reward"])):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value) + "\n", encoding="utf-8")
    print(json.dumps(report))
