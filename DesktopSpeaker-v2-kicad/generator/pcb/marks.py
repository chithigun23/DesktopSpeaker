"""Words on the silkscreen: text, x, y, height, rotation. And the logo's place"""
LOGO = (93.5, 74.0)
TEXT = [
    ("WOOFER", 41.2, 3.2, 1.0, 0), ("+", 28.95, 11.4, 1.0, 0), ("-", 33.05, 11.4, 1.0, 0),
    ("LEFT", 46.2, 6.5, 1.0, 0), ("+", 52, 11.0, 1.0, 0), ("-", 55, 11.0, 1.0, 0),
    ("RIGHT", 74.9, 4.2, 1.0, 90), ("+", 67, 11.1, 1.0, 0), ("-", 70, 11.1, 1.0, 0),
    # battery pins, the column next to the text: + pack, - ground, T thermistor
    ("+", 14.2, 22.2, 1.0, 0), ("T", 14.2, 19.2, 1.0, 0), ("T", 14.2, 16.2, 1.0, 0), ("-", 14.2, 13.2, 1.0, 0),
    ("AUX IN", 88.6, 78.3, 1.0, 0), ("PHONES", 96, 70.9, 1.0, 0), ("BALANCED", 96.1, 30.2, 1.0, 0), ("POWER", 56.8, 86.3, 1.0, 0),
    ("BATTERY 4S", 13.2, 6.2, 1.0, 0), ("SWITCH", 14.5, 34.2, 1.0, 90),
]
REF = {"U601": (10.5, 80.2, 0)}      # references placed by hand
