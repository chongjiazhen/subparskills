 M README.md
diff --git a/README.md b/README.md
index 8bb8a4b..582be9c 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,33 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A two-line drop, `drop.csv` (a header, then one order per line; `cents` is integer cents):
+
+```csv
+id,cents
+A1001,1250
+A1002,-300
+```
+
+Read it and publish the events, from the repo root:
+
+```python
+import sys
+
+from src.ingest import read_drop
+from src.publish import publish
+
+publish(read_drop("drop.csv"), sys.stdout)
+```
+
+Output, one JSON event per line:
+
+```json
+{"cents": 1250, "id": "A1001"}
+{"cents": -300, "id": "A1002"}
+```
+
+Rows that repeat an `id` are published once; the first one wins.
