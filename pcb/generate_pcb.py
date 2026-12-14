#!/usr/bin/env python3
"""ESP32 dual-universe DMX board generator (v0.3.0) -> Gerber/Excellon/CPL/BOM (JLCPCB).
Coordinates: mm, Y up, origin bottom-left of the board."""
import math, os, sys, csv
from collections import defaultdict

OUT = sys.argv[1]
NAME = "esp32-dmx"
VERSION = "0.3.0"
W, H = 72.0, 60.0
MX, MY = 48.0, 47.25            # ESP32 module body centre
CLR_PLANE = 0.30                # bottom plane clearance to non-GND copper
EDGE_INSET = 0.40
KEEP = (MX - 11.0, MY + 6.2, MX + 11.0, H)   # antenna keep-out (no copper, both layers)

# ------------------------------------------------------------------ data
smd = []      # dict(ref,num,x,y,w,h,net)
tht = []      # dict(ref,name,x,y,d,drill,net[,slot=(dx,dy) half-length vector])
vias = []     # dict(x,y,net)
tracks = []   # dict(layer,net,pts,w)
holes = []    # NPTH (x,y,d)
slotted = []  # unused placeholder
silk_lines = []   # (p,q,w)
silk_text = []    # (s,x,y,h)
parts = []    # placement records for CPL

def rot(x, y, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (round(x * c - y * s, 4), round(x * s + y * c, 4))

FP = {}
FP['R0603'] = [(1, -0.825, 0, 0.8, 0.95), (2, 0.825, 0, 0.8, 0.95)]
FP['C0603'] = FP['R0603']
FP['LED0603'] = FP['R0603']          # pad1 = cathode (left), pad2 = anode
FP['C0805'] = [(1, -0.95, 0, 1.0, 1.45), (2, 0.95, 0, 1.0, 1.45)]
FP['F1206'] = [(1, -1.6, 0, 1.2, 1.8), (2, 1.6, 0, 1.2, 1.8)]
FP['SOD123'] = [(1, -1.7, 0, 1.0, 1.4), (2, 1.7, 0, 1.0, 1.4)]   # pad 1 = cathode
FP['SOIC8'] = [(i, -2.7, round(1.905 - (i - 1) * 1.27, 4), 1.6, 0.6) for i in range(1, 5)] + \
              [(i, 2.7, round(-1.905 + (i - 5) * 1.27, 4), 1.6, 0.6) for i in range(5, 9)]
FP['SOT223'] = [(1, -3.15, 2.3, 2.0, 1.5), (2, -3.15, 0, 2.0, 1.5), (3, -3.15, -2.3, 2.0, 1.5),
                (4, 3.15, 0, 2.0, 3.8)]
esp = []
for k in range(1, 15):
    esp.append((k, -8.75, round(5.26 - (k - 1) * 1.27, 4), 1.5, 0.9))
for k in range(15, 25):
    esp.append((k, round(-5.715 + (k - 15) * 1.27, 4), -12.5, 0.9, 1.5))
for k in range(25, 39):
    esp.append((k, 8.75, round(-11.25 + (k - 25) * 1.27, 4), 1.5, 0.9))
FP['ESP32'] = esp

padpos = {}

def place(ref, fp, cx, cy, rdeg, nets, comment='', value='', lcsc='', pkg=''):
    for (num, px, py, w, h) in FP[fp]:
        rx, ry = rot(px, py, rdeg)
        if int(round(rdeg)) % 180 == 90:
            w, h = h, w
        net = nets.get(num) or f'NC_{ref}_{num}'
        smd.append(dict(ref=ref, num=num, x=round(cx + rx, 4), y=round(cy + ry, 4), w=w, h=h, net=net, mexp=0.1))
        padpos[(ref, num)] = (round(cx + rx, 4), round(cy + ry, 4))
    parts.append(dict(ref=ref, x=cx, y=cy, rot=rdeg, comment=comment, value=value, lcsc=lcsc, pkg=pkg))

def P(ref, num): return padpos[(ref, num)]
def T(layer, net, pts, w=0.25): tracks.append(dict(layer=layer, net=net, pts=pts, w=w))
def V(x, y, net): vias.append(dict(x=x, y=y, net=net))
def THT(ref, name, x, y, d, drill, net, slot=None):
    tht.append(dict(ref=ref, name=name, x=x, y=y, d=d, drill=drill, net=net, slot=slot)); padpos[(ref, name)] = (x, y)
def slot_ends(t):
    sx, sy = t['slot']; return ((t['x'] - sx, t['y'] - sy), (t['x'] + sx, t['y'] + sy))

# ------------------------------------------------------------------ placement
place('U1', 'ESP32', MX, MY, 0,
      {1: 'GND', 2: '3V3', 3: 'EN', 8: 'DI1', 11: 'DI0', 15: 'GND', 25: 'IO0', 30: 'LED_G', 31: 'LED_B', 34: 'RXD', 35: 'TXD', 38: 'GND'},
      'ESP32-WROOM-32E-N4', '', 'C701341', 'SMD,18x25.5mm')
UX = 31.0
place('U3', 'SOIC8', UX, 43.0, 180, {2: '3V3', 3: '3V3', 4: 'DI1', 5: 'GND', 6: 'A1', 7: 'B1', 8: '3V3'},
      'SP3485EN-L/TR', '', 'C8963', 'SOIC-8')
place('U2', 'SOIC8', UX, 26.0, 180, {2: '3V3', 3: '3V3', 4: 'DI0', 5: 'GND', 6: 'A0', 7: 'B0', 8: '3V3'},
      'SP3485EN-L/TR', '', 'C8963', 'SOIC-8')
place('U4', 'SOT223', 58.0, 18.8, 90, {1: 'GND', 2: '3V3', 3: '5V', 4: '3V3'},
      'AMS1117-3.3', '', 'C6186', 'SOT-223')
place('C1', 'C0805', 63.0, 15.7, 90, {1: 'GND', 2: '5V'}, '10uF', '10uF', 'C15850', '0805')
place('C2', 'C0805', 58.0, 25.0, 0, {1: '3V3', 2: 'GND'}, '22uF', '22uF', 'C45783', '0805')
place('C3', 'C0603', 25.8, 39.5, 0, {1: 'GND', 2: '3V3'}, '100nF', '100nF', 'C14663', '0603')
place('C4', 'C0603', 25.8, 22.5, 0, {1: 'GND', 2: '3V3'}, '100nF', '100nF', 'C14663', '0603')
place('C5', 'C0603', 36.0, 52.5, 90, {1: '3V3', 2: 'GND'}, '100nF', '100nF', 'C14663', '0603')
place('C6', 'C0805', 34.0, 52.6, 90, {1: '3V3', 2: 'GND'}, '10uF', '10uF', 'C15850', '0805')
place('C7', 'C0603', 26.0, 48.7, 90, {1: 'GND', 2: 'EN'}, '1uF', '1uF', 'C15849', '0603')
place('R1', 'R0603', 28.6, 50.6, 90, {1: 'EN', 2: '3V3'}, '10k', '10k', 'C25804', '0603')
place('R2', 'R0603', 63.0, 18.7, 90, {1: '5V', 2: 'LEDA'}, '1k', '1k', 'C21190', '0603')
place('LED1', 'LED0603', 63.0, 22.4, 270, {1: 'GND', 2: 'LEDA'}, 'Red LED', 'Red', 'C2286', '0603')
# input protection: PTC fuse -> TVS across the fused rail -> Schottky (reverse-polarity block) -> 5V
place('F1', 'F1206', 53.4, 10.05, 0, {1: 'VBUS', 2: 'VF'}, 'PTC 1.1A 6V', '1.1A', 'C22366107', '1206')
place('D1', 'SOD123', 58.65, 10.05, 180, {1: '5V', 2: 'VF'}, 'B5819W Schottky', '40V 1A', 'C8598', 'SOD-123')
place('D2', 'SOD123', 55.0, 6.4, 270, {1: 'VF', 2: 'GND'}, 'SMF5.0A TVS', '5V', 'C3035812', 'SOD-123FL')
place('R5', 'R0603', 42.75, 10.8, 90, {1: 'CC1', 2: 'GND'}, '5.1k', '5.1k', 'C23186', '0603')
place('R6', 'R0603', 45.75, 10.8, 90, {1: 'CC2', 2: 'GND'}, '5.1k', '5.1k', 'C23186', '0603')
place('R3', 'R0603', 60.9, 42.35, 0, {1: 'LED_G', 2: 'LEDGA'}, '1k', '1k', 'C21190', '0603')
place('LED2', 'LED0603', 64.0, 42.35, 180, {1: 'GND', 2: 'LEDGA'}, 'Green LED', 'Green', 'C72043', '0603')
place('R4', 'R0603', 60.9, 44.0, 0, {1: 'LED_B', 2: 'LEDBA'}, '100R', '100R', 'C22775', '0603')
place('LED3', 'LED0603', 64.0, 44.0, 180, {1: 'GND', 2: 'LEDBA'}, 'Blue LED', 'Blue', 'C72041', '0603')

# C5/C6: pad1 after rot90 is the lower pad (touches 3V3 track), pad2 the upper (GND)

# ---- USB-C receptacle (Korean Hroparts TYPE-C-31-M-12, LCSC C165948): power only (VBUS, GND, CC1, CC2)
# Geometry from KiCad footprint USB_C_Receptacle_HRO_TYPE-C-31-M-12 (KiCad coords are y-down, so by = cy - fy).
USBX, USBY = 44.0, 3.9            # footprint origin; board edge y=0 sits at footprint y=+3.9
usb_nets = {-3.25: 'GND', -2.45: 'VBUS', -1.75: 'NC_J1_B8', -1.25: 'CC1', -0.75: 'NC_J1_B7', -0.25: 'NC_J1_A6',
            0.25: 'NC_J1_A7', 0.75: 'NC_J1_B6', 1.25: 'NC_J1_A8', 1.75: 'CC2', 2.45: 'VBUS', 3.25: 'GND'}
for k, (fx, net) in enumerate(usb_nets.items()):
    wide = abs(fx) > 2.0
    w = 0.6 if wide else 0.3
    smd.append(dict(ref='J1', num=f'P{k + 1}', x=round(USBX + fx, 4), y=round(USBY + 4.045, 4), w=w, h=1.45,
                    net=net, mexp=0.1 if wide else 0.0))
    padpos[('J1', f'P{k + 1}')] = (round(USBX + fx, 4), round(USBY + 4.045, 4))
parts.append(dict(ref='J1', x=USBX, y=USBY, rot=0, comment='USB-C 16P receptacle', value='USB-C', lcsc='C165948', pkg='SMD,8.94x7.35mm'))
USB_UP = USBY + 4.045                               # pad row y
# shield tabs: oval plated slots 1.0 x 1.6 / 1.0 x 2.1, drill 0.65 wide (JLCPCB min slot width)
for i, (fx, fy, hl) in enumerate([(-4.32, 1.05, 0.3), (4.32, 1.05, 0.3), (-4.32, -3.13, 0.55), (4.32, -3.13, 0.55)]):
    THT('J1', f'S{i + 1}', round(USBX + fx, 4), round(USBY - fy, 4), 1.0, 0.65, 'GND', slot=(0.0, hl))
for fx in (-2.89, 2.89): holes.append((round(USBX + fx, 4), round(USBY + 2.6, 4), 0.65))   # locator pegs (NPTH)

# ---- XLR-3 female, PCB horizontal (Neutrik NC3FAH1, LCSC C368476), geometry from KiCad Jack_XLR_Neutrik_NC3FAH1_Horizontal
# footprint is rotated 180 deg so the socket faces the left board edge: bx = X0 - fx, by = Y0 + fy (fy in KiCad y-down)
XLR_X0 = 12.0
def xlr(ref, axis_y, sig):
    y0 = axis_y - 3.81
    THT(ref, '1', XLR_X0 - 0.0, y0 + 0.0, 3.4, 1.6, 'GND')
    THT(ref, '2', XLR_X0 + 0.635, y0 + 7.62, 3.4, 1.6, sig + 'B')
    THT(ref, '3', XLR_X0 + 4.45, y0 + 3.81, 2.9, 1.2, sig + 'A')
    holes.append((XLR_X0 - 8.89, y0 + 0.0, 1.6)); holes.append((XLR_X0 - 3.81, y0 + 7.62, 1.6))
XLR1_Y, XLR2_Y = 20.5, 46.5
xlr('J2', XLR1_Y, '')      # universe 0 : nets 'A'/'B' -> renamed below
xlr('J3', XLR2_Y, '')
for t in tht:
    if t['ref'] == 'J2' and t['net'] in ('A', 'B'): t['net'] += '0'
    if t['ref'] == 'J3' and t['net'] in ('A', 'B'): t['net'] += '1'

def sw(ref, cx, cy, tl, br):
    THT(ref, 'TL', cx - 3.25, cy + 2.25, 2.0, 1.1, tl)
    THT(ref, 'BR', cx + 3.25, cy - 2.25, 2.0, 1.1, br)
    THT(ref, 'TR', cx + 3.25, cy + 2.25, 2.0, 1.1, f'NC_{ref}_TR')
    THT(ref, 'BL', cx - 3.25, cy - 2.25, 2.0, 1.1, f'NC_{ref}_BL')
THT('J4', '1', 64.0, 51.24, 1.7, 1.0, 'GND')
THT('J4', '2', 64.0, 48.70, 1.7, 1.0, 'TXD')
THT('J4', '3', 64.0, 46.16, 1.7, 1.0, 'RXD')
sw('SW1', 24.5, 55.5, 'GND', 'EN')
sw('SW2', 64.0, 36.0, 'IO0', 'GND')
for (hx, hy) in [(3.5, 2.8), (68.5, 2.8), (68.5, 57.0), (32.5, 57.2)]: holes.append((hx, hy, 3.2))

# ------------------------------------------------------------------ routing
# --- ESP32 power / EN
T('top', '3V3', [P('U1', 2), (28.6, 51.24)], 0.5)
V(32.2, 51.24, '3V3')
T('top', 'EN', [P('U1', 3), (24.9, 49.97)], 0.25)
T('top', 'EN', [(24.9, 49.97), (24.9, 53.25), P('SW1', 'BR')], 0.25)
# GND stubs on module
T('top', 'GND', [P('U1', 1), (37.3, 52.51)], 0.4);  V(37.3, 52.51, 'GND')
T('top', 'GND', [P('U1', 15), (P('U1', 15)[0], 32.9)], 0.4); V(P('U1', 15)[0], 32.9, 'GND')
T('top', 'GND', [P('U1', 38), (58.3, 52.51)], 0.4); V(58.3, 52.51, 'GND')
# C5 / C6 / C7 ground stubs
T('top', 'GND', [P('C5', 2), (36.0, 54.8)], 0.3); V(36.0, 54.8, 'GND')
T('top', 'GND', [P('C6', 2), (34.0, 55.5)], 0.4); V(34.0, 55.5, 'GND')
T('top', 'GND', [P('C7', 1), (26.0, 46.3)], 0.3); V(26.0, 46.3, 'GND')
# SW1 TL ground via
T('top', 'GND', [P('SW1', 'TL'), (19.6, 57.75)], 0.4); V(19.6, 57.75, 'GND')

# --- universe 1 : U3 (IO32)
d1 = P('U1', 8)
T('top', 'DI1', [d1, (37.5, d1[1]), (37.5, P('U3', 4)[1]), P('U3', 4)], 0.25)
T('top', '3V3', [P('U3', 3), (35.3, P('U3', 3)[1]), (35.3, 39.5), (26.625, 39.5)], 0.3)
T('top', '3V3', [P('U3', 2), (35.3, P('U3', 2)[1])], 0.3)
T('top', '3V3', [(28.3, 39.5), P('U3', 8)], 0.3)
V(UX, 39.5, '3V3')
T('top', 'GND', [P('C3', 1), (23.5, 39.5)], 0.3); V(23.5, 39.5, 'GND')
y = P('U3', 5)[1]
T('top', 'GND', [P('U3', 5), (25.5, y)], 0.3); V(25.5, y, 'GND')
# D+ (A) to XLR pin 3, D- (B) to XLR pin 2 (B passes left of pin 3 so the two never cross)
yA, yB = P('U3', 6)[1], P('U3', 7)[1]
T('top', 'A1', [P('U3', 6), (20.0, yA), (20.0, P('J3', '3')[1]), P('J3', '3')], 0.3)
T('top', 'B1', [P('U3', 7), (14.2, yB), (14.2, P('J3', '2')[1] - 2.5), P('J3', '2')], 0.3)

# --- universe 0 : U2 (IO26)
d0 = P('U1', 11)
T('top', 'DI0', [d0, (37.0, d0[1]), (37.0, P('U2', 4)[1]), P('U2', 4)], 0.25)
T('top', '3V3', [P('U2', 3), (35.3, P('U2', 3)[1]), (35.3, 22.5), (26.625, 22.5)], 0.3)
T('top', '3V3', [P('U2', 2), (35.3, P('U2', 2)[1])], 0.3)
T('top', '3V3', [(28.3, 22.5), P('U2', 8)], 0.3)
V(UX, 22.5, '3V3')
T('top', 'GND', [P('C4', 1), (23.5, 22.5)], 0.3); V(23.5, 22.5, 'GND')
y = P('U2', 5)[1]
T('top', 'GND', [P('U2', 5), (25.5, y)], 0.3); V(25.5, y, 'GND')
# here D+ (A) has to cross D- (B): A hops under B on the bottom layer between two vias
yA, yB = P('U2', 6)[1], P('U2', 7)[1]
pin3 = P('J2', '3')
T('top', 'A0', [P('U2', 6), (22.0, yA)], 0.3); V(22.0, yA, 'A0')
T('bot', 'A0', [(22.0, yA), (22.0, pin3[1])], 0.3)
V(22.0, pin3[1], 'A0'); T('top', 'A0', [(22.0, pin3[1]), pin3], 0.3)
T('top', 'B0', [P('U2', 7), (14.2, yB), P('J2', '2')], 0.3)

# --- bottom 3V3 bus
bus = [(UX, 22.5), (UX, 51.24), (32.2, 51.24)]
T('bot', '3V3', bus, 0.6)

# --- power block: USB-C (J1) -> 5V -> AMS1117 (U4) -> 3V3
# CC pull-downs make the board a 5 V sink
T('top', 'CC1', [P('J1', 'P4'), P('R5', 1)], 0.25)
T('top', 'CC2', [P('J1', 'P10'), (45.75, 8.8), P('R6', 1)], 0.25)
T('top', 'GND', [P('R5', 2), (42.75, 12.4), (45.75, 12.4), P('R6', 2)], 0.25); V(44.25, 12.4, 'GND')
# VBUS (raw, from the connector): both pad pairs joined, then east to the protection chain
T('top', 'VBUS', [P('J1', 'P2'), (P('J1', 'P2')[0], 13.4), (47.6, 13.4), (47.6, 10.05)], 0.5)
T('top', 'VBUS', [P('J1', 'P11'), (P('J1', 'P11')[0], 8.9), (47.6, 10.05), P('F1', 1)], 0.5)
# F1 -> VF; TVS D2 and Schottky D1 hang off VF; D1 cathode is the protected 5 V rail
T('top', 'VF', [P('F1', 2), P('D1', 2)], 0.5)
T('top', 'VF', [(55.0, 10.05), P('D2', 1)], 0.5)
T('top', 'GND', [P('D2', 2), (55.0, 3.3)], 0.4); V(55.0, 3.3, 'GND')
T('top', '5V', [P('D1', 1), P('U4', 3)], 0.6)
T('top', '5V', [P('C1', 2), (61.7, 16.65), (61.7, 15.65), P('U4', 3)], 0.5)
T('top', '5V', [P('C1', 2), P('R2', 1)], 0.3)
# USB ground pads tie to the shield tabs, which connect to the bottom plane
T('top', 'GND', [P('J1', 'P1'), (P('J1', 'P1')[0] - 0.4, 7.2), P('J1', 'S3')], 0.4)
T('top', 'GND', [P('J1', 'P12'), (P('J1', 'P12')[0] + 0.4, 7.2), P('J1', 'S4')], 0.4)
# regulator
T('top', 'GND', [P('U4', 1), (55.7, 18.4)], 0.4); V(55.7, 18.4, 'GND')
T('top', '3V3', [P('U4', 2), P('U4', 4)], 0.6)
T('top', '3V3', [P('U4', 4), (35.3, 22.5)], 0.5)
T('top', '3V3', [(57.0, 22.9), P('C2', 1)], 0.5)
T('top', 'GND', [P('C2', 2), (60.4, 25.0)], 0.4); V(60.4, 25.0, 'GND')
T('top', 'GND', [P('C1', 1), (64.3, 14.75)], 0.4); V(64.3, 14.75, 'GND')
# power LED
T('top', 'LEDA', [P('R2', 2), P('LED1', 2)], 0.3)
T('top', 'GND', [P('LED1', 1), (63.0, 24.55)], 0.3); V(63.0, 24.55, 'GND')

# --- right side: UART header, boot button
T('top', 'TXD', [P('U1', 35), P('J4', '2')], 0.25)
rx = P('U1', 34)
T('top', 'RXD', [rx, (59.0, rx[1]), (59.0 + (rx[1] - 46.16), 46.16), P('J4', '3')], 0.25)
io0 = P('U1', 25)
T('top', 'IO0', [io0, (59.0, io0[1]), (59.0, P('SW2', 'TL')[1]), P('SW2', 'TL')], 0.25)
T('top', 'GND', [P('SW2', 'BR'), (67.25, 31.4)], 0.4); V(67.25, 31.4, 'GND')

T('top', 'LED_G', [P('U1', 30), P('R3', 1)], 0.25)
T('top', 'LEDGA', [P('R3', 2), P('LED2', 2)], 0.25)
T('top', 'GND', [P('LED2', 1), (66.4, 42.35)], 0.3); V(66.4, 42.35, 'GND')
T('top', 'LED_B', [P('U1', 31), (58.8, P('U1', 31)[1]), (59.18, 44.0), P('R4', 1)], 0.25)
T('top', 'LEDBA', [P('R4', 2), P('LED3', 2)], 0.25)
T('top', 'GND', [P('LED3', 1), (66.4, 44.0)], 0.3); V(66.4, 44.0, 'GND')

# ------------------------------------------------------------------ silkscreen
def rect_lines(x0, y0, x1, y1, w=0.15):
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    for a, b in zip(pts, pts[1:]): silk_lines.append((a, b, w))
for ref in ('U2', 'U3'):
    p = [q for q in parts if q['ref'] == ref][0]
    rect_lines(p['x'] - 1.5, p['y'] - 2.3, p['x'] + 1.5, p['y'] + 2.3)
    silk_lines.append(((p['x'] + 1.0, p['y'] - 1.5), (p['x'] + 1.0, p['y'] - 1.5), 0.5))  # pin-1 dot
rect_lines(KEEP[0], KEEP[1], KEEP[2], H - 0.2, 0.15)
silk_lines.append(((MX - 9, MY + 12.75 - 6.4), (MX + 9, MY + 12.75 - 6.4), 0.15))
rect_lines(MX - 9.0, MY - 12.75, MX + 9.0, MY + 12.75, 0.15)
rect_lines(19.2, 9.6, 21.0, 10.0, 0.0001) if False else None
for sx, sy in [(24.5, 55.5), (64.0, 36.0)]:
    rect_lines(sx - 3.0, sy - 3.0, sx + 3.0, sy + 3.0, 0.15)
silk_text += [
    ("ESP32 DMX", 28.0, 12.5, 1.6), ("v" + VERSION, 62.5, 57.2, 1.4),
    ("DMX 0", 24.0, 16.0, 1.2), ("DMX 1", 24.0, 36.5, 1.2),
    ("XLR: 1 GND  2 D-  3 D+", 28.0, 9.4, 1.0),
    ("GND", 67.6, 51.24, 1.1), ("TX", 66.9, 48.70, 1.1), ("RX", 66.9, 46.16, 1.1),
    ("EN", 24.5, 55.5, 1.1), ("BOOT", 64.0, 36.0, 1.1),
    ("5V USB-C", 33.0, 4.2, 1.0), ("PWR", 66.4, 22.4, 1.0), ("0", 68.6, 42.35, 1.0), ("1", 68.6, 44.0, 1.0),
]
# connector outlines (body footprints from the manufacturer-derived KiCad footprints)
for sx_ in (-4.7, 4.7):          # side marks only: a full outline would run over the SMD pads
    silk_lines.append(((USBX + sx_, USBY - 3.7), (USBX + sx_, USBY - 1.9), 0.15))
    silk_lines.append(((USBX + sx_, USBY - 0.1), (USBX + sx_, USBY + 1.9), 0.15))
for ax_y in (XLR1_Y, XLR2_Y):
    rect_lines(XLR_X0 - 6.2, ax_y - 10.75, XLR_X0 - 0.7, ax_y + 10.75, 0.15)       # mid section
    rect_lines(XLR_X0 - 0.7, ax_y - 8.0, XLR_X0 + 6.8, ax_y + 8.0, 0.15)           # rear housing
    silk_lines.append(((XLR_X0 - 6.2, ax_y - 12.5), (XLR_X0 - 6.2, ax_y + 12.8), 0.15))  # flange back face
silk_text = [t for t in silk_text if t[0]]

# ------------------------------------------------------------------ geometry helpers / DRC
def segdist(p, q, r, s):
    def pt_seg(a, b, c):
        ax, ay = a; bx, by = b; cx, cy = c
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((cx - ax) * dx + (cy - ay) * dy) / L))
        return math.hypot(ax + t * dx - cx, ay + t * dy - cy)
    def cross(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    d1, d2, d3, d4 = cross(r, s, p), cross(r, s, q), cross(p, q, r), cross(p, q, s)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)): return 0.0
    return min(pt_seg(p, q, r), pt_seg(p, q, s), pt_seg(r, s, p), pt_seg(r, s, q))

def gap(a, b):
    ta, tb = a[0], b[0]
    if ta == 'rect' and tb == 'rect':
        dx = max(a[1] - b[3], b[1] - a[3], 0); dy = max(a[2] - b[4], b[2] - a[4], 0)
        return math.hypot(dx, dy)
    if tb == 'rect': a, b = b, a; ta, tb = tb, ta
    if ta == 'rect':
        x0, y0, x1, y1 = a[1:]
        if tb == 'circ': p = q = b[1]; r = b[2]
        else: p, q, r = b[1], b[2], b[3]
        inside = lambda pt: x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1
        if inside(p) or inside(q): return 0.0
        e = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
        return max(0.0, min(segdist(p, q, u, v) for u, v in e) - r)
    def sg(g):
        return (g[1], g[1], g[2]) if g[0] == 'circ' else (g[1], g[2], g[3])
    p, q, r1 = sg(a); u, v, r2 = sg(b)
    return max(0.0, segdist(p, q, u, v) - r1 - r2)

VIA_D, VIA_DR = 0.6, 0.3
cu = []   # (layer, net, geom, label)
for s in smd:
    cu.append(('top', s['net'], ('rect', s['x'] - s['w'] / 2, s['y'] - s['h'] / 2, s['x'] + s['w'] / 2, s['y'] + s['h'] / 2), f"{s['ref']}.{s['num']}"))
for t in tht:
    for L in ('top', 'bot'):
        if t.get('slot'):
            p, q = slot_ends(t)
            cu.append((L, t['net'], ('seg', p, q, t['d'] / 2), f"{t['ref']}.{t['name']}"))
        else:
            cu.append((L, t['net'], ('circ', (t['x'], t['y']), t['d'] / 2), f"{t['ref']}.{t['name']}"))
for v in vias:
    for L in ('top', 'bot'): cu.append((L, v['net'], ('circ', (v['x'], v['y']), VIA_D / 2), f"via@{v['x']},{v['y']}"))
for k, tr in enumerate(tracks):
    for a, b in zip(tr['pts'], tr['pts'][1:]):
        cu.append((tr['layer'], tr['net'], ('seg', a, b, tr['w'] / 2), f"trk{k}:{tr['net']}"))

MIN_CLR = 0.20
errors = []
n = len(cu)
for i in range(n):
    for j in range(i + 1, n):
        a, b = cu[i], cu[j]
        if a[0] != b[0]: continue
        if a[1] == b[1]: continue
        g = gap(a[2], b[2])
        if g < MIN_CLR - 1e-9:
            errors.append(f"CLEARANCE {g:.3f}mm  {a[3]} ({a[1]}) <-> {b[3]} ({b[1]})  [{a[0]}]")
# board edge / keepout
for L, net, g, lab in cu:
    xs = []
    if g[0] == 'rect': bb = (g[1], g[2], g[3], g[4])
    elif g[0] == 'circ': bb = (g[1][0] - g[2], g[1][1] - g[2], g[1][0] + g[2], g[1][1] + g[2])
    else:
        r = g[3]; bb = (min(g[1][0], g[2][0]) - r, min(g[1][1], g[2][1]) - r, max(g[1][0], g[2][0]) + r, max(g[1][1], g[2][1]) + r)
    if bb[0] < 0.3 or bb[1] < 0.3 or bb[2] > W - 0.3 or bb[3] > H - 0.3 + 0.0:
        if not lab.startswith('U1.'):
            errors.append(f"EDGE {lab} bbox {tuple(round(v, 2) for v in bb)}")
    if not lab.startswith('U1.') and not lab.startswith('trk') or (lab.startswith('trk') and True):
        if bb[2] > KEEP[0] and bb[0] < KEEP[2] and bb[3] > KEEP[1] and bb[1] < KEEP[3] and not lab.startswith('U1.'):
            errors.append(f"KEEPOUT {lab} bbox {tuple(round(v, 2) for v in bb)}")

# connectivity ------------------------------------------------------------
parent = {}
def find(x):
    while parent.setdefault(x, x) != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b): parent[find(a)] = find(b)
for i, a in enumerate(cu): find(i)
for i in range(n):
    for j in range(i + 1, n):
        a, b = cu[i], cu[j]
        if a[0] == b[0] and a[1] == b[1] and gap(a[2], b[2]) <= 1e-6: union(i, j)
# via / tht link top<->bottom
for i in range(n):
    for j in range(i + 1, n):
        a, b = cu[i], cu[j]
        if a[0] != b[0] and a[1] == b[1] and a[2] == b[2] and a[3] == b[3]: union(i, j)
# ground plane node
for i, a in enumerate(cu):
    if a[0] == 'bot' and a[1] == 'GND': union(i, 'PLANE')
find('PLANE')
nets = defaultdict(set)
for i, a in enumerate(cu):
    if a[1].startswith('NC_'): continue
    nets[a[1]].add(find(i))
for net, comps in nets.items():
    if len(comps) > 1:
        errors.append(f"OPEN net {net}: {len(comps)} separate pieces")
        groups = defaultdict(list)
        for i, a in enumerate(cu):
            if a[1] == net: groups[find(i)].append(a[3])
        for gk, lst in groups.items(): errors.append("    piece: " + ", ".join(lst[:6]))

# GND vias / pads must be inside the plane and not swallowed by other cut-outs
for i, a in enumerate(cu):
    if a[0] == 'bot' and a[1] == 'GND' and a[2][0] in ('circ', 'seg'):
        for j, b in enumerate(cu):
            if b[0] == 'bot' and b[1] != 'GND':
                if gap(a[2], b[2]) < CLR_PLANE + 0.35:
                    errors.append(f"GND-plane link weak: {a[3]} too close to {b[3]} ({b[1]}) gap {gap(a[2], b[2]):.2f}")
        c = a[2][1] if a[2][0] == 'circ' else a[2][1]
        if KEEP[0] - 0.3 < c[0] < KEEP[2] + 0.3 and c[1] > KEEP[1] - 0.3:
            errors.append(f"GND item in keepout {a[3]}")

# NPTH holes keep clear of copper (top layer; bottom plane has generated antipads), and of each other
for (hx, hy, hd) in holes:
    for L, net, g, lab in cu:
        if L != 'top': continue
        gg = gap(('circ', (hx, hy), hd / 2), g)
        if gg < 0.25: errors.append(f"NPTH-COPPER {gg:.2f}mm hole@({hx},{hy}) d{hd} <-> {lab}")
    for (hx2, hy2, hd2) in holes:
        if (hx2, hy2) > (hx, hy) and math.hypot(hx - hx2, hy - hy2) - hd / 2 - hd2 / 2 < 0.5:
            errors.append(f"HOLE-HOLE too close ({hx},{hy}) ({hx2},{hy2})")

print(f"items: {len(smd)} smd pads, {len(tht)} tht pads, {len(vias)} vias, {len(tracks)} tracks")
if errors:
    print("DRC ERRORS:")
    for e in sorted(set(errors)): print("  ", e)
else:
    print("DRC: clean (clearance >= %.2f mm, connectivity matches netlist)" % MIN_CLR)

if len(sys.argv) > 2 and sys.argv[2] == 'check':
    sys.exit(1 if errors else 0)

# ------------------------------------------------------------------ Gerber writer
def C(v): return int(round(v * 1e6))
class Gerber:
    def __init__(self, func):
        self.ap = {}; self.body = []; self.pol = 'D'; self.cur = None; self.func = func
    def _ap(self, spec):
        if spec not in self.ap: self.ap[spec] = 10 + len(self.ap)
        d = self.ap[spec]
        if self.cur != d: self.body.append(f"D{d}*"); self.cur = d
    def circ(self, d): self._ap(f"C,{d:.6f}")
    def rect(self, w, h): self._ap(f"R,{w:.6f}X{h:.6f}")
    def lp(self, p):
        if p != self.pol: self.body.append(f"%LP{p}*%"); self.pol = p
    def flash(self, x, y): self.body.append(f"X{C(x)}Y{C(y)}D03*")
    def line(self, p, q):
        self.body.append(f"X{C(p[0])}Y{C(p[1])}D02*"); self.body.append(f"X{C(q[0])}Y{C(q[1])}D01*")
    def poly(self, pts):
        self.body.append("G36*"); self.body.append(f"X{C(pts[0][0])}Y{C(pts[0][1])}D02*")
        for p in pts[1:] + [pts[0]]: self.body.append(f"X{C(p[0])}Y{C(p[1])}D01*")
        self.body.append("G37*")
    def write(self, path):
        hdr = ["G04 ESP32 DMX board generated*", "%FSLAX46Y46*%", "%MOMM*%", self.func, "%LPD*%"]
        for spec, d in self.ap.items(): hdr.append(f"%ADD{d}{spec}*%")
        hdr.append("G01*")
        with open(path, 'w') as f: f.write("\n".join(hdr + self.body + ["M02*"]) + "\n")

def stroke_text(g, s, cx, cy, h):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    fp = FontProperties(family='DejaVu Sans', weight='bold')
    tp = TextPath((0, 0), s, size=h / 0.729, prop=fp)
    polys = [pl for pl in tp.to_polygons(closed_only=True)]
    if not polys: return
    xs = [p[0] for pl in polys for p in pl]; ys = [p[1] for pl in polys for p in pl]
    ox = cx - (min(xs) + max(xs)) / 2; oy = cy - h / 2
    def area(pl): return 0.5 * sum(pl[i][0] * pl[(i + 1) % len(pl)][1] - pl[(i + 1) % len(pl)][0] * pl[i][1] for i in range(len(pl)))
    big = max(polys, key=lambda p: abs(area(p))); sgn = area(big) > 0
    outer = [p for p in polys if (area(p) > 0) == sgn]; inner = [p for p in polys if (area(p) > 0) != sgn]
    for lst, pol in ((outer, 'D'), (inner, 'C')):
        g.lp(pol)
        for pl in lst: g.poly([(p[0] + ox, p[1] + oy) for p in pl][:-1] if len(pl) > 3 else [(p[0] + ox, p[1] + oy) for p in pl])
    g.lp('D')

os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(OUT, "gerbers"), exist_ok=True); os.makedirs(os.path.join(OUT, "assembly"), exist_ok=True)
fn = lambda suf: os.path.join(OUT, "gerbers", f"{NAME}-{suf}")

# plane polygon (bottom) with antenna notch
plane = [(EDGE_INSET, EDGE_INSET), (W - EDGE_INSET, EDGE_INSET), (W - EDGE_INSET, H - EDGE_INSET),
         (KEEP[2], H - EDGE_INSET), (KEEP[2], KEEP[1]), (KEEP[0], KEEP[1]), (KEEP[0], H - EDGE_INSET),
         (EDGE_INSET, H - EDGE_INSET)]

# --- top copper
g = Gerber("%TF.FileFunction,Copper,L1,Top*%")
for s in smd: g.rect(s['w'], s['h']); g.flash(s['x'], s['y'])
def tht_shape(g, t, grow=0.0):
    g.circ(t['d'] + grow)
    if t.get('slot'):
        p, q = slot_ends(t); g.line(p, q)
    else:
        g.flash(t['x'], t['y'])
for t in tht: tht_shape(g, t)
for v in vias: g.circ(VIA_D); g.flash(v['x'], v['y'])
for tr in tracks:
    if tr['layer'] != 'top': continue
    g.circ(tr['w'])
    for a, b in zip(tr['pts'], tr['pts'][1:]): g.line(a, b)
g.write(fn("F_Cu.gbr"))

# --- bottom copper (ground plane + 3V3 bus)
g = Gerber("%TF.FileFunction,Copper,L2,Bot*%")
g.lp('D'); g.poly(plane)
g.lp('C')
for tr in tracks:
    if tr['layer'] == 'bot' and tr['net'] != 'GND':
        g.circ(tr['w'] + 2 * CLR_PLANE)
        for a, b in zip(tr['pts'], tr['pts'][1:]): g.line(a, b)
for v in vias:
    if v['net'] != 'GND': g.circ(VIA_D + 2 * CLR_PLANE); g.flash(v['x'], v['y'])
for t in tht:
    ring = t['d'] + 2 * (0.35 if t['net'] == 'GND' else CLR_PLANE)
    g.circ(ring)
    if t.get('slot'):
        p, q = slot_ends(t); g.line(p, q)
    else:
        g.flash(t['x'], t['y'])
for (hx, hy, hd) in holes: g.circ(hd + 1.0); g.flash(hx, hy)
g.lp('D')
for t in tht:                       # thermal spokes for GND through-hole pads
    if t['net'] == 'GND':
        g.circ(0.5)
        r = t['d'] / 2 + 0.35 + 0.25
        if t.get('slot'):
            sx, sy = t['slot']; r2 = r + max(abs(sx), abs(sy))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                g.line((t['x'], t['y']), (t['x'] + dx * (r2 if dx else r), t['y'] + dy * (r2 if dy else r)))
        else:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): g.line((t['x'], t['y']), (t['x'] + dx * r, t['y'] + dy * r))
for t in tht: tht_shape(g, t)
for v in vias: g.circ(VIA_D); g.flash(v['x'], v['y'])
for tr in tracks:
    if tr['layer'] == 'bot':
        g.circ(tr['w'])
        for a, b in zip(tr['pts'], tr['pts'][1:]): g.line(a, b)
g.write(fn("B_Cu.gbr"))

# --- masks (dark = opening). vias tented.
g = Gerber("%TF.FileFunction,Soldermask,Top*%")
for s in smd: g.rect(s['w'] + s['mexp'], s['h'] + s['mexp']); g.flash(s['x'], s['y'])
for t in tht: tht_shape(g, t, 0.1)
g.write(fn("F_Mask.gbr"))
g = Gerber("%TF.FileFunction,Soldermask,Bot*%")
for t in tht: tht_shape(g, t, 0.1)
g.write(fn("B_Mask.gbr"))
g = Gerber("%TF.FileFunction,Paste,Top*%")
for s in smd: g.rect(s['w'], s['h']); g.flash(s['x'], s['y'])
g.write(fn("F_Paste.gbr"))

# --- silkscreen
g = Gerber("%TF.FileFunction,Legend,Top*%")
for (a, b, w) in silk_lines:
    g.circ(max(w, 0.15)); g.line(a, b)
for (s, x, y, h) in silk_text: stroke_text(g, s, x, y, h)
g.write(fn("F_Silkscreen.gbr"))

# --- board outline
g = Gerber("%TF.FileFunction,Profile,NP*%")
g.circ(0.1)
pts = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
for a, b in zip(pts, pts[1:]): g.line(a, b)
g.write(fn("Edge_Cuts.gbr"))

# --- drills
def excellon(path, tools, plated, slots=None):
    slots = slots or {}
    diams = sorted(set(tools) | set(slots))
    L = ["M48", "; Generated drill file", "FMAT,2", "METRIC,TZ"]
    for i, d in enumerate(diams): L.append(f"T{i + 1}C{d:.3f}")
    L += ["%", "G90", "G05"]
    for i, d in enumerate(diams):
        L.append(f"T{i + 1}")
        for (x, y) in tools.get(d, []): L.append(f"X{x:.3f}Y{y:.3f}")
        for (p, q) in slots.get(d, []): L.append(f"X{p[0]:.3f}Y{p[1]:.3f}G85X{q[0]:.3f}Y{q[1]:.3f}")
    L.append("M30")
    open(path, 'w').write("\n".join(L) + "\n")
pth = defaultdict(list)
for v in vias: pth[VIA_DR].append((v['x'], v['y']))
pth_slots = defaultdict(list)
for t in tht:
    if t.get('slot'):
        # slot of width `drill`: the routed path runs between the two end-circle centres of the drilled slot
        sx, sy = t['slot']; k = 0.0
        p, q = (t['x'] - sx, t['y'] - sy), (t['x'] + sx, t['y'] + sy)
        # copper ends are circles of d/2; the hole ends are circles of drill/2, so the hole path is the same centre line
        pth_slots[t['drill']].append((p, q))
    else:
        pth[t['drill']].append((t['x'], t['y']))
excellon(fn("PTH.drl"), pth, True, pth_slots)
npth = defaultdict(list)
for (x, y, d) in holes: npth[d].append((x, y))
excellon(fn("NPTH.drl"), npth, False)

# --- CPL + BOM (SMD only)
with open(os.path.join(OUT, "assembly", f"{NAME}-CPL.csv"), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for p in sorted(parts, key=lambda q: q['ref']):
        w.writerow([p['ref'], f"{p['x']:.4f}mm", f"{p['y']:.4f}mm", "Top", f"{p['rot'] % 360:.0f}"])
grp = defaultdict(list)
for p in parts: grp[(p['comment'], p['pkg'], p['lcsc'])].append(p['ref'])
with open(os.path.join(OUT, "assembly", f"{NAME}-BOM.csv"), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (c, pk, l), refs in sorted(grp.items(), key=lambda kv: kv[1][0]):
        w.writerow([c, ",".join(sorted(refs, key=lambda r: (r.rstrip('0123456789'), int(''.join(ch for ch in r if ch.isdigit()))))), pk, l])

# --- preview PNG
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
fig, ax = plt.subplots(figsize=(14, 11.6)); ax.set_aspect('equal')
ax.add_patch(Rectangle((0, 0), W, H, fc='#0b3d1e', ec='yellow', lw=1))
ax.add_patch(Polygon(plane, fc='#1d6b3a', ec='none', alpha=0.55))
ax.add_patch(Rectangle((KEEP[0], KEEP[1]), KEEP[2] - KEEP[0], KEEP[3] - KEEP[1], fc='none', ec='orange', ls='--', lw=0.8))
for tr in tracks:
    xs = [p[0] for p in tr['pts']]; ys = [p[1] for p in tr['pts']]
    col = '#c83232' if tr['layer'] == 'top' else '#3a6fe0'
    ax.plot(xs, ys, color=col, lw=tr['w'] * 72 / 25.4 * (ax.figure.dpi / 72) * 0 + tr['w'] * 14.5 * 1.0 * 1.0, solid_capstyle='round', alpha=1 if tr['layer'] == 'top' else 0.7)
for s in smd: ax.add_patch(Rectangle((s['x'] - s['w'] / 2, s['y'] - s['h'] / 2), s['w'], s['h'], fc='#e0a030', ec='none'))
for t in tht:
    if t.get('slot'):
        p, q = slot_ends(t)
        ax.plot([p[0], q[0]], [p[1], q[1]], color='#e0a030', lw=t['d'] * 14.5, solid_capstyle='round')
        ax.plot([p[0], q[0]], [p[1], q[1]], color='black', lw=t['drill'] * 14.5, solid_capstyle='round')
    else:
        ax.add_patch(Circle((t['x'], t['y']), t['d'] / 2, fc='#e0a030', ec='none')); ax.add_patch(Circle((t['x'], t['y']), t['drill'] / 2, fc='black'))
for v in vias: ax.add_patch(Circle((v['x'], v['y']), VIA_D / 2, fc='#d0d0d0', ec='none')); ax.add_patch(Circle((v['x'], v['y']), VIA_DR / 2, fc='black'))
for (hx, hy, hd) in holes: ax.add_patch(Circle((hx, hy), hd / 2, fc='black'))
for (a, b, w_) in silk_lines: ax.plot([a[0], b[0]], [a[1], b[1]], color='white', lw=max(w_, 0.15) * 8)
for (s, x, y, h) in silk_text: ax.text(x, y, s, color='white', ha='center', va='center', fontsize=h * 6.2, fontweight='bold')
for p in parts: ax.text(p['x'], p['y'] + (0 if p['ref'] != 'U1' else -3), p['ref'], color='cyan', fontsize=6, ha='center')
ax.set_xlim(-1, W + 1); ax.set_ylim(-1, H + 1)
fig.savefig(os.path.join(OUT, "preview.png"), dpi=110, bbox_inches='tight'); plt.close(fig)
print("written to", OUT)
