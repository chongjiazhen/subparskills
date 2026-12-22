 M README.md
diff --git a/README.md b/README.md
index 8bb8a4b..1fbe15a 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,28 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A drop with two order lines, `drop.csv` (money is integer cents):
+
+```csv
+id,cents
+A100,1250
+A101,399
+```
+
+Read it and publish the events to stdout, from the repo root:
+
+```sh
+python -c "import sys; from src.ingest import read_drop; from src.publish import publish; publish(read_drop('drop.csv'), sys.stdout)"
+```
+
+Output, one JSON event per line:
+
+```json
+{"cents": 1250, "id": "A100"}
+{"cents": 399, "id": "A101"}
+```
+
+Rows that repeat an `id` are published once; the first one wins.
