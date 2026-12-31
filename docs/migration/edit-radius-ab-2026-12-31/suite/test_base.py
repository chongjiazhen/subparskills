"""Behavior the package has before the change, and must keep after it."""
import datetime
import io

import pytest

from stockroom.cli import main
from stockroom.ledger import Ledger, StockError
from stockroom.parse import ParseError, parse_line, parse_text
from stockroom.report import render_balances, render_history, render_low

LOG = """\
# opening stock
2026-03-02 in bolt-8 40 Main first   delivery

2026-03-03 out BOLT-8 15 main
2026-03-03 in BOLT-8 5 van
2026-03-05 count BOLT-8 20 main stocktake
2026-03-05 in NUT-8 3 main
"""


def ledger_for(text):
    ledger = Ledger()
    ledger.apply_all(parse_text(text))
    return ledger


def table(text):
    return [line.split() for line in text.splitlines()]


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    return main(list(argv), out, err), out.getvalue(), err.getvalue()


@pytest.fixture
def log(tmp_path):
    path = tmp_path / "log.txt"
    path.write_text(LOG, encoding="utf-8")
    return str(path)


def test_parse_fields():
    m = parse_line("2026-03-02 in bolt-8 40 Main first   delivery", 1)
    assert (m.date, m.kind, m.sku, m.quantity, m.location, m.note) == (
        datetime.date(2026, 3, 2), "in", "BOLT-8", 40, "main", "first delivery")


@pytest.mark.parametrize("text", ["", "   ", "# note", "   # indented"])
def test_parse_skips(text):
    assert parse_line(text, 1) is None


def test_parse_text_order():
    assert [m.kind for m in parse_text(LOG)] == ["in", "out", "in", "count", "in"]


@pytest.mark.parametrize("text", [
    "2026-02-30 in BOLT-8 1 main",
    "2026-03-02 lend BOLT-8 1 main",
    "2026-03-02 in BOLT_8 1 main",
    "2026-03-02 in BOLT-8 0 main",
    "2026-03-02 out BOLT-8 0 main",
    "2026-03-02 count BOLT-8 -1 main",
    "2026-03-02 in BOLT-8 1.5 main",
    "2026-03-02 in BOLT-8 1 ma/in",
    "2026-03-02 in BOLT-8 1",
])
def test_parse_rejects(text):
    with pytest.raises(ParseError) as caught:
        parse_line(text, 7)
    assert caught.value.line_number == 7
    assert str(caught.value).startswith("line 7: ")


def test_parse_error_counts_skipped_lines():
    with pytest.raises(ParseError) as caught:
        parse_text("# one\n\n2026-03-02 in BOLT-8 x main\n")
    assert caught.value.line_number == 3


def test_ledger_balances():
    ledger = ledger_for(LOG)
    assert ledger.rows() == [("BOLT-8", "main", 20), ("BOLT-8", "van", 5), ("NUT-8", "main", 3)]
    assert (ledger.balance("BOLT-8", "van"), ledger.total("BOLT-8")) == (5, 25)
    assert (ledger.balance("GONE", "main"), ledger.total("GONE")) == (0, 0)


def test_ledger_keeps_zero_rows():
    assert ledger_for("2026-03-02 count BOLT-8 0 main").rows() == [("BOLT-8", "main", 0)]


def test_ledger_overdraw():
    ledger = ledger_for("2026-03-02 in BOLT-8 4 main")
    with pytest.raises(StockError) as caught:
        ledger.apply(parse_line("2026-03-03 out BOLT-8 5 main", 2))
    assert "BOLT-8" in str(caught.value) and "main" in str(caught.value)
    assert ledger.rows() == [("BOLT-8", "main", 4)]


def test_balances_report():
    assert table(render_balances(ledger_for(LOG))) == [
        ["SKU", "LOCATION", "QTY"], ["BOLT-8", "main", "20"], ["BOLT-8", "van", "5"],
        ["NUT-8", "main", "3"], ["TOTAL", "28"]]


def test_history_report():
    assert table(render_history(parse_text(LOG), "bolt-8")) == [
        ["DATE", "CHANGE", "LOCATION", "TOTAL", "NOTE"],
        ["2026-03-02", "+40", "main", "40", "first", "delivery"],
        ["2026-03-03", "-15", "main", "25"],
        ["2026-03-03", "+5", "van", "30"],
        ["2026-03-05", "=20", "main", "25", "stocktake"]]


def test_low_report():
    assert table(render_low(ledger_for(LOG), 25)) == [["SKU", "TOTAL"], ["NUT-8", "3"], ["BOLT-8", "25"]]


def test_empty_reports():
    assert render_balances(Ledger()).strip() == "No stock recorded."
    assert render_history([], "bolt-8").strip() == "No movements for BOLT-8."
    assert render_low(ledger_for(LOG), 1).strip() == "Nothing at or below 1."


def test_cli_reports(log):
    for argv, first in ((("balances", log), "SKU"), (("history", log, "nut-8"), "DATE"), (("low", log, "3"), "SKU")):
        code, out, err = run(*argv)
        assert (code, out.split()[0], err) == (0, first, "")


def test_cli_errors(tmp_path):
    bad, over = tmp_path / "bad.txt", tmp_path / "over.txt"
    bad.write_text("nonsense\n", encoding="utf-8")
    over.write_text("2026-03-02 out BOLT-8 1 main\n", encoding="utf-8")
    for path in (bad, over, tmp_path / "absent.txt"):
        code, out, err = run("balances", str(path))
        assert (code, out) == (1, "")
        assert err.startswith("error: ") and len(err.splitlines()) == 1


@pytest.mark.parametrize("argv", [[], ["unknown"], ["history", "only-a-file"], ["low", "log.txt", "many"]])
def test_cli_usage(argv):
    code, out, err = run(*argv)
    assert code == 2 and err
