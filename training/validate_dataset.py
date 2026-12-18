import argparse
import hashlib
import json
import sys
from pathlib import Path


VALID_ROLES = {"system", "user", "assistant"}


def validate(path: Path) -> int:
    seen = set()
    errors = 0
    records = 0

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        print(f"ERROR: cannot read {path}: {exc}")
        return 2

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        records += 1
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            print(f"Line {line_number}: invalid JSON: {exc}")
            errors += 1
            continue

        messages = item.get("messages") if isinstance(item, dict) else None
        if not isinstance(messages, list) or not messages:
            print(f"Line {line_number}: 'messages' must be a non-empty array")
            errors += 1
            continue

        roles = set()
        valid_record = True
        for index, message in enumerate(messages):
            if not isinstance(message, dict):
                print(f"Line {line_number}, message {index}: expected an object")
                errors += 1
                valid_record = False
                continue
            role = message.get("role")
            content = message.get("content")
            if role not in VALID_ROLES:
                print(f"Line {line_number}, message {index}: invalid role {role!r}")
                errors += 1
                valid_record = False
            else:
                roles.add(role)
            if not isinstance(content, str) or not content.strip():
                print(f"Line {line_number}, message {index}: content must be non-empty text")
                errors += 1
                valid_record = False

        if "user" not in roles or "assistant" not in roles:
            print(f"Line {line_number}: each record needs at least one user and assistant message")
            errors += 1
            valid_record = False

        if valid_record:
            canonical = json.dumps(item, ensure_ascii=False, sort_keys=True)
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if digest in seen:
                print(f"Line {line_number}: duplicate record")
                errors += 1
            seen.add(digest)

    print(f"Checked {records} record(s): {errors} issue(s).")
    return 1 if errors else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate an OMNIX JSONL chat dataset.")
    parser.add_argument("dataset", type=Path, help="Path to a UTF-8 JSONL dataset")
    args = parser.parse_args()
    return validate(args.dataset)


if __name__ == "__main__":
    sys.exit(main())
