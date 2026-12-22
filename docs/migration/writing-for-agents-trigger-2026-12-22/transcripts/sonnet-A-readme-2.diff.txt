 M README.md
diff --git a/README.md b/README.md
index 8bb8a4b..cf23a08 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,31 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A drop with two order lines under the header (`cents` is integer cents):
+
+```csv
+id,cents
+A1,1250
+A2,-300
+```
+
+Read and publish it from the repository root:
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
+This writes one JSON event per line. Repeated ids are published only once (the first one wins).
+
+```json
+{"cents": 1250, "id": "A1"}
+{"cents": -300, "id": "A2"}
+```
