 M README.md
diff --git a/README.md b/README.md
index 8bb8a4b..cbb7b9c 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,30 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A two-line drop, `drop.csv` (a header row, then two data rows; `cents` is integer cents):
+
+```csv
+id,cents
+A100,1250
+A101,399
+```
+
+Read it and publish the events:
+
+```python
+import sys
+from src.ingest import read_drop
+from src.publish import publish
+
+publish(read_drop("drop.csv"), sys.stdout)
+```
+
+Output, one JSON event per line (a repeated `id` is published only once):
+
+```json
+{"cents": 1250, "id": "A100"}
+{"cents": 399, "id": "A101"}
+```
