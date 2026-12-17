import base64
import json
import re
from pathlib import Path

data = json.load(open("post1.json", encoding="utf-8"))
html = data[0]["content"]
print(f"HTML length: {len(html):,} chars (expected ~1,833,000)")

if len(html) < 1_800_000:
    raise SystemExit("STOP: Supabase UI truncated the export. Extract via manage.py shell after Jan 6 instead.")

pattern = re.compile(r"data:image/([^;]+);base64,([A-Za-z0-9+/=]+)")
counter = 0

def save_and_replace(match):
    global counter
    counter += 1
    ext = "jpg" if match.group(1).lower() == "jpeg" else match.group(1).lower()
    filename = f"blog_img_{counter}.{ext}"
    raw = base64.b64decode(match.group(2))
    Path(filename).write_bytes(raw)
    print(f"Saved {filename} ({len(raw):,} bytes)")
    return f"__REPLACE_URL_{counter}__"

cleaned = pattern.sub(save_and_replace, html)
Path("post1_cleaned.html").write_text(cleaned, encoding="utf-8")
print(f"Done. Extracted {counter} files and wrote post1_cleaned.html")