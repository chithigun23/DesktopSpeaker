"""Builds the speaker's page for the internal website: python build.py OUTFOLDER MODEL.bin RENDERS
MODEL.bin comes from model.py. RENDERS is a folder with board-top.png, board-bottom.png and board-view.png (KiCad renders, see README.md)."""
import csv, datetime, hashlib, html, re, shutil, sys
from pathlib import Path
import markdown
from PIL import Image
HERE = Path(__file__).resolve().parent; AI = HERE.parents[1]; ROOT = AI.parent
OUT, MODEL, REN = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
for d in ("img", "files", "reports", "lib"):
    (OUT / d).mkdir(parents=True, exist_ok=True)

# ---- pictures
CAD = AI / "cad/v17/renders"; MIC = AI / "pcb/mic"
def picture(src, name, width=1500):
    im = Image.open(src); im = im.convert("RGBA")
    bg = Image.new("RGBA", im.size, "white") if im.getextrema()[3][0] == 255 else None      # cut the empty border off
    if bg:
        from PIL import ImageChops
        box = ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, im.getpixel((2, 2))[:3])).getbbox()
    else:
        box = im.getbbox()
    m = 14; box = (max(0, box[0] - m), max(0, box[1] - m), min(im.width, box[2] + m), min(im.height, box[3] + m)); im = im.crop(box)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    if name.endswith(".jpg"):
        b = Image.new("RGB", im.size, "white"); b.paste(im, mask=im.getchannel("A")); b.save(OUT / "img" / name, quality=88)
    else:
        (im if not bg else im.convert("RGB")).quantize(256, method=Image.Quantize.FASTOCTREE).save(OUT / "img" / name, optimize=True)
for s, n in (("1_front_left", "front.jpg"), ("6_exploded", "exploded.png"), ("4_shell_off", "shell-off.png"), ("3_underside", "underside.png"), ("7_section_woofer", "section-woofer.png"), ("8_section_pack", "section-pack.png"), ("10_microphone_section", "microphone-section.png")):
    picture(CAD / f"{s}.png", n)
for n in ("board-top", "board-bottom", "board-view"):
    picture(REN / f"{n}.png", f"{n}.png", 1800)
picture(MIC / "top.png", "mic-top.png", 1000); picture(MIC / "bottom.png", "mic-bottom.png", 1000)

# ---- diagram
def diagram():
    o = ['<svg viewBox="0 0 1170 640" style="min-width:900px" role="img" aria-label="USB-C feeds the power chip and charger, which feed the battery and all supplies. USB sound, the cable input and the radio go into the processor. The processor sends sound to the front amplifier, the woofer amplifier and the headphone amplifier."><defs>']
    for k in ("sig", "pw", "opt"):
        o.append(f'<marker id="a-{k}" class="m-{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z"/></marker>')
    o.append("</defs>")
    def box(x, y, a, b, h=62, c="", w=190):
        o.append(f'<rect class="bx {c}" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/><text class="bt" x="{x + w / 2}" y="{y + h / 2 - 4}" text-anchor="middle">{a}</text><text class="bs" x="{x + w / 2}" y="{y + h / 2 + 14}" text-anchor="middle">{b}</text>')
    def line(k, pts, label="", at=None, both=False, anchor="middle"):
        o.append(f'<polyline class="ln {k}" points="{pts}" marker-end="url(#a-{k})"' + (f' marker-start="url(#a-{k})"' if both else "") + "/>")
        if label:
            o.append(f'<text class="ll" x="{at[0]}" y="{at[1]}" text-anchor="{anchor}">{label}</text>')
    box(20, 30, "USB-C socket", "power and sound"); box(255, 30, "USB power chip", "TPS25730D, 5 to 20 V"); box(490, 30, "Charger", "BQ25798"); box(725, 30, "Supplies", "3.3 V, 5 V, +/-4.5 V")
    box(960, 30, "All chips", "processor, radio, headphones"); box(255, 140, "Battery", "4 cells, 14.4 V, 72 Wh", c="key")
    line("pw", "210,61 253,61"); line("pw", "445,61 488,61"); line("pw", "680,61 723,61"); line("pw", "915,61 958,61")
    line("pw", "447,171 540,171 540,94", "fuse, switch, slow start", (350, 219), True)
    line("pw", "650,92 650,215 820,215 820,268", "12 to 17 V", (735, 208)); line("pw", "820,332 820,368")
    box(490, 300, "Processor", "STM32H503", 200, "hub key")
    line("sig", "115,92 115,250 585,250 585,298", "USB sound", (124, 243), anchor="start")
    box(20, 300, "Microphone board", "optional, for calls", c="opt"); box(255, 300, "Radio", "ESP32, Bluetooth later"); box(20, 420, "Cable input", "3.5 mm socket"); box(255, 420, "Converter", "PCM1808")
    line("opt", "210,331 253,331"); line("opt", "447,331 488,331", both=True); line("sig", "210,451 253,451"); line("sig", "445,451 488,451")
    for y, a, b, c, d in ((270, "Front amplifier", "TAS5825M", "Two front speakers", "Dayton ND65-4"), (370, "Woofer amplifier", "TAS5825M", "Woofer", "Tang Band W3-2052SC"), (470, "Headphone amplifier", "PCM5102A, OPA1688", "Headphone sockets", "6.35, 4.4 and 3.5 mm")):
        box(725, y, a, b); box(960, y, c, d); m = y + 31
        line("sig", f"680,{m if m < 490 else 480} 700,{m if m < 490 else 480} 700,{m} 723,{m}" if m > 490 else f"680,{m} 723,{m}"); line("sig", f"915,{m} 958,{m}")
    box(255, 560, "Add-on plug", "display, remote, sensors", c="opt"); box(490, 560, "Knob, button, light", "on the top and back")
    line("opt", "350,558 350,530 530,530 530,502", both=True); line("sig", "610,558 610,502", both=True)
    return "\n".join(o) + "\n</svg>"

# ---- parts list
E_ = html.escape; rows = list(csv.DictReader(open(AI / "bom/v2/parts-list.csv", encoding="utf-8-sig"))); total = sum(float(r["AUD total"]) for r in rows)
part_rows = "\n".join("<tr>" + "".join(f"<td>{E_(r[k]).replace(',', ', ') if k == 'Used at' else E_(r[k])}</td>" for k in ("Shop", "Order number", "Part number", "Maker", "Used at")) + f'<td class="n">{r["Quantity"]}</td><td class="n">{float(r["AUD total"]):.2f}</td><td class="n">{int(r["Stock"]):,}</td></tr>' for r in rows)

# ---- files
FILES = [(AI / "DesktopSpeaker-v2-preview.pdf", "speaker-board-schematic.pdf", "Speaker board schematic, 10 sheets"), (AI / "pcb/v2/assembly.pdf", "speaker-board-assembly.pdf", "Where every part goes"), (AI / "pcb/v2/plug-fit-print-A4.pdf", "speaker-board-full-size-A4.pdf", "Full-size print to try the plugs on. Print at 100 %"),
         (AI / "pcb/mic/schematic.pdf", "microphone-board-schematic.pdf", "Microphone board schematic"), (AI / "bom/v2/parts-list.csv", "speaker-board-parts.csv", "Speaker board parts list"), (AI / "bom/mic/parts-list.csv", "microphone-board-parts.csv", "Microphone board parts list"),
         (AI / "cad/v17/step/DesktopSpeaker_v17_assembly.step", "speaker-assembly.step", "Whole speaker, 3D. The smallest board parts are left out")]
size = lambda p: f"{p.stat().st_size / 1e6:.1f} MB" if p.stat().st_size > 1e6 else f"{max(1, round(p.stat().st_size / 1e3))} kB"
frows = []
for src, name, what in FILES:
    shutil.copyfile(src, OUT / "files" / name); frows.append(f'<tr><td><a href="files/{name}">{name}</a></td><td>{what}</td><td class="n">{size(src)}</td></tr>')

ver = hashlib.sha1((HERE / "style.css").read_bytes() + (HERE / "viewer.js").read_bytes()).hexdigest()[:8]
# ---- reports, as pages
REPORTS = [("project-review-v2-2026-12-24", "why-a-second-design", "Why there is a second design"), ("v2-design-basis-2026-12-24", "design-basis", "Design basis: power, protection, plugs and what the software must do"), ("v2-pcb-layout-2026-12-24", "board-layout", "Speaker board layout, checks and reviews"), ("mic-board-2026-12-25", "microphone-board", "Microphone board"),
           ("v2-enclosure-2026-12-24", "box", "Box: fit, screws, hardware to buy"), ("v2-hand-assembly-2026-12-25", "hand-assembly", "Building the board by hand"), ("first-power-up-v1.0", "first-power-up", "First power-up, step by step"), ("battery-pack-rfq", "battery-quote-request", "Battery quote request")]
name_of = {a: b for a, b, _ in REPORTS}
for src, name, title in REPORTS:
    p = AI / "reports" / f"{src}.md"; h = markdown.markdown(p.read_text(encoding="utf-8"), extensions=["tables", "fenced_code", "sane_lists"])
    def img(m):
        f = (p.parent / m[2]).resolve(); n = f"{f.parent.name}-{f.name}"
        im = Image.open(f).convert("RGB"); im.thumbnail((1400, 1400)); im.quantize(256).save(OUT / "img" / n, optimize=True); return f'{m[1]}../img/{n}"'
    h = re.sub(r'(<img [^>]*src=")([^"]+)"', img, h)
    def link(m):
        u = m[1]
        if u.startswith(("http", "#")): return m[0]
        s = Path(u.split("#")[0]).stem
        return f'<a href="{name_of[s]}.html">{m[2]}</a>' if s in name_of else m[2]          # files that are only in the project folder lose their link
    h = re.sub(r'<a href="([^"]+)">(.*?)</a>', link, h, flags=re.S).replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    (OUT / "reports" / f"{name}.html").write_text(f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{E_(title)}</title><link rel="stylesheet" href="../style.css?v={ver}"></head><body><main class="report"><p class="back"><a href="../">Desktop speaker</a></p>\n{h}\n</main></body></html>\n', encoding="utf-8", newline="\n")

# ---- page
shutil.copyfile(MODEL, OUT / "speaker.bin")
for f in ("three.min.js", "OrbitControls.js"):
    shutil.copyfile(HERE.parent / "desktopSpeaker-site/lib" / f, OUT / "lib" / f)
for f in ("style.css", "viewer.js"):
    shutil.copyfile(HERE / f, OUT / f)
d = datetime.date.today()
t = (HERE / "page.html").read_text(encoding="utf-8")
for k, v in dict(VER=ver, DATE=f"{d.day} {d:%B %Y}", MB=f"{MODEL.stat().st_size / 1e6:.0f}", DIAGRAM=diagram(), PARTS=f"{total:.0f}", TOTAL=f"{total + 41 + 11 + 25 + 26 + 120:.0f}", LINES=str(len(rows)), ROWS=part_rows, FILES="\n".join(frows), REPORTS="\n".join(f'<li><a href="reports/{b}.html">{c}</a></li>' for _, b, c in REPORTS)).items():
    t = t.replace(f"@{k}@", v)
assert not re.search(r"@[A-Z]+@", t); (OUT / "index.html").write_text(t, encoding="utf-8", newline="\n")
print("built", OUT, sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) // 1000, "kB")
