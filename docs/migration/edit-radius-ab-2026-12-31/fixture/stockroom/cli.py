import sys

from stockroom.parse import parse_text, ParseError
from stockroom.ledger import Ledger, StockError
from stockroom.report import render_balances, render_history, render_low


def main(argv=None, out=None, err=None):
    if argv is None:
        argv = sys.argv[1:]
    if out is None:
        out = sys.stdout
    if err is None:
        err = sys.stderr

    if not argv:
        err.write("error: no command given\n")
        return 2

    command = argv[0]

    try:
        if command == "balances":
            if len(argv) < 2:
                err.write("error: missing FILE argument for balances\n")
                return 2
            filepath = argv[1]
            return _run_balances(filepath, out, err)
        elif command == "history":
            if len(argv) < 3:
                err.write("error: missing FILE or SKU argument for history\n")
                return 2
            filepath = argv[1]
            sku = argv[2]
            return _run_history(filepath, sku, out, err)
        elif command == "low":
            if len(argv) < 3:
                err.write("error: missing FILE or THRESHOLD argument for low\n")
                return 2
            filepath = argv[1]
            threshold_str = argv[2]
            try:
                threshold = int(threshold_str)
            except ValueError:
                err.write(f"error: invalid threshold: {threshold_str}\n")
                return 2
            return _run_low(filepath, threshold, out, err)
        else:
            err.write(f"error: unknown command: {command}\n")
            return 2
    except ParseError as e:
        err.write(f"error: {e}\n")
        return 1
    except StockError as e:
        err.write(f"error: {e}\n")
        return 1
    except FileNotFoundError:
        err.write(f"error: file not found: {filepath}\n")
        return 1
    except PermissionError:
        err.write(f"error: permission denied: {filepath}\n")
        return 1
    except UnicodeDecodeError:
        err.write(f"error: file not UTF-8: {filepath}\n")
        return 1
    except Exception as e:
        err.write(f"error: {e}\n")
        return 1


def _read_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def _run_balances(filepath, out, err):
    try:
        text = _read_file(filepath)
    except FileNotFoundError:
        err.write(f"error: file not found: {filepath}\n")
        return 1
    except PermissionError:
        err.write(f"error: permission denied: {filepath}\n")
        return 1
    except UnicodeDecodeError:
        err.write(f"error: file not UTF-8: {filepath}\n")
        return 1

    try:
        movements = parse_text(text)
        ledger = Ledger()
        ledger.apply_all(movements)
        result = render_balances(ledger)
        out.write(result + "\n")
        return 0
    except ParseError as e:
        err.write(f"error: {e}\n")
        return 1
    except StockError as e:
        err.write(f"error: {e}\n")
        return 1


def _run_history(filepath, sku, out, err):
    try:
        text = _read_file(filepath)
    except FileNotFoundError:
        err.write(f"error: file not found: {filepath}\n")
        return 1
    except PermissionError:
        err.write(f"error: permission denied: {filepath}\n")
        return 1
    except UnicodeDecodeError:
        err.write(f"error: file not UTF-8: {filepath}\n")
        return 1

    try:
        movements = parse_text(text)
        ledger = Ledger()
        ledger.apply_all(movements)
        result = render_history(movements, sku)
        out.write(result + "\n")
        return 0
    except ParseError as e:
        err.write(f"error: {e}\n")
        return 1
    except StockError as e:
        err.write(f"error: {e}\n")
        return 1


def _run_low(filepath, threshold, out, err):
    try:
        text = _read_file(filepath)
    except FileNotFoundError:
        err.write(f"error: file not found: {filepath}\n")
        return 1
    except PermissionError:
        err.write(f"error: permission denied: {filepath}\n")
        return 1
    except UnicodeDecodeError:
        err.write(f"error: file not UTF-8: {filepath}\n")
        return 1

    try:
        movements = parse_text(text)
        ledger = Ledger()
        ledger.apply_all(movements)
        result = render_low(ledger, threshold)
        out.write(result + "\n")
        return 0
    except ParseError as e:
        err.write(f"error: {e}\n")
        return 1
    except StockError as e:
        err.write(f"error: {e}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())