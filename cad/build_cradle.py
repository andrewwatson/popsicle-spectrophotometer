"""
Build script for the popsicle sensor cradle (body + lid) using manifold3d.
Generates cradle_body.stl and cradle_lid.stl, verifies both are watertight,
and renders quick preview PNGs.

DESIGN: a small block with a U-shaped channel bored through it lengthwise
(open at the top so a popsicle drops in), a rectangular window cut through
one long face for the NeoPixel grid, and a round window cut through the
opposite face for the ALS-PT19 sensor. Both breakout boards mount FLAT
against the outside of the block, centered over their window, held on with
double-sided foam tape or hot glue -- this sidesteps needing to know your
exact PCB hole pattern. A separate lid presses the popsicle down into the
channel and helps block ambient light.
"""
import os
import manifold3d as m
import numpy as np
import trimesh

# Output alongside this script (i.e. in cad/), regardless of cwd
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------- MEASURE & ADJUST THESE -----------------------
wall = 2.4                # thickness of the block's outer faces, mm
pop_diameter = 24.0        # popsicle tube OD, mm -- MEASURE THIS
pop_clearance = 1.5        # extra mm so the tube slides in without binding
trough_len = 60.0          # overall block length along the tube axis, mm

# Your NeoPixel grid's full PCB footprint -- informational only (used to
# sanity-check it isn't absurdly larger than the block; the PCB itself
# mounts externally and can overhang the block edges if it's bigger).
grid_w, grid_h = 65.0, 65.0
# The actual light window cut through to the channel -- should be a bit
# smaller than the grid's LED matrix so the PCB edges have something to
# glue against. MEASURE/ADJUST to your grid's active area.
grid_window_w, grid_window_h = 40.0, 40.0

sensor_window_d = 6.0      # round window for the ALS-PT19 lens, mm

lid_lip = 2.0              # overlap lip between lid and body, mm
top_open_frac = 0.30       # how far above channel centerline the body top
                            # sits (0 = exact half-pipe; higher = more of an
                            # overhanging socket that retains the tube better)

m.set_circular_segments(64)

# ---------------------------- DERIVED ----------------------------------
channel_r = (pop_diameter + pop_clearance) / 2.0
body_x = trough_len
body_y = 2 * channel_r + 2 * wall
cz = channel_r + wall                 # channel centerline height above z=0
body_z = cz + channel_r * top_open_frac

assert grid_window_w < body_x - 10, "grid_window_w too big for trough_len -- shrink the window or lengthen trough_len"
assert sensor_window_d < body_x - 10, "sensor window too big for trough_len"

print("channel_r = {:.2f}".format(channel_r))
print("body_x,y,z = {:.2f}, {:.2f}, {:.2f}".format(body_x, body_y, body_z))
print("channel centerline cz = {:.2f}".format(cz))
if grid_w > body_x or grid_h > body_z + 5:
    print("NOTE: your grid PCB ({:.0f}x{:.0f}mm) is larger than the block face "
          "-- it will overhang the edges when glued on. That's fine, just "
          "make sure nothing else is in the way.".format(grid_w, grid_h))


def box(sx, sy, sz, cx=0.0, cy=0.0, cz_=0.0):
    """Axis-aligned box of size (sx,sy,sz) centered at (cx,cy,cz_)."""
    return m.Manifold.cube((sx, sy, sz), center=True).translate((cx, cy, cz_))


def x_cylinder(radius, length, cy=0.0, cz_=0.0):
    """Cylinder with its axis along X, given radius/length, centered at (cy,cz_)."""
    cyl = m.Manifold.cylinder(height=length, radius_low=radius, center=True)
    cyl = cyl.rotate((0, 90, 0))  # Z-axis cylinder -> X-axis cylinder
    return cyl.translate((0, cy, cz_))


def build_body():
    base = box(body_x, body_y, body_z, cx=0, cy=0, cz_=body_z / 2.0)

    channel = x_cylinder(channel_r, body_x + 4, cy=0, cz_=cz)

    # Windows must span from 1mm outside the outer face all the way to
    # 1mm past the channel wall, to guarantee full penetration with no
    # leftover membrane (the wall is only `wall` mm thick, between the
    # face at +/-body_y/2 and the channel boundary at +/-channel_r).
    overlap = 1.0

    def y_span(face_y, inner_y):
        y0 = min(face_y, inner_y) - overlap
        y1 = max(face_y, inner_y) + overlap
        return (y1 - y0), (y0 + y1) / 2.0

    # Grid window straight through the -Y face to the channel
    grid_size_y, grid_cy = y_span(-body_y / 2, -channel_r)
    grid_window = box(
        grid_window_w, grid_size_y, grid_window_h,
        cx=0, cy=grid_cy, cz_=cz,
    )

    # Sensor window straight through the +Y face, directly opposite
    sensor_size_y, sensor_cy = y_span(body_y / 2, channel_r)
    sensor_window = m.Manifold.cylinder(
        height=sensor_size_y, radius_low=sensor_window_d / 2.0, center=True
    ).rotate((90, 0, 0)).translate((0, sensor_cy, cz))

    # Small cable relief notches at both ends of the top rim
    notch_w, notch_h = 6.0, 5.0
    notch_top = cz + channel_r * top_open_frac
    notch1 = box(notch_w, body_y + 2, notch_h, cx=-body_x / 2, cy=0, cz_=notch_top)
    notch2 = box(notch_w, body_y + 2, notch_h, cx=body_x / 2, cy=0, cz_=notch_top)

    cut = channel + grid_window + sensor_window + notch1 + notch2
    body = base - cut
    return body


def build_lid():
    # A flat slab that rests directly on the body's flat top surface,
    # closing off the U-shaped opening. Because top_open_frac already
    # narrows the opening above the channel's centerline (an overhanging
    # socket that grips the tube), the body's top face is flat at z=body_z
    # -- no matching curve is needed on the lid's underside. Light sealing
    # at the seam is handled with a strip of felt/foam tape on the
    # underside (see assembly notes) plus a rubber band or two holding the
    # lid down.
    lid_h = wall * 2
    lid = box(body_x, body_y, lid_h, cx=0, cy=0, cz_=body_z + lid_h / 2)
    return lid


def check_and_export(manifold_obj, name):
    status = manifold_obj.status()
    print("{}: status={} volume={:.1f}mm3 genus={}".format(
        name, status, manifold_obj.volume(), manifold_obj.genus()
    ))
    mesh = manifold_obj.to_mesh()
    verts = np.array(mesh.vert_properties)[:, :3]
    tris = np.array(mesh.tri_verts)
    tm = trimesh.Trimesh(vertices=verts, faces=tris, process=False)
    tm.export(os.path.join(OUTPUT_DIR, "{}.stl".format(name)))
    return tm


if __name__ == "__main__":
    body = build_body()
    lid = build_lid()
    tm_body = check_and_export(body, "cradle_body")
    tm_lid = check_and_export(lid, "cradle_lid")

    for tm_obj, label in [(tm_body, "body"), (tm_lid, "lid")]:
        print("{}: watertight={} volume={:.1f}mm3 bounds={}".format(
            label, tm_obj.is_watertight, tm_obj.volume, tm_obj.bounds.tolist()
        ))

    # quick preview render
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    for tm_obj, fname, elev, azim in [
        (tm_body, "preview_body.png", 25, -60),
        (tm_lid, "preview_lid.png", 25, -60),
    ]:
        fig = plt.figure(figsize=(6, 6))
        ax = fig.add_subplot(111, projection="3d")
        mesh_poly = Poly3DCollection(tm_obj.vertices[tm_obj.faces], alpha=0.9)
        mesh_poly.set_facecolor((0.7, 0.75, 0.8))
        mesh_poly.set_edgecolor((0.2, 0.2, 0.2))
        mesh_poly.set_linewidth(0.1)
        ax.add_collection3d(mesh_poly)
        bounds = tm_obj.bounds
        ax.set_xlim(bounds[0][0], bounds[1][0])
        ax.set_ylim(bounds[0][1], bounds[1][1])
        ax.set_zlim(bounds[0][2], bounds[1][2])
        ax.set_box_aspect(
            (bounds[1][0] - bounds[0][0], bounds[1][1] - bounds[0][1], bounds[1][2] - bounds[0][2])
        )
        ax.view_init(elev=elev, azim=azim)
        plt.tight_layout()
        plt.savefig(os.path.join(OUTPUT_DIR, fname), dpi=150)
        plt.close(fig)

    print("Done.")
