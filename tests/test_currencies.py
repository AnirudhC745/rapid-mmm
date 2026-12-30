"""The currency an export names: the config's, `--currency` when the config
names none, and a stop when the two differ (issue 144). Each engine's own
commands run here, with only its modelling library stood in for."""

import json

import pytest

pytest.importorskip("pandas")

from engine_commands import ENGINES, FITS, engine_free, info, model_of, project  # noqa: F401  (a fixture)
from rapid_mmm import currencies, hb_export, i18n
from rapid_mmm.diagnose import checks
from rapid_mmm.errors import UserValueError
from rapid_mmm.export_common import carry_forward
from rapid_mmm.results import MMMResults

# ------------------------------------------------------------------ the fits

NAMED = {"in the config": ({"currency": "EUR"}, [], "EUR"),
         "in the config's diagnosis block": ({"diagnosis": {"currency": "EUR"}}, [], "EUR"),
         "by the option only": ({}, ["--currency", "cad"], "CAD"),
         "by both, the same": ({"currency": "EUR"}, ["--currency", "eur"], "EUR"),
         "nowhere": ({}, [], "")}


@pytest.mark.parametrize("engine", FITS)
@pytest.mark.parametrize("named", NAMED)
def test_a_fits_export_names_the_currency(tmp_path, engine_free, engine, named):
    in_config, option, expected = NAMED[named]
    path, out = project(tmp_path, engine, **in_config), tmp_path / "out"
    FITS[engine](["--config", str(path), "--out", str(out), *option])
    assert info(out)["currency"] == expected and engine_free == [expected or None]


@pytest.mark.parametrize("engine", FITS)
def test_a_fit_stops_when_the_option_and_the_config_differ(tmp_path, engine_free, engine):
    path, out = project(tmp_path, engine, currency="EUR"), tmp_path / "out"
    with pytest.raises(UserValueError) as e:
        FITS[engine](["--config", str(path), "--out", str(out), "--currency", "CAD"])
    assert (e.value.what, e.value.why, e.value.next_step) == (
        "--currency says CAD, but fit.json says EUR.",
        "an export holds one currency, and a report shows every amount in it.",
        'leave out --currency to use EUR, or correct "currency" in fit.json. Nothing was fitted.')
    assert not out.exists() and engine_free == []                  # before the data check, and so the fit


# --------------------------------------------- the exports of a saved fit

@pytest.mark.parametrize("engine", ENGINES)
def test_a_config_in_euros_reaches_the_export_and_every_later_one(tmp_path, engine_free, engine):
    path, out, other = project(tmp_path, engine, currency="EUR"), tmp_path / "out", tmp_path / "other"
    module = ENGINES[engine]
    module.main_fit(["--config", str(path), "--out", str(out)])
    model = str(model_of(engine, out))
    assert info(out)["currency"] == "EUR"
    module.main_export(["--model", model, "--out", str(out)])                       # over the fit's own export
    assert info(out)["currency"] == "EUR"
    module.main_export(["--model", model, "--out", str(other), "--config", str(path)])
    results = MMMResults.load(other)
    assert results.currency == "EUR"
    with i18n.use("en", results.currency):
        assert (i18n.one(), i18n.amount("2.40")) == ("€1", "€2.40")


@pytest.mark.parametrize("engine", ENGINES)
def test_an_export_made_before_0_12_4_gets_its_currency_from_the_config(tmp_path, engine_free, engine):
    """0.12.3 fitted this config and wrote an empty currency. Exported again as
    the changelog says, with what the fit was told, nothing else changes."""
    path, out = project(tmp_path, engine, currency="EUR"), tmp_path / "out"
    module = ENGINES[engine]
    told = ["--model-name", "Orders", *([] if engine == "meridian" else ["--outcome", "kpi"])]
    module.main_fit(["--config", str(path), "--out", str(out), *told])
    fitted = info(out)
    assert (fitted["currency"], fitted["model_name"]) == ("EUR", "Orders")
    assert fitted["outcome"] == ("revenue" if engine == "meridian" else "kpi")
    (out / "model_info.json").write_text(json.dumps({**fitted, "currency": ""}), encoding="utf-8")
    module.main_export(["--model", str(model_of(engine, out)), "--out", str(out), "--config", str(path), *told])
    assert info(out) == fitted


@pytest.mark.parametrize("engine", ENGINES)
def test_an_export_stops_when_the_option_and_the_config_differ(tmp_path, engine_free, engine):
    path, out = project(tmp_path, engine, currency="EUR"), tmp_path / "out"
    module = ENGINES[engine]
    module.main_fit(["--config", str(path), "--out", str(out)])
    before = {p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}
    args = ["--model", str(model_of(engine, out)), "--out", str(out), "--currency", "CAD"]
    with pytest.raises(UserValueError) as e:
        module.main_export([*args, "--config", str(path)])
    assert e.value.what == "--currency says CAD, but fit.json says EUR."
    assert e.value.next_step.endswith('correct "currency" in fit.json. Nothing was written.')
    assert {p.name: p.read_bytes() for p in out.iterdir() if p.is_file()} == before


def test_hb_reads_the_config_saved_with_its_model(tmp_path, engine_free):
    path, out = project(tmp_path, "hb", currency="EUR"), tmp_path / "out"
    hb_export.main_fit(["--config", str(path), "--out", str(out)])
    model = str(out / "hb_model")
    hb_export.main_export(["--model", model, "--out", str(tmp_path / "other")])
    assert info(tmp_path / "other")["currency"] == "EUR"
    with pytest.raises(UserValueError) as e:
        hb_export.main_export(["--model", model, "--out", str(out), "--currency", "CAD"])
    assert (e.value.what, e.value.next_step) == (
        "--currency says CAD, but the config saved with the model says EUR.",
        "leave out --currency to use EUR, or name a corrected config with --config. Nothing was written.")
    project(tmp_path, "hb", currency="CAD")                       # corrected: it wins over the saved one
    hb_export.main_export(["--model", model, "--out", str(out), "--config", str(path), "--currency", "CAD"])
    assert info(out)["currency"] == "CAD"


@pytest.mark.parametrize("was, given, same_fit, now, said", [
    ("EUR", "", True, "EUR", "Kept from the previous export"), ("EUR", "CAD", True, "CAD", ""), ("", "", True, "", ""),
    ("EUR", "", False, "", "spend range and currency (EUR) weren't carried over. If the amounts are in EUR, export again "
                           "and name it with --currency or --config."),
    ("EUR", "CAD", False, "CAD", ""), ("", "", False, "", "")])
def test_an_export_keeps_a_currency_only_from_the_same_fit(tmp_path, was, given, same_fit, now, said):
    """And says so when it is lost: a report can't tell which currency the amounts are in then."""
    (tmp_path / "model_info.json").write_text(json.dumps({"currency": given}), encoding="utf-8")
    names, note = carry_forward(tmp_path, {"currency": was}, tmp_path / "model", same_data=same_fit)
    assert info(tmp_path)["currency"] == now
    assert names == (["currency"] if was == now != given else [])
    assert said in note and ("currency" in note) is bool(said)


# --------------------------------------------------------- reading a currency

@pytest.mark.parametrize("given, read", [("EUR", "EUR"), (" eur ", "EUR"), ("$", "$"), ("US dollars", "US dollars"),
                                         ("", ""), (None, ""), ("éàü", "éàü")])
def test_a_code_is_read_in_capitals_and_anything_else_as_given(given, read):
    assert currencies.code(given) == read
    assert currencies.of_config({"currency": given}) == read


def test_the_config_wins_over_its_diagnosis_block():
    assert currencies.of_config({"currency": "EUR", "diagnosis": {"currency": "CAD"}}) == "EUR"
    assert currencies.of_config({"diagnosis": None}) == ""


@pytest.mark.parametrize("given", ["", " ", "€", "euros", "EURO", "E1R", "éàü"])
def test_a_config_is_only_given_a_three_letter_code(given):
    with pytest.raises(UserValueError) as e:
        currencies.to_write(given)
    assert e.value.what == f"{given!r} isn't a currency code."
    assert currencies.to_write(" eur ") == "EUR"


def test_the_data_check_reads_it_as_the_fit_does(tmp_path):
    """The questionnaire and the config may spell one code in two ways."""
    path = project(tmp_path, "hb", currency="cad")
    answers = {"answers": {"kpi": {"column": "revenue", "currency": "CAD"}}}
    (tmp_path / "readiness.json").write_text(json.dumps(answers), encoding="utf-8")
    panel = checks.load(path)
    assert panel.currency == "CAD" and panel.readiness.problems == []
    nameless = project(tmp_path, "hb")
    assert checks.load(nameless, readiness=False).currency is None
    assert checks.load(nameless, currency="usd", readiness=False).currency == "USD"
