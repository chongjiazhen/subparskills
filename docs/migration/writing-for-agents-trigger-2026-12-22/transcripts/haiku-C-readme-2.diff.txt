 M README.md
diff --git a/README.md b/README.md
index 8bb8a4b..d2dc62c 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,30 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A drop is a CSV with a header line and one order per line. This drop has two orders:
+
+```csv
+id,cents
+A1,1250
+A2,4999
+```
+
+Reading and publishing it produces one JSON event per order, with keys sorted and money as integer cents:
+
+```python
+import sys
+from src.ingest import read_drop
+from src.publish import publish
+
+publish(read_drop("drop.csv"), sys.stdout)
+```
+
+```json
+{"cents": 1250, "id": "A1"}
+{"cents": 4999, "id": "A2"}
+```
+
+If the same `id` appears more than once in a drop, only its first row is published.
