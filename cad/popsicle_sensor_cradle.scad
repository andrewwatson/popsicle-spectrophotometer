// popsicle_sensor_cradle.scad
//
// Parametric, 3D-printable cradle for the popsicle "spectrophotometer" rig:
// a block with a U-shaped channel bored through it lengthwise (open at the
// top so a popsicle drops in), a rectangular window through one long face
// for the NeoPixel grid, and a round window through the opposite face for
// the ALS-PT19 sensor. Both boards mount FLAT on the outside faces over
// their window (double-sided foam tape or hot glue) -- this avoids needing
// to know your exact PCB hole pattern. A separate flat lid rests on top,
// closing the channel and helping block ambient light.
//
// This mirrors popsicle_spectrophotometer's build_cradle.py (already
// verified watertight/manifold via manifold3d + trimesh + ray-cast checks
// in that script) -- use this .scad file if you'd rather tune dimensions
// yourself in OpenSCAD instead of re-running the Python build script.
//
// MEASURE YOUR OWN PARTS before printing -- defaults below are reasonable
// guesses, not exact:
//   - pop_diameter: OD of your popsicle tube/wrapper (calipers)
//   - grid_window_w/h: should be a bit smaller than your NeoPixel grid's
//     active LED area, so the PCB has a margin to glue against
//   - sensor_window_d: just needs to clear the ALS-PT19's lens
//
// PRINT: PLA or PETG, 0.2mm layers, no supports needed (trough opens
// straight up). Two parts -- body + lid. Print in black/dark grey filament
// to help block stray light; even so, FDM walls at ~2.4mm aren't fully
// opaque, so line the inside with black felt/foam tape or matte black
// paint for a real light seal, and hold the lid down with a rubber band.

// ---------------------- MEASURE & ADJUST THESE -----------------------
wall            = 2.4;   // thickness of the block's outer faces, mm
pop_diameter    = 24;    // popsicle tube OD, mm -- MEASURE THIS
pop_clearance   = 1.5;   // extra mm so the tube slides in without binding
trough_len      = 60;    // overall block length along the tube axis, mm

grid_window_w   = 40;    // NeoPixel light window (X), mm -- ADJUST
grid_window_h   = 40;    // NeoPixel light window (Z), mm -- ADJUST
sensor_window_d = 6;     // ALS-PT19 lens window diameter, mm

top_open_frac   = 0.30;  // how far above channel centerline the body top
                          // sits (0 = exact half-pipe; higher = more of an
                          // overhanging socket that retains the tube better)
lid_thickness   = wall * 2;

// ---------------------------- DERIVED --------------------------------
channel_r = (pop_diameter + pop_clearance) / 2;
body_x    = trough_len;
body_y    = 2 * channel_r + 2 * wall;
cz        = channel_r + wall;               // channel centerline height
body_z    = cz + channel_r * top_open_frac;
overlap   = 1;                               // extra mm so cuts fully penetrate

$fn = 64;

// X-axis cylinder helper (OpenSCAD cylinders default to the Z axis)
module x_cylinder(r, h, cy = 0, cz_ = 0) {
    translate([0, cy, cz_])
        rotate([0, 90, 0])
            translate([0, 0, -h/2])
                cylinder(r = r, h = h);
}

module cradle_body() {
    difference() {
        // Main block, sitting on the print bed (z=0) up to body_z
        translate([-body_x/2, -body_y/2, 0])
            cube([body_x, body_y, body_z]);

        // Channel bore (also opens the top automatically, since the block
        // doesn't extend above body_z while the bore does)
        x_cylinder(channel_r, body_x + 4, cy = 0, cz_ = cz);

        // Grid window: from 1mm outside the -Y face to 1mm past the
        // channel wall, so it fully penetrates with no leftover membrane
        translate([-grid_window_w/2,
                   -body_y/2 - overlap,
                   cz - grid_window_h/2])
            cube([grid_window_w,
                  (body_y/2 - channel_r) + 2*overlap,
                  grid_window_h]);

        // Sensor window: same idea, round, through the +Y face
        translate([0, channel_r - overlap, cz])
            rotate([-90, 0, 0])
                cylinder(d = sensor_window_d,
                         h = (body_y/2 - channel_r) + 2*overlap);

        // Cable relief notches at both ends of the top rim
        notch_w = 6; notch_h = 5;
        notch_z = cz + channel_r * top_open_frac;
        for (x = [-body_x/2, body_x/2])
            translate([x - notch_w/2, -body_y/2 - 1, notch_z - notch_h/2])
                cube([notch_w, body_y + 2, notch_h]);
    }
}

module lid() {
    // Flat slab resting on the body's flat top face -- no matching curve
    // needed since top_open_frac already narrows the opening above the
    // channel's centerline.
    translate([-body_x/2, -body_y/2, body_z])
        cube([body_x, body_y, lid_thickness]);
}

// Render both parts side by side for printing/preview
cradle_body();
translate([0, body_y + 10, 0]) lid();
