"""Checks the v2 schematic with KiCad itself. python generator/check.py

1. every net KiCad extracts is exactly the net the generator meant, over all sheets
2. no-connect pins are open, every symbol pin has a pad, footprints and their 3D models exist
3. drawings are tidy (no crossing wires, no text on text) and every clamping part has its note
4. KiCad's electrical rules check"""
import json, re, subprocess, sys, tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import build
from schgen import STOCK, parse

CLI = "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"
V2 = build.V2
SCH = V2 / f"{build.PROJECT}.kicad_sch"
CLAMPING = ("TVS", "TPD", "ESD", "SMBJ", "BAT54", "B340")
# pads that are empty inside the chip and may carry the trace of the pad opposite (TI SLVSBO7O table 4-2)
THROUGH = {"TPD4E05U06DQAR": {"9", "10"}}


def kicad(*a):
    for limit in (90, 400):   # kicad-cli sometimes hangs at start-up, or is slow when the PC is busy
        try:
            return subprocess.run([CLI, *map(str, a)], capture_output=True, text=True, timeout=limit)
        except subprocess.TimeoutExpired:
            print("kicad-cli was slow, trying again")
    raise SystemExit("kicad-cli hung twice")


def netlist(tmp):
    out = Path(tmp) / "v2.net"
    r = kicad("sch", "export", "netlist", "-o", out, SCH)
    if not out.exists():
        raise SystemExit(r.stdout + r.stderr)
    nets = {}
    for x in parse(out.read_text(encoding="utf-8")):
        if isinstance(x, list) and x[0] == "nets":
            for net in x[1:]:
                if isinstance(net, list):
                    name = next(i[1] for i in net if i[0] == "name").strip('"')
                    nets[name] = {(d["ref"], d["pin"]) for d in ({e[0]: e[1].strip('"') for e in i[1:]} for i in net if i[0] == "node")}
    return nets


def erc(tmp):
    out = Path(tmp) / "erc.json"
    kicad("sch", "erc", "--format", "json", "--severity-all", "-o", out, SCH)
    return [(s["path"], v) for s in json.loads(out.read_text(encoding="utf-8"))["sheets"] for v in s["violations"]]


def footprint(fp):
    lib, name = fp.split(":")
    p = (V2 / "lib/DS2.pretty" if lib == "DS2" else STOCK.parent / f"footprints/{lib}.pretty") / f"{name}.kicad_mod"
    return p.read_text(encoding="utf-8") if p.exists() else None


def model_ok(t):
    m = re.search(r'\(model "([^"]+)"', t)
    if not m:
        return False
    p = m[1].replace("${KIPRJMOD}", str(V2)).replace("${KICAD10_3DMODEL_DIR}", str(STOCK.parent / "3dmodels")).replace("${MY_KICAD_LIB}", str(Path.home() / "Documents/kicad-library"))
    p = Path(p)
    return any(q.exists() for q in (p, p.with_suffix(".step"), p.with_suffix(".stp"), p.with_suffix(".stpZ")))


def main():
    bad, notes = [], []
    root, children, intent = build.draw()
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(2) as ex:
        a, b = ex.submit(netlist, tmp), ex.submit(erc, tmp)
        nets, viol = a.result(), b.result()
    where = {p: n for n, v in nets.items() for p in v}
    want = defaultdict(set)
    for p, n in intent.items():
        want[n].add(p)
    for n, v in sorted(want.items()):
        got = {where.get(p) for p in v}
        if len(got) != 1 or None in got:
            bad.append(f"net {n} is split or open: " + "; ".join(f"{g}: {sorted(p for p in v if where.get(p) == g)}" for g in got))
        elif nets[got := got.pop()] != v:
            bad.append(f"net {n}: also joined to {sorted(nets[got] - v)}")
    for n, v in nets.items():
        if len(v) > 1 and not v & set(intent):
            bad.append(f"KiCad joins {sorted(v)}, which nobody meant")
    missing = set()
    for s, c, refs in children:
        T = c["name"]
        bad += [f"{T}: {x}" for x in s.untidy()]
        for o in s.parts:
            if o.ref.startswith("#"):
                continue
            r = refs[o.ref]
            if any(k in o.value.upper() for k in CLAMPING) and o.ref not in s.clamped:
                bad.append(f"{T}: {r} {o.value} clamps a voltage but has no note")
            real = {q for k in o.d.pins for q in k.strip("[]").split(",")}
            for k, (name, kind, _) in o.d.pins.items():
                for q in k.strip("[]").split(","):
                    if (r, q) not in intent and len(nets.get(where.get((r, q)), ())) > 1:
                        bad.append(f"{T}: {r} pin {q} ({name}) is joined but not in the plan")
                    if kind == "no_connect" and (r, q) in intent and q not in THROUGH.get(o.value, ()):
                        bad.append(f"{T}: {r} pin {q} is NC but wired")
            t = footprint(o.fp) if ":" in o.fp else None
            if t is None:
                bad.append(f"{T}: {r} {o.value}: footprint {o.fp!r} not found"); continue
            pads = set(re.findall(r'\(pad "([^"]+)"', t))
            if real - pads:
                bad.append(f"{T}: {r} {o.value}: pins without a pad {sorted(real - pads)}")
            if pads - real:
                notes.append(f"{r} {o.value}: pads without a pin {sorted(pads - real)}")
            if not model_ok(t) and "TagConnect" not in o.libid:
                missing.add(f"{o.value} ({o.fp.split(':')[1]})")
    bad += [f"root: {x}" for x in root.untidy()]
    for path, v in viol:
        line = f'ERC {v["severity"]} {path} {v["type"]}: {v["description"]} {[(i["description"], i["pos"]) for i in v["items"]]}'
        bad.append(line)
    print(f"{len(want)} nets and {len(intent)} pins compared with KiCad's netlist, {len(viol)} ERC messages")
    for x in bad:
        print("FAIL", x)
    for x in notes:
        print("note", x)
    for x in sorted(missing):
        print("no 3D model:", x)
    print("FAILED" if bad else "ALL OK", len(bad))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
