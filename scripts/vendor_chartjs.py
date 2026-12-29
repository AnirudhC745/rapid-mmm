"""Vendor Chart.js into the dashboard's assets.

    python scripts/vendor_chartjs.py --chartjs chart.js-4.6.2.tgz --color color-0.6.6.tgz

The two archives are the npm releases of Chart.js and of @kurkle/color, the
colour library its build includes. The script checks each archive's sha256
against the one recorded here, and writes the minified library, both
licences and SHA256SUMS into src/rapid_mmm/dashboard_assets/chartjs/. The
test tests/test_dashboard_offline.py checks the files against that list.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "rapid_mmm" / "dashboard_assets" / "chartjs"
CHARTJS = "https://registry.npmjs.org/chart.js/-/chart.js-4.6.2.tgz"
CHARTJS_SHA256 = "24bdaa65a5f90246ef451c0b47b29463fcfa4ff445d2cfcf684ff8f1a1e949c3"
COLOR = "https://registry.npmjs.org/@kurkle/color/-/color-0.6.6.tgz"
COLOR_SHA256 = "683e9de088e1ffed2f606d20b4bb822eadcf4f1c9f4fc7371ba9e3525adcf052"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--chartjs", type=Path, required=True, help=f"the Chart.js archive ({CHARTJS})")
    p.add_argument("--color", type=Path, required=True, help=f"the @kurkle/color archive ({COLOR})")
    a = p.parse_args(argv)
    lines = []
    for path, url, want, members in (
            (a.chartjs, CHARTJS, CHARTJS_SHA256, {"package/dist/chart.umd.min.js": "chart.umd.min.js",
                                                  "package/LICENSE.md": "LICENSE-chartjs.txt"}),
            (a.color, COLOR, COLOR_SHA256, {"package/LICENSE": "LICENSE-kurkle-color.txt"})):
        got = sha256(path.read_bytes())
        if got != want:
            sys.exit(f"Stopped: {path} has sha256 {got}, not the release's {want}")
        OUT.mkdir(parents=True, exist_ok=True)
        with tarfile.open(path) as z:
            for member, name in members.items():
                data = z.extractfile(member).read()
                (OUT / name).write_bytes(data)
                lines.append(f"{sha256(data)}  {name}")
        lines.append(f"# from {url} (sha256 {want})")
    (OUT / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote 3 files to {OUT.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
