"""All coordinates are pixels measured on the TOP reference (927x556, top-left origin)."""
REF_W, REF_H = 927, 556
OX, OY = 92, 36          # offset of the dashboard inside the supplied image
FAN_TOP, FAN_BOTTOM = 195.5, 434      # handle centre at 7 and at 0
TEMP_TOP, TEMP_BOTTOM = 170, 416      # handle centre at 30 and at 16
PM25_DEMO = 100          # demonstration value, NOT a sensor reading
PM25_GOOD_MAX = 75       # demo colour threshold, not an air-quality standard
FONT = "assets/fonts/ui.ttf"   # optional; Kivy's Roboto is used if absent
