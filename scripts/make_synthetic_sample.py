"""Write the synthetic smoke-test panel into ``data/sample/``.

Usage::

    python scripts/make_synthetic_sample.py

The output mirrors the partition layout the pipeline expects, so the smoke
configuration can be run without touching ``src/data.py``'s path logic.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from synthetic_panel import synthetic_panel  # noqa: E402

DESTINATION = ROOT / "data" / "sample" / "synthetic"


def main() -> int:
    panel = synthetic_panel()
    lines = []
    for market, frame in panel.groupby("market", sort=True):
        path = DESTINATION / f"market={market}" / "part-00000.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_parquet(path, index=False)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.relative_to(DESTINATION).as_posix()}")
        print(f"{market}: {len(frame)} rows -> {path.relative_to(ROOT)}")
    (DESTINATION / "SHA256SUMS.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"total rows: {len(panel)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
