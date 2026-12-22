 M README.md
?? src/__pycache__/
diff --git a/README.md b/README.md
index 8bb8a4b..ebaf592 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,30 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Usage example
+
+A two-line drop (header plus one order):
+
+```csv
+id,symbol,side,qty,cents
+A1,ACME,buy,100,12345
+```
+
+`read_drop` parses each row and converts `cents` to an integer. `publish` then writes one JSON event per unique `id`, with keys sorted:
+
+```python
+import sys
+
+from src.ingest import read_drop
+from src.publish import publish
+
+events = read_drop("DROP.csv")
+publish(events, sys.stdout)
+```
+
+```json
+{"cents": 12345, "id": "A1", "qty": "100", "side": "buy", "symbol": "ACME"}
+```
+
+Rows that repeat an earlier `id` are skipped, so each order produces at most one event.
