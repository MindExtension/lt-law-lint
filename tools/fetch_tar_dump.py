import sys, json, urllib.request
URL = "https://data.gov.lt/datasets/2613/versions/1410/dynamic-resource/teises_aktai/jsonl/download/"
OUT = sys.argv[1]
req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
total = kept = bad = 0
with urllib.request.urlopen(req, timeout=120) as r, open(OUT, "w", encoding="utf-8") as out:
    for raw in r:
        total += 1
        try:
            d = json.loads(raw)
        except Exception:
            bad += 1
            continue
        if d.get("galioj_busena") == "galioja":
            out.write(raw.decode("utf-8")); kept += 1
        if total % 20000 == 0:
            print(total, kept, flush=True)
print("DONE total", total, "kept", kept, "bad", bad, flush=True)
