 M README.md
?? src/__pycache__/
diff --git a/README.md b/README.md
index 8bb8a4b..738ac45 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,22 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A drop is a CSV with an `id` and a `cents` column (integer cents). For example, this two-line drop:
+
+```csv
+id,cents
+A-1,1250
+A-2,399
+```
+
+produces these two events, one JSON object per line with keys sorted:
+
+```json
+{"cents": 1250, "id": "A-1"}
+{"cents": 399, "id": "A-2"}
+```
+
+`publish` skips any event whose `id` it has already written.
