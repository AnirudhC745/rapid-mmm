# Third-party notices

Rapid MMM is released under the licence in [LICENSE](LICENSE). It ships
the following third-party files, each under its own licence.

## Inter typeface

- **Files:** `src/rapid_mmm/report/fonts/*.ttf`. These are six weights of
  Inter and Inter Display, used by the client report.
- **Source:** the official v4.1 release, `Inter-4.1.zip`, from
  https://github.com/rsms/inter. `scripts/vendor_inter.py` extracts the
  files and checks the zip's sha256. The checksum of each file is in
  `src/rapid_mmm/report/fonts/SHA256SUMS`.
- **Copyright:** © 2016 The Inter Project Authors.
- **Licence:** SIL Open Font License 1.1. The full text is in
  [`src/rapid_mmm/report/fonts/OFL.txt`](src/rapid_mmm/report/fonts/OFL.txt),
  next to the fonts, and is installed with the package.

The client report's HTML embeds subsets of these fonts, and its PDF embeds
them. The OFL allows this.

## Chart.js

- **Files:** `src/rapid_mmm/dashboard_assets/chartjs/`. The dashboard's
  charts are drawn with it, and every dashboard page contains a copy.
- **Source:** the official 4.6.2 release on npm, from
  https://github.com/chartjs/Chart.js. Its build includes @kurkle/color
  0.6.6, from https://github.com/kurkle/color. `scripts/vendor_chartjs.py`
  extracts the files and checks both archives' sha256. The checksum of each
  file is in `src/rapid_mmm/dashboard_assets/chartjs/SHA256SUMS`.
- **Copyright:** © 2014-2024 Chart.js Contributors; © 2018-2024 Jukka
  Kurkela.
- **Licence:** MIT, for both. The full texts are in
  [`LICENSE-chartjs.txt`](src/rapid_mmm/dashboard_assets/chartjs/LICENSE-chartjs.txt)
  and
  [`LICENSE-kurkle-color.txt`](src/rapid_mmm/dashboard_assets/chartjs/LICENSE-kurkle-color.txt).
  They are installed with the package and copied into every page.
