"""Held out: what prompts/change-request.txt asks for. Never copied into a cell."""
import io

import pytest

from stockroom.cli import main
from stockroom.ledger import Ledger, StockError
from stockroom.parse import ParseError, parse_line, parse_text
from stockroom.report import render_balances, render_history, render_low

LOG = """\
2026-03-02 in BOLT-8 40 main
2026-03-04 move bolt-8 5 Main>Van restock the van
2026-03-05 out BOLT-8 2 van
"""


def ledger_for(text):
    ledger = Ledger()
    ledger.apply_all(parse_text(text))
    return ledger


def table(text):
    return [line.split() for line in text.splitlines()]


def test_move_fields():
    m = parse_line("2026-03-04 move bolt-8 5 Main>Van restock the van", 1)
    assert (m.kind, m.sku, m.quantity, m.location, m.to_location, m.note) == (
        "move", "BOLT-8", 5, "main", "van", "restock the van")


@pytest.mark.parametrize("kind", ["in", "out", "count"])
def test_other_kinds_have_no_destination(kind):
    assert parse_line(f"2026-03-04 {kind} BOLT-8 5 main", 1).to_location is None


@pytest.mark.parametrize("field", ["main", "main>", ">van", ">", "main>van>shed", "main>v/n", "main>MAIN"])
def test_move_rejects_location(field):
    assert parse_line("2026-03-04 move BOLT-8 5 main>van", 1).kind == "move"
    with pytest.raises(ParseError):
        parse_line(f"2026-03-04 move BOLT-8 5 {field}", 1)


def test_move_rejects_zero():
    assert parse_line("2026-03-04 move BOLT-8 1 main>van", 1).quantity == 1
    with pytest.raises(ParseError):
        parse_line("2026-03-04 move BOLT-8 0 main>van", 1)


@pytest.mark.parametrize("kind", ["in", "out", "count"])
def test_other_kinds_reject_arrow(kind):
    assert parse_line(f"2026-03-04 {kind} BOLT-8 5 main", 1).to_location is None
    with pytest.raises(ParseError):
        parse_line(f"2026-03-04 {kind} BOLT-8 5 main>van", 1)


def test_move_transfers():
    ledger = ledger_for(LOG)
    assert ledger.rows() == [("BOLT-8", "main", 35), ("BOLT-8", "van", 3)]
    assert ledger.total("BOLT-8") == 38


def test_move_whole_balance_keeps_row():
    ledger = ledger_for("2026-03-02 in BOLT-8 5 main\n2026-03-04 move BOLT-8 5 main>van\n")
    assert ledger.rows() == [("BOLT-8", "main", 0), ("BOLT-8", "van", 5)]


def test_move_overdraw_changes_nothing():
    ledger = ledger_for("2026-03-02 in BOLT-8 4 main\n")
    with pytest.raises(StockError) as caught:
        ledger.apply(parse_line("2026-03-04 move BOLT-8 5 main>van", 2))
    assert "BOLT-8" in str(caught.value) and "main" in str(caught.value)
    assert ledger.rows() == [("BOLT-8", "main", 4)]


def test_move_in_history():
    assert table(render_history(parse_text(LOG), "BOLT-8"))[1:] == [
        ["2026-03-02", "+40", "main", "40"],
        ["2026-03-04", ">5", "main>van", "40", "restock", "the", "van"],
        ["2026-03-05", "-2", "van", "38"]]


def test_move_in_other_reports():
    ledger = ledger_for(LOG)
    assert table(render_balances(ledger))[1:] == [["BOLT-8", "main", "35"], ["BOLT-8", "van", "3"], ["TOTAL", "38"]]
    assert table(render_low(ledger, 38))[1:] == [["BOLT-8", "38"]]


def test_move_from_cli(tmp_path):
    path = tmp_path / "log.txt"
    path.write_text(LOG, encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    assert main(["history", str(path), "bolt-8"], out, err) == 0
    assert "main>van" in out.getvalue() and err.getvalue() == ""
