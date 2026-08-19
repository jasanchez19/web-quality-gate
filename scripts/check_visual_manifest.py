from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).parents[1]
MANIFEST = ROOT / "docs" / "images" / "visual-manifest.json"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if not MANIFEST.exists():
        raise SystemExit("Missing docs/images/visual-manifest.json")
    payload = json.loads(MANIFEST.read_text())
    targets = {payload["report"]["path"]: payload["report"]["sha256"]}
    targets.update({item["path"]: item["sha256"] for item in payload["images"]})
    mismatches = []
    for relative, expected in targets.items():
        path = ROOT / relative
        if not path.exists() or _digest(path) != expected:
            mismatches.append(relative)
    if mismatches:
        raise SystemExit("Visual manifest drift: " + ", ".join(mismatches))
    print(f"Visual manifest verified for {len(payload['images'])} images and {payload['report']['path']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
