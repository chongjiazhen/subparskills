 M README.md
?? src/__pycache__/
diff --git a/README.md b/README.md
index 8bb8a4b..add0ae3 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,29 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A drop is a CSV with a header row. `cents` is read as an integer; other columns pass through unchanged. For this two-line drop:
+
+```csv
+id,symbol,side,cents
+A1,ACME,buy,12550
+```
+
+`read_drop` and `publish` produce one JSON event per unique `id`, with keys sorted:
+
+```python
+import sys
+
+from src.ingest import read_drop
+from src.publish import publish
+
+publish(read_drop("DROP.csv"), sys.stdout)
+```
+
+```json
+{"cents": 12550, "id": "A1", "side": "buy", "symbol": "ACME"}
+```
+
+Rows that repeat an earlier `id` are skipped.
