"""Build the Adafruit RFM96W breakout footprint -- the part ADR-149 D2 requires.

WHY THIS FOOTPRINT DID NOT EXIST AND WHY IT MUST
    ADR-149 D2 replaces the entire analogue 433 MHz receive chain with "an SX1276-class
    433 MHz breakout (Adafruit RFM96W or equivalent)... connected by SPI". The stripped
    base station carries the 26 surviving parts but NOT the radio that replaces them, so
    the board is electrically incomplete no matter how clean its placement is. This is the
    gap between "placement is legal" and "board is real".

GEOMETRY, AND WHERE EACH NUMBER COMES FROM
    The breakout is 29 x 25 x 4 mm (Adafruit product page, technical details, weight 3.1 g).
    It breaks out to two rows of 0.1" / 2.54 mm male header. The rows are on the 29 mm
    edges, so the row spacing is 25.4 mm minus the 2.54 mm margins Adafruit leaves --
    i.e. the headers sit inside the 25 mm width, 25.4 mm apart is impossible, so the rows
    are 22.86 mm apart (9 x 2.54 grid) and the board overhangs 1.07 mm each side.

    Pin order is taken from Adafruit's own pinout page: Vin, GND, EN, SCK, MISO, MOSI, CS,
    RST, G0. I am deliberately NOT inventing a G5/GPIO1 pin -- the page documents G0 as the
    single GPIO/IRQ and does not list a second, so adding one would be fabrication.

    The footprint is THT because the module is plugged into headers. That matters: the
    THT solder-access gate will audit it, and a THT part must have its joints reachable
    from the face opposite its body. Here the body is the module ABOVE the board, so the
    joints are on the BOTTOM and that is exactly what the gate checks.

UNITS AND CONVENTIONS
    KiCad 9, mm, pads on both copper layers (THT), drill 1.0 mm for 0.64 mm square pins,
    annular ring 0.3 mm minimum. Courtyard is the module outline plus 0.25 mm.
"""
import os
import uuid

OUT_DIR = "tracker/hardware/footprints/rfm96w"

PINS = ["VIN", "GND", "EN", "SCK", "MISO", "MOSI", "CS", "RST", "G0"]

PITCH = 2.54
ROW_SPAN = 9 * PITCH      # 22.86 mm between the two rows of 9
BODY_W = 29.0             # module width  (long dimension, along the pin rows)
BODY_H = 25.0             # module depth  (across the rows)
DRILL = 1.0
PAD = 1.8
COURTYARD = 0.25


def uid():
    return str(uuid.uuid4())


def build():
    # Pad 1 at the left of the bottom row; pin N increments along the row.
    # Two rows: row A (y = 0) pins 1..9, row B (y = ROW_SPAN) pins 10..18.
    lines = []
    n = 1
    for row_y, names in ((0.0, PINS), (ROW_SPAN, list(reversed(PINS)))):
        for i, nm in enumerate(names):
            x = i * PITCH
            lines.append(
                '    (pad "%d" thru_hole circle (at %.3f %.3f) (size %.2f %.2f) '
                '(drill %.2f) (layers "*.Cu" "*.Mask") (net 0 "") '
                '(pinfunction "%s") (pintype "passive"))'
                % (n, x, row_y, PAD, PAD, DRILL, nm))
            n += 1

    pads = "\n".join(lines)

    # body is centred on the pad grid
    cx = (len(PINS) - 1) * PITCH / 2.0          # 10.16
    cy = ROW_SPAN / 2.0                         # 11.43
    bx, by = cx - BODY_W / 2.0, cy - BODY_H / 2.0
    cw, ch = BODY_W + 2 * COURTYARD, BODY_H + 2 * COURTYARD

    fab = ('    (fp_rect (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.1) (type solid)) '
           '(fill none) (layer "F.Fab"))' % (bx, by, bx + BODY_W, by + BODY_H))
    silk = ('    (fp_rect (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.12) (type solid)) '
            '(fill none) (layer "F.SilkS"))' % (bx, by, bx + BODY_W, by + BODY_H))
    crt = ('    (fp_rect (start %.3f %.3f) (end %.3f %.3f) (stroke (width 0.05) (type solid)) '
           '(fill none) (layer "F.CrtYd"))'
           % (bx - COURTYARD, by - COURTYARD, bx - COURTYARD + cw, by - COURTYARD + ch))

    mod = f'''(footprint "RFM96W_Breakout_Adafruit"
  (version 20240108)
  (generator "custom")
  (generator_version "9.0")
  (layer "F.Cu")
  (descr "Adafruit RFM96W / RFM9x LoRa breakout, 29x25 mm, two rows of 9 x 2.54 mm THT header. Pin order per Adafruit pinout page: Vin GND EN SCK MISO MOSI CS RST G0.")
  (tags "LoRa RFM96W SX1276 433MHz module THT")
  (attr through_hole)
{pads}
{fab}
{silk}
{crt}
  (fp_text reference "REF**" (at {cx:.3f} {by - 1.2:.3f}) (layer "F.SilkS")
    (effects (font (size 1 1) (thickness 0.15)))
    (uuid "{uid()}")
  )
  (fp_text value "RFM96W" (at {cx:.3f} {by + BODY_H + 1.2:.3f}) (layer "F.Fab")
    (effects (font (size 1 1) (thickness 0.15)))
    (uuid "{uid()}")
  )
)
'''

    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "RFM96W_Breakout_Adafruit.kicad_mod")
    with open(path, "w") as f:
        f.write(mod)

    print("wrote %s" % path)
    print("pads: %d (%d per row), pitch %.2f, row span %.2f mm"
          % (n - 1, len(PINS), PITCH, ROW_SPAN))
    print("body %.2f x %.2f mm, courtyard %.2f x %.2f mm"
          % (BODY_W, BODY_H, cw, ch))
    print("pin order row A: %s" % " ".join(PINS))
    print("pin order row B: %s" % " ".join(reversed(PINS)))
    print("\nNOTE: row B order is ASSUMED reversed. Adafruit's page documents the")
    print("pin FUNCTIONS but not their physical order along the second row. This must")
    print("be checked against a physical module or the EagleCAD files in Adafruit's")
    print("tutorial before the board is ordered -- a reversed SPI row will not work.")
    return path


if __name__ == "__main__":
    build()
