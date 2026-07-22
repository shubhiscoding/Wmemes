"""
Run edit_meme.py across several template/prompt pairs defined in batch_config.json,
so we can eyeball how well the model preserves template art while swapping text
across a handful of different meme formats.

Usage:
    python batch_test.py
"""

import json
from pathlib import Path

from edit_meme import edit_meme

CONFIG_PATH = Path(__file__).parent / "batch_config.json"


def main():
    cases = json.loads(CONFIG_PATH.read_text())

    for i, case in enumerate(cases, 1):
        template = Path(__file__).parent / case["template"]
        print(f"[{i}/{len(cases)}] {template.name} ...")

        if not template.exists():
            print(f"  SKIP: template not found at {template}")
            continue

        try:
            out_path = edit_meme(str(template), case["prompt"], case["output_name"])
            print(f"  OK -> {out_path}")
        except Exception as e:
            print(f"  FAILED: {e}")


if __name__ == "__main__":
    main()
