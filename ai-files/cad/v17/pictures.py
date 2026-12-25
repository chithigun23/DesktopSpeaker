"""Pictures for the report, in renders/."""
import os, sys, time
import params as P, store, render as R
O = os.path.join(P.HERE, 'renders'); os.makedirs(O, exist_ok=True)
if __name__ == '__main__':
    t = time.time(); p, _ = store.get(); mesh = {n: R.poly(q.shape) for n, q in p.items()}
    # tiny board parts in one go
    def it(f, off=lambda n, g: (0, 0, 0), alpha=None):
        return [(mesh[n], q.col, (alpha or {}).get(n, q.alpha), off(n, q.group)) for n, q in p.items() if f(n, q.group) and mesh[n] is not None]
    pic = lambda name, items, view, **k: (R.picture(items, os.path.join(O, name + '.png'), view, **k), print(name, round(time.time() - t, 1), flush=True))
    real = lambda n, g: not n.startswith('Bend')
    skin = lambda n, g: g in ('base', 'shell', 'plate_side', 'plate_rear', 'plate_screws', 'grille', 'knob', 'feet', 'hatch', 'hatch_screws', 'shell_screws', 'woofer', 'woofer_screws', 'drivers', 'board') and not n.startswith('BP_R_') and not n.startswith('BP_C_')
    want = sys.argv[1:]
    go = lambda n: not want or n in want
    if go('1'): pic('1_front_left', it(skin), (-1, -1.35, .75), zoom=1.12)
    if go('2'): pic('2_rear_right', it(skin), (.95, 1.35, .7), zoom=1.12)
    if go('3'): pic('3_underside', it(skin), (-.55, -.9, -1.4), zoom=1.12, up=(0, 1, 0))
    if go('4'): pic('4_shell_off', it(lambda n, g: g in ('base', 'roof', 'roof_screws', 'board', 'board_screws', 'gland', 'feet', 'woofer', 'pack') or n.startswith('Plug')), (.55, -1, 1.15), zoom=1.15)
    if go('5'): pic('5_base_open', it(lambda n, g: g in ('base', 'woofer', 'woofer_screws', 'gland', 'feet')), (.35, -.75, 1.5), zoom=1.15)
    if go('6'):
        up = dict(knob=150, shell=95, board=48, board_screws=62, roof=22, roof_screws=34, woofer=0, gland=14, cables=48, plate_side=95, plate_rear=95, plate_screws=95, drivers=95, driver_screws=95, grille=95, pack=-75, hatch=-105, hatch_screws=-125, woofer_screws=-60, shell_screws=-60, feet=-30)
        def off(n, g):
            z = up.get(g, 0) + (95 - 0 if g == 'shell' and False else 0)
            y = {'drivers': -70, 'driver_screws': -95, 'grille': -125, 'plate_rear': 40, 'plate_screws': 0}.get(g, 0); x = -40 if g == 'plate_side' else 0
            if g == 'plate_screws': x, y = (-65, 0) if 'side' in n else (0, 65)
            if g == 'woofer': z = 75 if False else 0
            return (x, y, z)
        pic('6_exploded', it(real, off), (-.95, -1.5, .55), zoom=1.12, size=(1500, 1700))
    if go('10'): pic('10_microphone_section', it(real), (-1, 0, 0), cut=((1.1, 0, 0), (-1, 0, 0)), parallel=True, focus=((1.1, 37, 73), 42), size=(1600, 1000), labels=[
        ('sound hole, drilled open only when fitted', (0, 34, 89), (0, 27.6, 81)), ('gasket', (0, 17, 86), (0, 25.1, 77)), ('microphone', (0, 14, 70), (0, 27, 74.8)), ('microphone board', (0, 45, 86.5), (0, 38, 76)), ('cable plug', (0, 60, 78), (0, 46, 73)), ('roof screw', (0, 24, 56), (0, 33.5, 60.5)), ('woofer cable plug', (0, 62, 60), (0, 51, 66))])
    if go('11'): pic('11_shell_inside_microphone', it(lambda n, g: g == 'shell' and not n.startswith(('Plug', 'Bend'))), (.25, .9, -1.1), zoom=1.5, up=(0, 0, -1))
    x = P.WF_X
    if go('7'): pic('7_section_woofer', it(real), (-1, 0, 0), cut=((x, 0, 0), (-1, 0, 0)), parallel=True, zoom=1.35, size=(1600, 1000), labels=[
        ('woofer, fires down', (0, 175, 20), (-30, 118, 25)), ('sealed woofer chamber', (0, 178, 44), (-30, 146, 44)), ('board', (0, 176, 66), (-30, 146, 62.8)), ('front chamber', (0, -14, 72), (-30, 40, 66)), ('grille', (0, -14, 40), (-30, 1, 40)), ('guard', (0, 104, -16), (-20, 104, 1))])
    if go('8'): pic('8_section_pack', it(real), (1, 0, 0), cut=((49.0, 0, 0), (1, 0, 0)), parallel=True, zoom=1.35, size=(1600, 1000), labels=[
        ('4S1P pack', (90, 101, 26), (55, 101, 26)), ('vent slots', (90, 100, -16), (55, 95, 1)), ('cable gland', (90, 78, 92), (55, 78, 55)), ('front driver', (90, -14, 42), (50, 30, 42)), ('pack bay, vented', (90, 178, 44), (55, 146, 40))])
    if go('9'): pic('9_section_sockets', it(real), (0, 0, 1), up=(0, -1, 0), cut=((0, 0, 66.6), (0, 0, 1)), parallel=True, zoom=1.25, size=(1600, 1400), labels=[
        ('4.4 mm', (-105, P.by(P.HP44_Y), 80), (-78, P.by(P.HP44_Y), 66)), ('6.35 mm', (-105, P.by(P.HP635_Y), 80), (-79, P.by(P.HP635_Y), 66)), ('3.5 mm', (-105, P.by(P.HP35_Y), 80), (-78, P.by(P.HP35_Y), 66)),
        ('aux', (P.bx(P.AUX_X), 172, 80), (P.bx(P.AUX_X), 154, 66)), ('power button', (P.bx(P.BTN_X), 172, 80), (P.bx(P.BTN_X), 156, 66)), ('USB-C', (P.bx(P.USB_X), 172, 80), (P.bx(P.USB_X), 154, 66)), ('antenna', (62, P.by(69), 80), (P.BX0 + 3, P.by(69), 66)), ('rocker', (100, 40, 80), (82, 40, 66)), ('battery plug', (66, 77, 80), (38, 77, 70)), ('rocker plug', (66, 93, 80), (38, 93, 70))])
