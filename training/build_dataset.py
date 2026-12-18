import argparse
import json
import random
import sys
from pathlib import Path


VALID_ROLES = {"system", "user", "assistant"}


def load_records(paths):
    records = []
    seen = set()
    duplicates = 0
    for path in paths:
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            messages = item.get("messages") if isinstance(item, dict) else None
            if not isinstance(messages, list) or not messages:
                raise ValueError(f"{path}:{line_number}: messages must be a non-empty array")
            roles = set()
            for index, message in enumerate(messages):
                if not isinstance(message, dict):
                    raise ValueError(f"{path}:{line_number}: message {index} must be an object")
                role, content = message.get("role"), message.get("content")
                if role not in VALID_ROLES:
                    raise ValueError(f"{path}:{line_number}: unsupported role {role!r}")
                if not isinstance(content, str) or not content.strip():
                    raise ValueError(f"{path}:{line_number}: message {index} has empty content")
                roles.add(role)
            if "user" not in roles or "assistant" not in roles:
                raise ValueError(f"{path}:{line_number}: record needs user and assistant messages")
            key = json.dumps(item, ensure_ascii=False, sort_keys=True)
            if key in seen:
                duplicates += 1
                continue
            seen.add(key)
            records.append(item)
    return records, duplicates


def main():
    parser = argparse.ArgumentParser(
        description="Merge, deduplicate and split OMNIX JSONL chat datasets."
    )
    parser.add_argument("inputs", nargs="+", type=Path, help="Input JSONL files")
    parser.add_argument("--output-dir", type=Path, default=Path("training/output"))
    parser.add_argument("--eval-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if not 0 <= args.eval_ratio < 1:
        parser.error("--eval-ratio must be between 0 (inclusive) and 1 (exclusive)")
    missing = [path for path in args.inputs if not path.is_file()]
    if missing:
        parser.error("Input file not found: " + ", ".join(str(path) for path in missing))

    try:
        records, duplicates = load_records(args.inputs)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if not records:
        print("ERROR: no valid records found", file=sys.stderr)
        return 2

    random.Random(args.seed).shuffle(records)
    eval_count = int(len(records) * args.eval_ratio)
    if args.eval_ratio > 0 and len(records) > 1:
        eval_count = max(1, eval_count)
    evaluation = records[:eval_count]
    training = records[eval_count:]

    args.output_dir.mkdir(parents=True, exist_ok=True)
    train_path = args.output_dir / "train.jsonl"
    eval_path = args.output_dir / "eval.jsonl"

    def write(path, items):
        path.write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items),
            encoding="utf-8",
        )

    write(train_path, training)
    write(eval_path, evaluation)
    print(f"Unique records: {len(records)}")
    print(f"Duplicates skipped: {duplicates}")
    print(f"Training records: {len(training)} -> {train_path}")
    print(f"Evaluation records: {len(evaluation)} -> {eval_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
