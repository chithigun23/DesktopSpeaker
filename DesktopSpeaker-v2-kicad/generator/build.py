"""Draws the whole v2 schematic. python generator/build.py, then generator/check.py"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import DATE, SHEETS
from schgen import Sheet, uid
import sheets_power, sheets_logic, sheets_audio  # noqa: they fill SHEETS

V2, PROJECT = HERE.parent, "DesktopSpeaker-v2"
RAILS = {"GND", "+3V3", "+5V", "+3V3A", "+4V5", "-4V5", "SYS"}
# sheet: x, y on the first page, ports on the left, ports on the right. Reference numbers run on through the sheets in this order: R1, R2, ... (kept short so more of them fit on the board)
PLACE = [
    ("USB_PD", 12, 14, [], ["PD_OUT", "USB_DP", "USB_DM", "PD_SCL", "PD_SDA", "PLUG_EVENT"]),
    ("Charger", 48, 14, ["PD_OUT", "I2C_SCL", "I2C_SDA", "CHG_CE_N"], ["BAT", "NTC", "CHG_INT_N"]),
    ("Battery", 86, 14, ["BAT", "NTC"], []),
    ("Supplies", 122, 14, ["EN_5V"], []),
    ("MCU", 65, 32, ["USB_DP", "USB_DM", "PD_SCL", "PD_SDA", "PLUG_EVENT", "CHG_INT_N", "CHG_CE_N", "ESP_EN", "ESP_IO0", "ESP_RX", "ESP_TX", "I2S1_SDI", "ENC_A", "ENC_B", "BTN_ENC_N", "BTN_POWER_N",
                     "LED_R_N", "LED_G_N", "LED_B_N", "AUX_DET", "I2S2_SDI"],
     ["EN_5V", "I2C_SCL", "I2C_SDA", "AMP_PDN_N", "AMP_FAULT_N", "I2S1_CK", "I2S1_WS", "I2S1_SDO", "I2S2_CK", "I2S2_WS", "I2S2_SDO", "I2S2_MCK", "I2S3_CK", "I2S3_WS", "I2S3_SDO",
      "DAC_UNMUTE", "HP_EN", "HP_RELAY", "HP635_DET", "HP35_DET", "BAL_DET"]),
    ("Radio", 12, 32, [], ["ESP_EN", "ESP_IO0", "ESP_RX", "ESP_TX", "I2S1_SDI", "I2S1_CK", "I2S1_WS"]),
    ("Controls", 12, 48, [], ["ENC_A", "ENC_B", "BTN_ENC_N", "BTN_POWER_N", "LED_R_N", "LED_G_N", "LED_B_N"]),
    ("Aux_in", 12, 64, [], ["AUX_DET", "I2S2_SDI", "I2S2_CK", "I2S2_WS", "I2S2_MCK"]),
    ("Amplifiers", 122, 32, ["I2C_SCL", "I2C_SDA", "AMP_PDN_N", "AMP_FAULT_N", "I2S1_CK", "I2S1_WS", "I2S1_SDO", "I2S2_CK", "I2S2_WS", "I2S2_SDO"], []),
    ("Headphones", 122, 52, ["I2S3_CK", "I2S3_WS", "I2S3_SDO", "DAC_UNMUTE", "HP_EN", "HP_RELAY", "HP635_DET", "HP35_DET", "BAL_DET"], []),
]


def draw():
    """root sheet, child sheets, and {(final reference, pin): intended net}"""
    root = Sheet(PROJECT, "Desktop Speaker v2", DATE, paper="A3")
    root.text(8, 6, "Desktop Speaker v2: 4S battery, all-digital audio, HD 660S2 headphone output", 2.5, True)
    root.text(8, 9, "Drawn by generator/build.py: change the sheets there, not here, or the next build overwrites the change. Supplies (SYS, +5 V, +3.3 V, +3.3 V analogue) join the sheets by name.")
    children, intent, count = [], {}, {}
    drawn = {p[0]: SHEETS[p[0]]() for p in PLACE}; number = {n: {} for n in drawn}
    for late in (False, True, 2):
        for name, s in drawn.items():
            for o in sorted((o for o in s.parts if o.late == late), key=lambda o: int(re.search(r"\d+", o.ref)[0])):
                pre = o.ref.rstrip("0123456789"); count[pre] = count.get(pre, 0) + 1; number[name][o.ref] = f"{pre}{count[pre]}"
    for i, (name, x, y, left, right) in enumerate(PLACE):
        s = drawn[name]
        w, h = 17, max(len(left), len(right)) + 1
        shape = {l[0]: l[5] for l in s.labels}
        assert set(left) | set(right) == set(shape), (name, set(left) ^ set(right) ^ set(shape))
        pts = {p: (float(x), float(y + 1 + k)) for k, p in enumerate(left)} | {p: (float(x + w), float(y + 1 + k)) for k, p in enumerate(right)}
        for p, (px, py) in pts.items():
            root.tag(p, px + (-8 if px == x else 8), py, px)
        c = dict(name=name, file=f"{name}.kicad_sch", uuid=uid(PROJECT, name), box=(x, y, w, h), pts=pts, shape=shape)
        root.children.append(c)
        refs = number[name]
        for net, v in s.expect.items():
            key = net if net in RAILS or net in shape else f"{name}/{net}"
            for r, p in v:
                if not r.startswith("#"):
                    for q_ in p.strip("[]").split(","):   # KiCad stacks several pads on one drawn pin
                        assert (refs[r], q_) not in intent, (name, net, r, p)
                        intent[refs[r], q_] = key
        children.append((s, c, refs))
    return root, children, intent


if __name__ == "__main__":
    root, children, _ = draw()
    for s, c, refs in children:
        s.render(V2 / c["file"], PROJECT, f"/{root.uuid}/{c['uuid']}", refs)
    root.render(V2 / f"{PROJECT}.kicad_sch", PROJECT)
    pro = V2 / f"{PROJECT}.kicad_pro"
    if not pro.exists():
        pro.write_text('{\n  "meta": {\n    "filename": "%s",\n    "version": 3\n  }\n}\n' % pro.name, encoding="utf-8", newline="\n")
    print(len(children), "sheets,", sum(not o.ref.startswith("#") for s, *_ in children for o in s.parts), "parts")
