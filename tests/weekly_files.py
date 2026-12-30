"""Business F's weekly file, by region and as one national series, and every
reader of a weekly file: the five engines' and the data check. Shared by the
tests that damage the file (test_damaged_files, test_data_file)."""

import contextlib
import csv
import io
import json
import sys
import types
from pathlib import Path
from unittest import mock

import pytest

from rapid_mmm import arima_benchmark, hb_export, pymc_export
from rapid_mmm import meridian_export as mx
from rapid_mmm import robyn_export as rx
from rapid_mmm.errors import UserValueError

F = Path(__file__).resolve().parents[1] / "data" / "business_f"
SPEND = {"tv_spend": "tv", "olv_spend": "olv", "search_spend": "search", "social_spend": "social"}
CONTROLS = ["price", "holiday"]
NUMBERS = ["revenue", *SPEND, *CONTROLS]


def regional() -> list[dict]:
    with open(F / "weekly.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def national() -> list[dict]:
    """F's regions added up by week (price averaged)."""
    weeks: dict[str, list[dict]] = {}
    for r in regional():
        weeks.setdefault(r["date"], []).append(r)
    return [{"date": d, **{c: f"{sum(float(r[c]) for r in rows) / (len(rows) if c in CONTROLS else 1):.2f}"
                           for c in NUMBERS}} for d, rows in weeks.items()]


def as_csv(rows: list[dict], **options) -> str:
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, list(rows[0]), **{"lineterminator": "\n", **options})
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def config(path, geo: bool) -> dict:
    return {"csv_path": str(path), "date_column": "date", "target_column": "revenue",
            "geo_column": "geo" if geo else None, "channel_columns": dict(SPEND), "control_columns": list(CONTROLS),
            "currency": "USD", "experiments": False}


def meridian_config(path, geo: bool) -> dict:
    return {"csv_path": str(path), "currency": "USD", "experiments": False, "media_spend_to_channel": dict(SPEND),
            "media_to_channel": dict(SPEND),
            "coord_to_columns": {"time": "date", **({"geo": "geo"} if geo else {}), "kpi": "revenue",
                                 "media": list(SPEND), "media_spend": list(SPEND), "controls": list(CONTROLS)}}


# Each reader gives the file's total per column. A control is averaged over
# the regions by two of them, so it is compared as an average there.

def _hb(path, geo):
    p = hb_export.read_panel(hb_export.parse_hb_config(config(path, geo)))
    grids = {"revenue": p["y"], **p["spend"], **p["controls"]}
    return {c: sum(map(sum, g)) for c, g in grids.items()}


def _regions(path) -> int:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return len({r["geo"] for r in csv.DictReader(f) if r["geo"].strip()})


def _robyn(path, geo):
    rows = rx.read_national(config(path, geo))[0]
    regions = _regions(path) if geo else 1
    return {c: sum(r[c] for r in rows) * (regions if c in CONTROLS else 1) for c in NUMBERS}


def _arima(path, geo):
    s = arima_benchmark.read_series(config(path, geo))
    regions = _regions(path) if geo else 1
    return {"revenue": sum(s["y"]), **{c: sum(x[i] for x in s["exog"]) * regions for i, c in enumerate(s["controls"])}}


def _pymc(path, geo):
    df = pymc_export._read_frame(config(path, geo))[0]
    return {c: float(df[SPEND.get(c, c)].sum()) for c in NUMBERS}


class _Reached(Exception):
    pass


@contextlib.contextmanager
def fake_meridian():
    """Meridian's modules, with a loader that keeps what it is given: the table and its options."""
    given = {}

    def loader(df, **options):
        given.update(options, df=df)
        raise _Reached
    load = types.ModuleType("meridian.data.load")
    load.CoordToColumns, load.DataFrameDataLoader = (lambda **kw: kw), loader
    data, model = types.ModuleType("meridian.data"), types.ModuleType("meridian.model")
    data.load, model.model, model.spec = load, object(), object()
    modules = {"meridian": types.ModuleType("meridian"), "meridian.data": data, "meridian.data.load": load,
               "meridian.model": model}
    with mock.patch.dict(sys.modules, modules), mock.patch.object(mx, "require_extra", lambda *a: None):
        yield given


def _meridian(path, geo):
    with fake_meridian() as given, pytest.raises(_Reached):
        mx.build_model(meridian_config(path, geo))
    return {c: float(given["df"][c].sum()) for c in NUMBERS}


READERS = {"hb": _hb, "PyMC-Marketing": _pymc, "Meridian": _meridian, "Robyn": _robyn, "ARIMA": _arima}


def the_check(path, geo) -> tuple[dict | None, list[str]]:
    """(the totals the data check works from, its blocking findings). Totals
    are None when it refused to read the file."""
    from rapid_mmm.diagnose import checks
    cfg = Path(path).with_suffix(".json")
    cfg.write_text(json.dumps(config(path, geo)), encoding="utf-8")
    try:
        p = checks.load(cfg)
    except UserValueError as e:
        return None, [e.what]
    blocks = [c["finding"] for c in checks.structure(p) if c["status"] == "block"]
    return {c: float(p.df[c].sum()) for c in NUMBERS}, blocks


def read_all(path, geo) -> dict:
    """{reader: its totals, or the refusal it raised}. Anything else raised
    is a crash, and is left to fail the test."""
    out = {}
    for name, read in READERS.items():
        try:
            out[name] = read(path, geo)
        except UserValueError as e:
            out[name] = e
    return out
