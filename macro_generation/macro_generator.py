import os

import gdstk
import numpy as np

CELL_NAME = "EIA_LOGO"

script_dir = os.path.dirname(os.path.abspath(__file__))
macros_dir = os.path.join(script_dir, "../macros")
os.makedirs(macros_dir, exist_ok=True)

# GF180 (gf180mcuD) layers, as used by Tiny Tapeout's own GF logo generator
ART_LAYER, ART_DATATYPE = 42, 0           # Metal3
BOUNDARY_LAYER, BOUNDARY_DATATYPE = 0, 0  # PR boundary
NOFILL_LAYER, NOFILL_DATATYPE = 152, 5    # keeps metal fill out of the art

cell_width, cell_height = 80, 60
MARGIN = 1.0   # keep the art this far inside the boundary (µm)
PIXEL = 0.5    # GF180 needs 0/45/90 degree edges on a 0.005 µm grid, so we pixelate


def write_lef(filename, cell_name, bounds):
    """Write a minimal LEF file. bounds = (xmin, ymin, xmax, ymax)."""
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]
    with open(filename, "w") as f:
        f.write(f"# LEF file generated for {cell_name}\n")
        f.write("VERSION 5.8 ;\n")
        f.write("NAMESCASESENSITIVE ON ;\n")
        f.write("DIVIDERCHAR \"/\" ;\n")
        f.write("BUSBITCHARS \"[]\" ;\n")
        f.write("UNITS\n")
        f.write("   DATABASE MICRONS 1000 ;\n")
        f.write("END UNITS\n\n")
        f.write(f"MACRO {cell_name}\n")
        f.write("   CLASS BLOCK ;\n")
        f.write(f"   FOREIGN {cell_name} 0 0 ;\n")
        f.write(f"   SIZE {width:.3f} BY {height:.3f} ;\n")
        f.write("   SYMMETRY X Y ;\n")
        # Keep signal wires out of the art. Only Metal3 is blocked, so the
        # Metal4 power stripes can still run over the logo from bottom to top.
        f.write("   OBS\n")
        f.write("      LAYER Metal3 ;\n")
        f.write(f"         RECT 0.000 0.000 {width:.3f} {height:.3f} ;\n")
        f.write("   END\n")
        f.write(f"END {cell_name}\n")


# ---------- OWL Logo Drawing Smooth ----------
eye_r = gdstk.ellipse((20, 30), 10)   # left eye
eye_l = gdstk.ellipse((60, 30), 10)   # right eye

head = gdstk.Curve((0, 60))
head.segment((80, 60))
head.segment((72, 50))
head.segment([(65, 52.5), (55, 50), (50, 45), (45, 40), (40, 30)])
head.segment([(35, 40), (30, 45), (25, 50), (15, 52.5), (8, 50)])
head.segment((0, 60))
head_poly = gdstk.Polygon(head.points())

beak_curve = gdstk.Curve((40, 0))
beak_curve.segment([(45, 10), (40, 15), (35, 10)])
beak_poly = gdstk.Polygon(beak_curve.points())

shapes = [eye_r, eye_l, head_poly, beak_poly]

# Shrink slightly about the centre so nothing touches the boundary
s = min((cell_width - 2 * MARGIN) / cell_width, (cell_height - 2 * MARGIN) / cell_height)
for p in shapes:
    p.scale(s, s, (cell_width / 2, cell_height / 2))


# ---------- Turn the drawing into square pixels ----------
nx, ny = round(cell_width / PIXEL), round(cell_height / PIXEL)
xs = (np.arange(nx) + 0.5) * PIXEL
ys = (np.arange(ny) + 0.5) * PIXEL
grid = np.array(gdstk.inside([(x, y) for y in ys for x in xs], shapes)).reshape(ny, nx)

# Remove 1-pixel slivers at sharp tips (too thin to manufacture)
for _ in range(3):
    g = grid.copy()
    for j in range(ny):
        for i in range(nx):
            if g[j, i]:
                h = g[j, max(i - 1, 0)] or g[j, min(i + 1, nx - 1)]
                v = g[max(j - 1, 0), i] or g[min(j + 1, ny - 1), i]
                if not (h and v):
                    grid[j, i] = False

# Pixels touching only at a corner leave a zero-width gap: fill one side
changed = True
while changed:
    changed = False
    a, b, c, d = grid[:-1, :-1], grid[:-1, 1:], grid[1:, :-1], grid[1:, 1:]
    for j, i in zip(*np.nonzero(a & d & ~b & ~c)):
        grid[j, i + 1] = changed = True
    for j, i in zip(*np.nonzero(b & c & ~a & ~d)):
        grid[j, i] = changed = True

# Merge pixels row by row into rectangles
rects = []
for j, row in enumerate(grid):
    i = 0
    while i < nx:
        if row[i]:
            start = i
            while i < nx and row[i]:
                i += 1
            rects.append(gdstk.rectangle((start * PIXEL, j * PIXEL), (i * PIXEL, (j + 1) * PIXEL)))
        else:
            i += 1


# ---------- Build the cell ----------
lib = gdstk.Library()
cell = lib.new_cell(CELL_NAME)

# PR boundary — required for macro placement
cell.add(gdstk.rectangle(
    (0, 0), (cell_width, cell_height),
    layer=BOUNDARY_LAYER, datatype=BOUNDARY_DATATYPE,
))
cell.add(*gdstk.boolean(rects, [], "or", layer=ART_LAYER, datatype=ART_DATATYPE))
cell.add(gdstk.rectangle(
    (0, 0), (cell_width, cell_height),
    layer=NOFILL_LAYER, datatype=NOFILL_DATATYPE,
))

cell.write_svg(
    f"{macros_dir}/{CELL_NAME}.svg",
    background="#ffffff",
    shape_style={
        (ART_LAYER, ART_DATATYPE): {"fill": "#00BFD7", "stroke": "none"},
        (BOUNDARY_LAYER, BOUNDARY_DATATYPE): {"fill": "none", "stroke": "#888888", "stroke-width": "0.2"},
        (NOFILL_LAYER, NOFILL_DATATYPE): {"fill": "none", "stroke": "none"},
    },
    pad="3%",
)
lib.write_gds(f"{macros_dir}/{CELL_NAME}.gds")

bounds = (0, 0, cell_width, cell_height)
write_lef(f"{macros_dir}/{CELL_NAME}.lef", CELL_NAME, bounds)