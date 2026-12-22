 M README.md
diff --git a/README.md b/README.md
index 8bb8a4b..fab2b07 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,30 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A drop is a CSV with an `id` and an integer `cents` column. A two-line drop:
+
+```csv
+id,cents
+A-100,1250
+```
+
+Reading and publishing it:
+
+```python
+import sys
+from src.ingest import read_drop
+from src.publish import publish
+
+publish(read_drop("DROP.csv"), sys.stdout)
+```
+
+produces one event per unique `id`, as JSON lines with sorted keys:
+
+```json
+{"cents": 1250, "id": "A-100"}
+```
+
+Rows with a repeated `id` are dropped after the first occurrence.
