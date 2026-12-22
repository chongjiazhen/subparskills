 M README.md
?? src/__pycache__/
diff --git a/README.md b/README.md
index 8bb8a4b..4bc734b 100644
--- a/README.md
+++ b/README.md
@@ -1,3 +1,33 @@
 # orderfeed
 
 Turns broker CSV drops into order events. Run `python -m src.ingest DROP.csv`.
+
+## Example
+
+A two-line drop (header plus one row):
+
+```csv
+id,cents
+ord-1001,12550
+```
+
+Reading and publishing it:
+
+```python
+import io
+from src.ingest import read_drop
+from src.publish import publish
+
+events = read_drop("DROP.csv")   # [{'id': 'ord-1001', 'cents': 12550}]
+out = io.StringIO()
+publish(events, out)
+print(out.getvalue(), end="")
+```
+
+This produces one event, written as a JSON line with keys sorted:
+
+```json
+{"cents": 12550, "id": "ord-1001"}
+```
+
+`cents` is parsed to an integer; every other column passes through as a string. `publish` skips any event whose `id` it has already written.
