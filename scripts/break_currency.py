"""Deliberate breaks for the currency of a run and the report's stop for a count.
Each one must make a test fail. Run it from the root of a fresh clone, never in
a working copy: it changes a source file, runs the tests and puts it back.

    python scripts/break_currency.py              all of them
    python scripts/break_currency.py 3 17         these ones
    python scripts/break_currency.py --count      only check that each one still applies

Needs the dev, report and hb extras. Prints one line for each, then the total."""
import pathlib, subprocess, sys, os, time
root = pathlib.Path.cwd().resolve(); only = {int(x) for x in sys.argv[1:] if x.isdigit()}; count = "--count" in sys.argv
dirty = subprocess.run(["git", "status", "--porcelain", "src"], cwd=root, capture_output=True, text=True).stdout
if dirty and not count: sys.exit("src/ has changes of its own: use a fresh clone")
R = "src/rapid_mmm/"; CU, D, DA, I, B, EN, FR = (R + x for x in ("currencies.py", "report/data.py", "dashboard.py", "i18n.py", "report/business.py", "locales/en.json", "locales/fr.json"))
TC, TN, TI = "tests/test_run_currency.py", "tests/test_report_counts.py", "tests/test_i18n.py"
T = f"{TC} {TN} {TI}"
M = [
 # one currency per run
 (CU, "return code(named) or next(iter(by), \"\")", "return next(iter(by), \"\") or code(named)", "one_currency_or_none", TC),
 (CU, "return code(named) or next(iter(by), \"\")", "return code(named)", "one_currency_or_none", TC),
 (CU, "return code(named) or next(iter(by), \"\")", "return code(named) or next(iter(by), \"USD\")", "one_currency_or_none", TC),
 (CU, "    if len(by) > 1:\n        _stop", "    if len(by) > 1 and not named:\n        _stop", "stop_and_name", TC),
 (CU, "    if len(by) > 1:\n        _stop", "    if len(by) > 2:\n        _stop", "stop_and_name", TC),
 (CU, "            by.setdefault(code(currency), []).append(name)", "            by.setdefault(str(currency), []).append(name)", "one_currency_or_none", TC),
 (CU, "        if code(currency):\n", "        if True:\n", "one_currency_or_none", TC),
 (CU, "with i18n.use(i18n.DEFAULT):                       # a stop", "with i18n.use('fr'):                       # a stop", "stop_and_name", TC),
 (CU, "bool(unclear) and len(codes) < 2", "False", "dollar_sign", TC),
 (CU, "bool(unclear) and len(codes) < 2", "bool(unclear)", "stop_and_name", TC),
 (CU, "bool(unclear) and len(codes) < 2", "len(codes) < 2", "stop_and_name", TC),
 (D, "        every[key] = r\n        its_health", "        its_health", "read_in_the_others or left_out", TC),
 (D, "{key: r.currency for key, r in every.items()})", "{key: m.results.currency for key, m in models.items()})", "left_out", TC),
 (D, "    currency = currencies.of_run(run.get(\"currency\"), {key: r.currency for key, r in every.items()})", "    currency = run.get(\"currency\") or \"\"", "read_in_the_others", TC),
 (B, "+ ([] if inp.currency else [t(\"exec.no_currency\")])", "", "shows_no_symbol", TC),
 (B, "+ ([] if inp.currency else [t(\"exec.no_currency\")])", "+ [t(\"exec.no_currency\")]", "canadian or read_in_the_others", TC),
 (DA, "    ms = in_one_currency(ms, inputs.currency if inputs else \"\")\n", "", "dashboard", TC),
 (DA, "    ms = in_one_currency(ms, inputs.currency if inputs else \"\")\n", "    ms = in_one_currency(ms)\n", "run_files_currency", TC),
 (DA, "return replace(r, currency=currency, geos={g: replace(x, currency=currency) for g, x in r.geos.items()})", "return replace(r, currency=currency)", "dashboard", TC),
 (DA, "{n: replace(b, currency=b.currency or currency) for n, b in ms.benchmarks.items()}", "dict(ms.benchmarks)", "dashboard", TC),
 (DA, "currency=run.get(\"currency\") or \"\",\n", "", "run_files_currency", TC),
 # no symbol, and the words for money
 (I, "    if not code:\n        return Text(number, \"@amount\", {\"n\": number, \"c\": None})\n", "", "bare_number", TI),
 (I, "    sign = SYMBOLS.get(code, code)", "    sign = SYMBOLS.get(code, \"$\")", "one_unit", TI),
 (I, "return currency() in IN_CENTS", "return (currency() or \"USD\") in IN_CENTS", "shows_no_symbol", TC),
 (I, "return \"none\" if not currency() else \"dollars\" if currency() in DOLLARS else \"other\"", "return \"none\" if not currency() else \"dollars\"", "one_unit", TI),
 (I, "return \"none\" if not currency() else \"dollars\" if currency() in DOLLARS else \"other\"", "return \"dollars\" if currency() in DOLLARS else \"other\"", "bare_number", TI),
 (I, "DOLLARS = (\"USD\", \"CAD\", \"AUD\", \"NZD\")", "DOLLARS = (\"USD\", \"AUD\", \"NZD\")", "one_unit", TI),
 # the stop for a count
 (D, "    stop_on_a_count(run_path, every, outcomes.run_configs(run, root, rj))\n", "", "new_fit or nothing_is_written", TN),
 (D, "    stop_on_a_count(run_path, every, outcomes.run_configs(run, root, rj))\n", "    stop_on_a_count(run_path, {k: m.results for k, m in models.items()}, outcomes.run_configs(run, root, rj))\n", "one_count_among_four", TN),
 (D, "    stop_on_a_count(run_path, every, outcomes.run_configs(run, root, rj))\n", "    stop_on_a_count(run_path, every, {})\n", "older_export", TN),
 (D, "outcomes.run_configs(run, root, rj))\n", "outcomes.run_configs(run, root, lambda p: json.loads(p.read_text(encoding=\"utf-8\"))))\n", "truth_file", TN),
 (D, "shell_word(str(run_path))", "str(run_path)", "pasted", TN),
 (D, "    if not counted:\n        return\n    from ..cli", "    if len(counted) < 2:\n        return\n    from ..cli", "one_count_among_four or stop_says", TN),
 (D, "{renamed if rename else money}", "{money}", "stop_says", TN),
 (D, "        if others and meridian:\n            money +=", "        if meridian:\n            money +=", "stop_says", TN),
 (D, "        if others and meridian:\n            money +=", "        if False:\n            money +=", "stop_says", TN),
 (D, "\"fit it again.\" if any(counted[key] == \"label\" for key in meridian) else", "\"fit it again.\" if True else", "stop_says", TN),
 (D, "again with --outcome revenue.\" if others", "again with --outcome kpi.\" if others", "stop_says", TN),
 (D, "It would call the {called or 'count'} revenue", "It would call the {called} revenue", "no_name", TN),
 (D, "which = \"it\" if one else \"each model\" if len(counted) == len(models) else exported", "which = \"it\" if one else \"each model\"", "stop_says", TN),
 # a line that leaves its card
 (FR, "{spent_in, select, none {le seuil est de} other {le seuil de rentabilité est de}} {be} pour {one}", "le seuil de rentabilité est de {be} pour {one}", "no_layout", TC),
]
if count:
    bad = [(i, f, (root / f).read_text(encoding="utf-8").count(old), old[:90]) for i, (f, old, new, k, _) in enumerate(M) if (root / f).read_text(encoding="utf-8").count(old) != 1]
    print(len(M), "mutations; not found once:", *bad, sep="\n"); sys.exit()
os.environ.update(PYTHONPATH=str(root / "src"), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
sys.dont_write_bytecode = True
os.chdir(root); sys.path[:0] = [str(root / "src"), str(root / "tests"), str(root / "scripts")]
import contextlib, importlib, io, pytest

class Names:
    """What failed, by name, and how many passed."""
    def __init__(self): self.failed, self.passed = [], 0
    def pytest_runtest_logreport(self, report):
        if report.failed: self.failed.append(report.nodeid.split("::", 1)[-1])
        elif report.when == "call" and report.passed: self.passed += 1
    def pytest_collectreport(self, report):
        if report.failed: self.failed.append("COLLECTION " + str(report.longrepr)[-200:])

def go(tests, k):
    """One pytest run in this process, with the package read again from disk."""
    for m in [m for m, v in list(sys.modules.items()) if m.split(".")[0] in ("rapid_mmm", "meridian_mcp", "conftest")
              or str(getattr(v, "__file__", "") or "").startswith(str(root))]:
        del sys.modules[m]
    importlib.invalidate_caches()
    names = Names()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        pytest.main([*tests.split(), "-q", "-x", "-p", "no:cacheprovider", "--tb=no", *(["-k", k] if k else [])], plugins=[names])
    import rapid_mmm
    assert str(root) in rapid_mmm.__file__, rapid_mmm.__file__
    return names.failed, names.passed

def unbroken(when):
    failed, passed = go(T, "")
    print(f"unbroken copy {when}: {T}: {passed} passed", f"FAILED {failed}" if failed or not passed else "", flush=True)
    return failed or not passed

start, tally = time.time(), {}
FIRST = {}
if unbroken("before"): sys.exit("the unbroken copy fails, so no mutation was run")
for i, (f, old, new, k, T1) in enumerate(M):
    k = FIRST.get(i, k)
    if only and i not in only: continue
    p = root / f; t = p.read_text(encoding="utf-8"); n = t.count(old)
    if n != 1: print(f"{i} SKIPPED, found {n}: {f} {old[:60]!r}", flush=True); tally["skipped"] = tally.get("skipped", 0) + 1; continue
    try:
        p.write_text(t.replace(old, new), encoding="utf-8", newline="\n"); failed, passed = go(T1, k)
        if not failed: failed, more = go(T1, f"not ({k})"); passed += more      # then the rest of the file
    finally:
        p.write_text(t, encoding="utf-8", newline="\n")
    what = "SURVIVED" if not failed else "caught"
    tally[what] = tally.get(what, 0) + 1
    print(i, what, f.split("/")[-1], repr(new.strip()[:62]), "| by", failed[0][:120] if failed else f"nothing, {passed} passed", flush=True)
unbroken("after")
print(tally, f"{time.time() - start:.0f}s", flush=True)
