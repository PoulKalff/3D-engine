import os
from PIL import Image

img = Image.open("external/image_4WwurS.png")
w, h = img.size

cols, rows = 22, 22
cell_w = w / cols
cell_h = h / rows

kort = []
for r in range(rows):
    row_vals = []
    for c in range(cols):
        cx = int((c + 0.5) * cell_w)
        cy = int((r + 0.5) * cell_h)
        # Sample a small 5x5 patch around the center to avoid text/lines on tiles
        non_black = 0
        for dy in range(-4, 5, 2):
            for dx in range(-4, 5, 2):
                px = min(max(cx + dx, 0), w - 1)
                py = min(max(cy + dy, 0), h - 1)
                rgb = img.getpixel((px, py))[:3]
                if sum(rgb) > 40:
                    non_black += 1
        row_vals.append(1 if non_black >= 5 else 0)
    kort.append(row_vals)

os.makedirs("generated", exist_ok=True)

SIZE = 100.0
vertices = []
vertex_map = {}
normals = [
    (0.0, 1.0, 0.0),   # 1: Floor (up)
    (0.0, -1.0, 0.0),  # 2: Ceiling (down)
    (0.0, 0.0, 1.0),   # 3: North wall (facing +Z / south into room)
    (0.0, 0.0, -1.0),  # 4: South wall (facing -Z / north into room)
    (1.0, 0.0, 0.0),   # 5: West wall (facing +X / east into room)
    (-1.0, 0.0, 0.0),  # 6: East wall (facing -X / west into room)
]
texcoords = [
    (0.0, 0.0),  # 1
    (1.0, 0.0),  # 2
    (1.0, 1.0),  # 3
    (0.0, 1.0),  # 4
]

def get_v(x, y, z):
    key = (x, y, z)
    if key not in vertex_map:
        vertices.append(key)
        vertex_map[key] = len(vertices)
    return vertex_map[key]

faces = []

def add_quad(v1, v2, v3, v4, vn_idx):
    # Counter-clockwise winding order looking at the front face
    faces.append((
        (v1, 1, vn_idx),
        (v2, 2, vn_idx),
        (v3, 3, vn_idx),
        (v4, 4, vn_idx),
    ))

for r in range(rows):
    for c in range(cols):
        if kort[r][c] == 0:
            continue

        x0 = c * SIZE
        x1 = (c + 1) * SIZE
        z0 = r * SIZE
        z1 = (r + 1) * SIZE
        y0 = 0.0
        y1 = SIZE

        # Floor (y = 0, normal +Y): looking from above (+Y), CCW is (x0,z1) -> (x1,z1) -> (x1,z0) -> (x0,z0)
        add_quad(
            get_v(x0, y0, z1),
            get_v(x1, y0, z1),
            get_v(x1, y0, z0),
            get_v(x0, y0, z0),
            1
        )

        # Ceiling (y = 100, normal -Y): looking from below (-Y), CCW is (x0,z0) -> (x1,z0) -> (x1,z1) -> (x0,z1)
        add_quad(
            get_v(x0, y1, z0),
            get_v(x1, y1, z0),
            get_v(x1, y1, z1),
            get_v(x0, y1, z1),
            2
        )

        # North wall (r - 1 is 0 or out of bounds, z = z0, facing +Z)
        if r == 0 or kort[r - 1][c] == 0:
            add_quad(
                get_v(x0, y0, z0),
                get_v(x1, y0, z0),
                get_v(x1, y1, z0),
                get_v(x0, y1, z0),
                3
            )

        # South wall (r + 1 is 0 or out of bounds, z = z1, facing -Z)
        if r == rows - 1 or kort[r + 1][c] == 0:
            add_quad(
                get_v(x1, y0, z1),
                get_v(x0, y0, z1),
                get_v(x0, y1, z1),
                get_v(x1, y1, z1),
                4
            )

        # West wall (c - 1 is 0 or out of bounds, x = x0, facing +X)
        if c == 0 or kort[r][c - 1] == 0:
            add_quad(
                get_v(x0, y0, z1),
                get_v(x0, y0, z0),
                get_v(x0, y1, z0),
                get_v(x0, y1, z1),
                5
            )

        # East wall (c + 1 is 0 or out of bounds, x = x1, facing -X)
        if c == cols - 1 or kort[r][c + 1] == 0:
            add_quad(
                get_v(x1, y0, z0),
                get_v(x1, y0, z1),
                get_v(x1, y1, z1),
                get_v(x1, y1, z0),
                6
            )

obj_path = "generated/eye_of_the_beholder_level1.obj"
with open(obj_path, "w", encoding="utf-8") as f:
    f.write("# Eye of the Beholder - Level 1 (22x22 grid, 100x100x100 units per block)\n")
    f.write(f"# Vertices: {len(vertices)}, Faces: {len(faces)}\n\n")
    for vx, vy, vz in vertices:
        f.write(f"v {vx:.1f} {vy:.1f} {vz:.1f}\n")
    f.write("\n")
    for u, v in texcoords:
        f.write(f"vt {u:.1f} {v:.1f}\n")
    f.write("\n")
    for nx, ny, nz in normals:
        f.write(f"vn {nx:.1f} {ny:.1f} {nz:.1f}\n")
    f.write("\n")
    f.write("o Level1\n")
    for quad in faces:
        f_str = " ".join(f"{vi}/{vti}/{vni}" for vi, vti, vni in quad)
        f.write(f"f {f_str}\n")

print(f"Done: {len(vertices)} vertices, {len(faces)} faces, open tiles: {sum(sum(r) for r in kort)}")




# Starting point in dungeon:    (X=1050, Y=50, Z=350) 







