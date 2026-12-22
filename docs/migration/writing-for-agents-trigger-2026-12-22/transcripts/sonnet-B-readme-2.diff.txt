 M README.md
diff --git a/README.md b/README.md
index 8bb8a4b..e32a69e 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,33 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A drop with two data lines under its header, `drop.csv`:
+
+```csv
+id,cents
+A1,1250
+A2,-300
+```
+
+Read it and publish the events:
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
+{"cents": 1250, "id": "A1"}
+{"cents": -300, "id": "A2"}
+```
+
+Amounts are integer cents. Rows repeating an earlier `id` are skipped.
