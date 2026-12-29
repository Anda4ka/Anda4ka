"""Blender scene for the animated profile banner.

blender -b -P banner/scene.py -- <font.ttf> <out_dir> [scale]
Renders 120 transparent RGBA frames (a seamless 6 s loop at 20 fps);
banner/compose.py puts them over the static background.
"""
import math
import sys

import bpy

font_path, out_dir = sys.argv[sys.argv.index("--") + 1:][:2]
extra = sys.argv[sys.argv.index("--") + 3:]
SCALE = float(extra[0]) if extra else 2.0
FRAMES = 120
W, H = 880, 320
CENTER = ((674 - W / 2) / 100, (H / 2 - 161) / 100, 0)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.cycles.seed = 7
scene.render.resolution_x = int(W * SCALE)
scene.render.resolution_y = int(H * SCALE)
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"
scene.frame_start, scene.frame_end = 1, FRAMES
scene.render.fps = 20
scene.render.filepath = out_dir + "/f_"

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.05, 0.12, 0.16, 1)
bg.inputs[1].default_value = 0.6

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"
cam.data.ortho_scale = W / 100
cam.location = (0, 0, 10)
scene.collection.objects.link(cam)
scene.camera = cam


def rgb(hex_):
    c = [int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1,)


def emission(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = rgb(color)
    e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def metal(name, color, rough=0.25, metallic=0.9):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = rgb(color)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    return m


def spin(obj, axis, turns, start=0.0):
    """Linear rotation of `turns` full turns over the loop."""
    obj.rotation_euler[axis] = start
    obj.keyframe_insert("rotation_euler", index=axis, frame=1)
    obj.rotation_euler[axis] = start + turns * 2 * math.pi
    obj.keyframe_insert("rotation_euler", index=axis, frame=FRAMES + 1)
    for fc in obj.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location, o.rotation_euler, o.parent = loc, rot, parent
    scene.collection.objects.link(o)
    return o


def add(op, mat, parent, **kw):
    op(**kw)
    o = bpy.context.object
    o.parent = parent
    o.data.materials.append(mat)
    return o


mint = emission("mint", "#83f7c8", 2.6)
blue = emission("blue", "#8fb4ff", 2.6)
mint_soft = emission("mint_soft", "#70e8bb", 1.0)
blue_soft = emission("blue_soft", "#7ba8f8", 0.9)
steel = metal("steel", "#9fb6d4", 0.22)
core_mat = metal("core", "#12392f", 0.18, 0.85)

root = empty("root", loc=CENTER)

# Two orbits with planets.
for name, R, ry, rz, mat, pmat, pr, turns, phase in (
    ("a", 1.21, 46 / 121, 25, mint_soft, mint, 0.055, 1, 0.6),
    ("b", 1.01, 42 / 101, -33, blue_soft, blue, 0.042, -1, 2.4),
):
    tilt = math.acos(ry) * (1 if name == "a" else -1)
    orbit = empty("orbit_" + name, root, rot=(tilt, 0, math.radians(rz)))
    add(bpy.ops.mesh.primitive_torus_add, mat, orbit,
        major_radius=R, minor_radius=0.009, major_segments=160, minor_segments=10)
    arm = empty("arm_" + name, orbit)
    spin(arm, 2, turns, phase)
    p = add(bpy.ops.mesh.primitive_uv_sphere_add, pmat, arm, radius=pr, location=(R, 0, 0))
    bpy.ops.object.shade_smooth()
    if name == "a":
        add(bpy.ops.mesh.primitive_uv_sphere_add, mint, arm, radius=0.03, location=(-R, 0, 0))
        bpy.ops.object.shade_smooth()

# Gyroscope rings: a torus looks the same after half a turn, so half turns loop.
for name, R, axis, rot in (("c", 0.66, 0, (0.5, 0.3, 0.4)), ("d", 0.54, 1, (-0.4, 0.2, -0.7))):
    holder = empty("gyro_" + name, root, rot=rot)
    ring = add(bpy.ops.mesh.primitive_torus_add, steel, holder,
               major_radius=R, minor_radius=0.022, major_segments=128, minor_segments=16)
    bpy.ops.object.shade_smooth()
    spin(ring, axis, 0.5 if name == "c" else -0.5, 0.9)

# Core: an icosahedron has 5-fold symmetry about Z, so 2/5 of a turn loops.
core_holder = empty("core_holder", root, rot=(0.45, 0.25, 0))
core = add(bpy.ops.mesh.primitive_ico_sphere_add, core_mat, core_holder, subdivisions=1, radius=0.34)
spin(core, 2, 2 / 5)
wire = add(bpy.ops.mesh.primitive_ico_sphere_add, mint, core, subdivisions=1, radius=0.343)
wire.modifiers.new("w", "WIREFRAME").thickness = 0.012

# Lights.
for loc, color, power, size in (
    ((0.5, 2.5, 4), "#bff5e0", 260, 3),
    ((4.5, -2, 3), "#7ba8f8", 180, 2),
    ((-3.2, 1.0, 5), "#ffffff", 130, 5),
):
    light = bpy.data.lights.new("l", "AREA")
    light.color, light.energy, light.size = rgb(color)[:3], power, size
    o = bpy.data.objects.new("l", light)
    o.location = loc
    c = o.constraints.new("TRACK_TO")
    c.target = root if loc[0] > 0 else None
    scene.collection.objects.link(o)
    if c.target is None:
        o.constraints.remove(c)

# Title with a light band that sweeps across it once per loop.
font = bpy.data.fonts.load(font_path)
curve = bpy.data.curves.new("title", "FONT")
curve.body, curve.font, curve.size = "Andark", font, 0.83
curve.space_character = 0.96
curve.extrude, curve.bevel_depth, curve.bevel_resolution = 0.05, 0.012, 3
curve.offset = -0.012
title = bpy.data.objects.new("title", curve)
title.location = ((38 - W / 2) / 100, (H / 2 - 190) / 100, 0)
scene.collection.objects.link(title)

tm = bpy.data.materials.new("title")
tm.use_nodes = True
nt = tm.node_tree
p = nt.nodes["Principled BSDF"]
p.inputs["Base Color"].default_value = rgb("#e9f1fb")
p.inputs["Roughness"].default_value = 0.4
geo = nt.nodes.new("ShaderNodeNewGeometry")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geo.outputs["Position"], sep.inputs[0])
diag = nt.nodes.new("ShaderNodeMath")          # x + 0.45 y
diag.operation = "MULTIPLY_ADD"
nt.links.new(sep.outputs["Y"], diag.inputs[0])
diag.inputs[1].default_value = 0.45
nt.links.new(sep.outputs["X"], diag.inputs[2])
pos = nt.nodes.new("ShaderNodeValue")
pos.outputs[0].default_value = -6.5
pos.outputs[0].keyframe_insert("default_value", frame=1)
pos.outputs[0].default_value = -6.5
pos.outputs[0].keyframe_insert("default_value", frame=20)
pos.outputs[0].default_value = 1.5
pos.outputs[0].keyframe_insert("default_value", frame=80)
for fc in nt.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = "LINEAR"
dist = nt.nodes.new("ShaderNodeMath")
dist.operation = "SUBTRACT"
nt.links.new(diag.outputs[0], dist.inputs[0])
nt.links.new(pos.outputs[0], dist.inputs[1])
absd = nt.nodes.new("ShaderNodeMath")
absd.operation = "ABSOLUTE"
nt.links.new(dist.outputs[0], absd.inputs[0])
band = nt.nodes.new("ShaderNodeMapRange")     # 1 at the band centre, 0 at 0.55 units away
band.interpolation_type = "SMOOTHSTEP"
band.inputs["From Min"].default_value = 0.0
band.inputs["From Max"].default_value = 0.55
band.inputs["To Min"].default_value = 0.55
band.inputs["To Max"].default_value = 0.0
nt.links.new(absd.outputs[0], band.inputs["Value"])
p.inputs["Emission Color"].default_value = rgb("#83f7c8")
nt.links.new(band.outputs[0], p.inputs["Emission Strength"])
curve.materials.append(tm)

if "--still" in sys.argv:
    for f in (1, 45):
        scene.frame_set(f)
        scene.render.filepath = f"{out_dir}/still_{f:03d}"
        bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
