"""Parts list with prices. bom.py [folder] reads the drawn sheets and shops.json, looks up every order number with the library's parts.py, and writes parts-list.csv and one list per shop.
Prices read by hand (shops.json, "web") are used when the Mouser API gives nothing, and always when they name another shop.
A lookup that worked is kept in prices.json in that folder; delete that file to ask the shops again. Prices are AUD for one piece at the bought quantity, for one board."""
import csv, json, re, subprocess, sys
from collections import defaultdict
from pathlib import Path
V2 = Path(__file__).resolve().parent.parent; OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else V2.parent / "ai-files/bom/v2"; OUT.mkdir(parents=True, exist_ok=True)
TOOL = Path.home() / "claude-library/tools/parts.py"; T = json.loads((V2 / "generator/shops.json").read_text(encoding="utf-8")); CACHE = OUT / "prices.json"


def sheets():
    """order code: [refs, value, package, note], fitted parts only; plus the ones left off"""
    B, off = {}, []
    for f in V2.glob("*.kicad_sch"):
        for m in re.finditer(r"\n\t\(symbol\b.*?\n\t\)", f.read_text(encoding="utf-8"), re.S):
            if "(lib_id" not in m[0]: continue
            p = dict(re.findall(r'\(property "([^"]+)" "([^"]*)"', m[0])); ref = (re.findall(r'\(reference "([^"]+)"', m[0]) or [p["Reference"]])[-1]
            if ref[0] == "#" or p.get("MPN") in T["skip"]: continue
            if "(dnp yes)" in m[0]: off.append(ref); continue
            pack = re.search(r"_(0402|0603|0805|1206)_", p["Footprint"])
            code = T["parts"].get(p["MPN"], p["MPN"]) if p.get("MPN") else T["passives"][f"{p['Value']} {pack[1]}"]
            B.setdefault(code, [[], p["Value"], p["Footprint"].split(":")[-1], p.get("MPN", "")])[0].append(ref)
    return B, off


key = lambda r: (re.match(r"[A-Z]+", r)[0], int(re.search(r"\d+", r)[0]))
B, off = sheets(); need = {c: (len(v[0]), ",".join(sorted(v[0], key=key))) for c, v in B.items()}
for c, n, why in T["cables"]:
    need[c] = (n, why)
P = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}


def look(codes, qty):
    if not codes: return
    f = OUT / "_ask.txt"; f.write_text("\n".join(codes), encoding="utf-8")
    d = json.loads(subprocess.run([sys.executable, str(TOOL), "part", "--file", str(f), "--qty", str(qty), "--json"], capture_output=True, text=True, encoding="utf-8").stdout); f.unlink()
    n = lambda s: re.sub(r"[^A-Z0-9]", "", s.upper())
    for c in codes:
        hit = [p for p in d["parts"] if p["order_no"] == c or n(p["mpn"]) == n(c)]
        if hit: P[c] = max(hit, key=lambda p: p["stock"] or 0) | {"asked": qty}
    for x in d["problems"]: print("!", x[:200])


def web(c, q):
    """a price read by hand from the shop's website"""
    w = T["web"].get(c)
    if w and (c not in P or w[5:] or P[c]["site"] == "Mouser" and P[c].get("web")):
        P[c] = dict(site=(w[5:] or ["Mouser"])[0], order_no=w[0], mpn=c, maker=w[1], stock=w[2], aud=[v for k, v in w[3].items() if int(k) <= max(q, 1)][-1], min_order=1, asked=q, web=1)


def buy(c):
    n = need[c][0]; p = P.get(c); price = (p or {}).get("aud") or 9
    q = n + (10 if price < .15 else 2 if price < .5 else 1 if price < 1 else 0)
    return max(q, (p or {}).get("min_order") or 1)


look([c for c in need if c not in P], 1); [web(c, 1) for c in need]; by = defaultdict(list)
for c in need:
    if c in P and P[c]["asked"] != buy(c): by[buy(c)].append(c)
for q, l in by.items(): look([c for c in l if not P[c].get("web")], q); [web(c, q) for c in l]
CACHE.write_text(json.dumps(P, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
rows, tot = [], defaultdict(float)
for c in need:
    n, used = need[c]; p = P.get(c)
    if not p: rows.append(["NOT PRICED", c, c, "", n, n, used, "", "", "", ""]); continue
    q = buy(c); q = -(-q // (p["min_order"] or 1)) * (p["min_order"] or 1) if p["site"] == "LCSC" else q
    rows.append([p["site"], p["order_no"], p["mpn"], p["maker"], n, q, used, p["aud"], round(p["aud"] * q, 2), p["stock"], "SHORT" if (p["stock"] or 0) < q else ""]); tot[p["site"]] += p["aud"] * q
HEAD = ["Shop", "Order number", "Part number", "Maker", "Needed", "Quantity", "Used at", "AUD each", "AUD total", "Stock", "Problem"]
rows.sort(key=lambda r: (r[0], r[6]))
for name, sel in (("parts-list", rows), ("lcsc", [r for r in rows if r[0] == "LCSC"]), ("mouser", [r for r in rows if r[0] == "Mouser"]), ("digikey", [r for r in rows if r[0] == "Digi-Key"])):
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([HEAD, *sel])
print(len(rows), "lines,", sum(len(v[0]) for v in B.values()), "parts on the board, not fitted:", ",".join(sorted(off, key=key)))
print({k: round(v, 2) for k, v in tot.items()}); print("problems:", [(r[1], r[0], r[9], r[10]) for r in rows if r[0] == "NOT PRICED" or r[10]])
