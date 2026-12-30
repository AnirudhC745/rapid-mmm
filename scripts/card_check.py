"""Text that leaves its card, or runs onto other text, in the client report
when the money is written another way: with no currency, and in SEK, which is
longer than "$". Each deck is compared with the same one in dollars, so a
place that already runs over in dollars isn't counted. In these decks no text
may say "dollar" or show "$" either (issue 98).

    python scripts/card_check.py business_c en      one business, one language
    python scripts/card_check.py --prove            put a line back that is known to leave its card

Run it from the root of a clone. Needs the dev and report extras. It works on
a copy of the sample in the temporary folder and changes nothing in the clone.
Ends with "clean", or lists each text with how far it runs over."""
import json, os, shutil, sys, tempfile
from pathlib import Path
ROOT = Path.cwd().resolve(); sys.path.insert(0, str(ROOT / "src")); os.environ["MMM_RUNS"] = "off"
import rapid_mmm
assert Path(rapid_mmm.__file__).resolve().is_relative_to(ROOT), rapid_mmm.__file__
from rapid_mmm import i18n
from rapid_mmm.report import build_report
from rapid_mmm.report.draw import lay_out
from rapid_mmm.report.layout import text_width


def box(p):
    w = text_width(p["s"], p["w"], p["size"], p["ls"]); x = p["x"] - {"start": 0, "middle": w / 2, "end": w}[p["anchor"]]
    return x, p["y"] - p["size"] * .75, x + w, p["y"] + p["size"] * .2


def faults(slide):
    pieces = lay_out(slide); out = []
    cards = [r for r in pieces if r["t"] == "rect" and r["w"] > 40 and r["h"] > 14]
    texts = [p for p in pieces if p["t"] == "text" and p["s"].strip()]
    for p in texts:
        x0, y0, x1, y1 = box(p); mid, at = (y0 + y1) / 2, x1 if p["anchor"] == "end" else x0
        around = [r for r in cards if r["x"] - 1 <= at <= r["x"] + r["w"] + 1 and r["y"] <= mid <= r["y"] + r["h"]]
        if around:
            r = min(around, key=lambda r: r["w"] * r["h"]); past = max(x1 - r["x"] - r["w"], r["x"] - x0)
            if past > 1: out.append(("leaves its card", p["s"], round(past)))
    boxes = [(box(p), p["s"]) for p in texts]
    for i, (a, s) in enumerate(boxes):
        for b, u in boxes[i + 1:]:
            over = min(a[2], b[2]) - max(a[0], b[0])
            if over > 2 and min(a[3], b[3]) - max(a[1], b[1]) > 3: out.append(("runs onto text", f"{s} | {u}", round(over)))
    return out


def words(slide):
    return [("names dollars", p["s"], 0) for p in lay_out(slide) if p["t"] == "text" and ("$" in p["s"] or "dollar" in p["s"].lower())]


def deck(name, lang, currency):
    """The sample's report with every model and the run in ``currency``."""
    src = ROOT / "data" / name; ws = src / "workspace.json"
    run = (json.loads(ws.read_text(encoding="utf-8")).get("report_run") if ws.exists() else None) or "report.json"
    with tempfile.TemporaryDirectory() as tmp:
        there = Path(tmp) / name
        shutil.copytree(src, there, ignore=lambda _, names: [n for n in names if "truth" in n.lower()])
        for p in [*there.glob("*/model_info.json"), there / run]:
            info = json.loads(p.read_text(encoding="utf-8")); info["currency"] = currency
            p.write_text(json.dumps(info), encoding="utf-8")
        report = build_report(there / run, lang)
        with report.language():
            return [(s.kind, faults(s) + (words(s) if currency != "CAD" else [])) for s in report.slides]


def worse(dollars, other):
    out = []
    for n, ((kind, _), (_, now)) in enumerate(zip(dollars, other, strict=True), 1):
        out += [f"  slide {n} ({kind}) {what}: {s[:170]}" for what, s, px in now if not px]
    for n, ((kind, was), (_, now)) in enumerate(zip(dollars, other, strict=True), 1):
        now = [f for f in now if f[2]]
        if len(now) > len(was) or sum(f[2] for f in now) > sum(f[2] for f in was) + 2:
            known = [f[1] for f in was]
            out += [f"  slide {n} ({kind}) {what} by {px} px: {s[:170]}" for what, s, px in now if s not in known]
    return out


if "--prove" in sys.argv:
    dollars, before = deck("business_f", "fr", "CAD"), deck("business_f", "fr", "")
    i18n.catalogue("fr")["messages"]["kpi.breakeven_is"]["text"] = "le seuil de rentabilité est de {be} pour {one}"
    i18n._nodes.cache_clear()                          # the texts are read once and kept
    found = worse(dollars, deck("business_f", "fr", ""))
    print("before:", worse(dollars, before) or "clean"); print("with the old line back:", *found, sep="\n")
    sys.exit(0 if any("seuil de rentabilité" in f for f in found) and not worse(dollars, before) else 1)
name, lang = sys.argv[1:3]; dollars, bad = deck(name, lang, "CAD"), []
print(f"{name} {lang}: {len(dollars)} slides, {sum(len(f) for _, f in dollars)} places already run over in dollars", flush=True)
for currency in ("", "SEK"):
    found = worse(dollars, deck(name, lang, currency)); bad += found
    print(f"{currency or 'no currency'}:", "clean" if not found else "", *found, sep="\n" if found else " ", flush=True)
sys.exit(1 if bad else 0)
