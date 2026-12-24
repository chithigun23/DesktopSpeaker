"""Prints a KiCad DRC report by type, positions in board mm. drc.py report.json [type] [max]"""
import json, sys
from collections import defaultdict
d = json.load(open(sys.argv[1])); T = defaultdict(list)
for k in ("violations", "unconnected_items", "schematic_parity"):
    for i in d[k]:
        T[i["type"]].append(i)
for t, v in sorted(T.items(), key=lambda x: len(x[1])):
    if len(sys.argv) > 2 and sys.argv[2] not in ("all", t):
        continue
    print(f"== {t} {len(v)} {v[0]['severity']}")
    for i in v[:int(sys.argv[3]) if len(sys.argv) > 3 else 12]:
        print("  ", i["description"][-75:], "|", " / ".join(f"{q['description'][:62]} @{q['pos']['x'] - 50:.2f},{q['pos']['y'] - 50:.2f}" for q in i["items"]))
