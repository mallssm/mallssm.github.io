#!/usr/bin/env python3
"""data/ 전부를 schema/로 검사한다(GitHub Actions). jsonschema 필요."""
import json, sys
from pathlib import Path
from jsonschema import Draft202012Validator
R = Path(__file__).resolve().parents[1]
bad = 0
for name, pat in (("card", "data/cards/*.json"), ("passage", "data/passages/*/*.json"), ("overview", "data/overviews/*.json")):
    sp = R / f"schema/{name}.schema.json"
    if not sp.exists():
        continue
    v = Draft202012Validator(json.loads(sp.read_text(encoding="utf-8")))
    for f in sorted(R.glob(pat)):
        for e in v.iter_errors(json.loads(f.read_text(encoding="utf-8"))):
            bad += 1
            print(f"{f.relative_to(R)}: {'/'.join(map(str, e.path))} {e.message}")
print("스키마 검사", "통과" if not bad else f"불합격 {bad}건")
sys.exit(1 if bad else 0)
