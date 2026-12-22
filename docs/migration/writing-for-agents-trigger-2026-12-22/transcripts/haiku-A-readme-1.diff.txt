 M README.md
?? src/__pycache__/
diff --git a/README.md b/README.md
index 8bb8a4b..182230e 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,28 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A two-line drop (header plus one order):
+
+```csv
+id,cents
+A-1001,1999
+```
+
+`read_drop` turns each row into a dict with `cents` as an integer, and `publish` writes one JSON line per unique `id`:
+
+```python
+import sys
+from src.ingest import read_drop
+from src.publish import publish
+
+events = read_drop("drop.csv")
+# [{'id': 'A-1001', 'cents': 1999}]
+publish(events, sys.stdout)
+```
+
+```json
+{"cents": 1999, "id": "A-1001"}
+```
