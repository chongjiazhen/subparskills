 M README.md
?? src/__pycache__/
diff --git a/README.md b/README.md
index 8bb8a4b..8586efc 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,20 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Usage example
+
+A drop is a CSV with a header row and one row per order. Only `id` and `cents` are used by the code; other columns pass through unchanged. For example, this two-line drop:
+
+```csv
+id,symbol,side,cents
+A-1001,ACME,BUY,12550
+```
+
+is read by `read_drop` into one record with `cents` converted to an integer, and `publish` writes one JSON event per unique `id` (keys sorted):
+
+```json
+{"cents": 12550, "id": "A-1001", "side": "BUY", "symbol": "ACME"}
+```
+
+Rows with a repeated `id` are dropped, so only the first event for each id is published.
