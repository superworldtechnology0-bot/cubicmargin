"""Render the illustrative concrete frame in orthographic projection with Blender 4.3."""

import os
from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(os.environ.get("CM_SAMPLES", "8"))
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 4
scene.render.resolution_x = scene.render.resolution_y = int(
    os.environ.get("CM_RES", "1280")
)
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Pale sky")
scene.world.color = (0.40, 0.49, 0.69)
out = Path(os.environ.get("CM_RENDER_DIR", "../studio")).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.object.camera_add(location=(15, -22, 16.9))
cam = scene.camera = bpy.context.object
cam.rotation_euler = (
    (Vector((0, 0, 5.32)) - cam.location).to_track_quat("-Z", "Y").to_euler()
)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 20.15
for loc, energy, size in [((-9, -10, 19), 6100, 7), ((12, 6, 14), 2400, 8)]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.object
    lamp.data.energy, lamp.data.shape, lamp.data.size = energy, "DISK", size
    lamp.rotation_euler = (
        (Vector((0, 0, 4)) - lamp.location).to_track_quat("-Z", "Y").to_euler()
    )


def material(name, rgb, stone=False, metal=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    if stone:
        coord = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 4.8
        noise.inputs["Detail"].default_value = 6
        noise.inputs["Roughness"].default_value = 0.84
        link(coord.outputs["Object"], noise.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        for stop, x, frac in zip(ramp.color_ramp.elements, [0.26, 0.72], [0.46, 1.34]):
            stop.position = x
            stop.color = (*(v * frac for v in rgb), 1)
        link(noise.outputs[0], ramp.inputs[0])
        link(ramp.outputs[0], bsdf.inputs["Base Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.48
        bump.inputs["Distance"].default_value = 0.044
        link(noise.outputs[0], bump.inputs["Height"])
        link(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


mats = [
    material("Limestone", (0.44, 0.436, 0.432), True),
    material("Cobalt", (0.004, 0.058, 0.68), True),
    material("Steel", (0.052, 0.066, 0.095), False, 0.55),
    material("Seam", (0.2, 0.19, 0.19)),
    material("Deep blue", (0.009, 0.028, 0.30)),
    material("Aggregate", (0.36, 0.35, 0.33), True),
]
parts: dict[
    tuple[str, int],
    tuple[list[tuple[float, float, float]], list[list[int] | tuple[int, ...]]],
] = {}


def box(x, y, z, w, d, h, m=0):
    vs, fs = parts.setdefault((layer, m), ([], []))
    i = len(vs)
    vs.extend(
        (x + sx * w / 2, y + sy * d / 2, z + sz * h / 2)
        for sz in (-1, 1)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    )
    for face in (
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ):
        fs.append([i + v for v in face])


def rod(x, y, z, h, r=0.024):
    vs, fs = parts.setdefault((layer, 2), ([], []))
    i = len(vs)
    vs.extend(
        (x + r * cos(a * pi / 4), y + r * sin(a * pi / 4), k)
        for k in (z, z + h)
        for a in range(8)
    )
    fs.append([i + 8 + j for j in range(8)])
    for a in range(8):
        b = (a + 1) % 8
        fs.append((i + a, i + b, i + b + 8, i + a + 8))


xs = [-5.85, -1.95, 1.95, 5.85]
ys = [-3.9, 0, 3.9]
layer = "base"
for y in ys:
    box(0, y, 0.53, 12.2, 0.38, 0.45, 5)
    for x in xs:
        box(x, y, -0.22, 1.92, 1.92, 0.57)
        box(x, y, 0.6, 0.78, 0.78, 1.08, 5)
        if y == 0:
            box(x, y, 0.53, 0.38, 8.28, 0.45, 5)
layer = "dock"
box(0, 0, 1.16, 13.12, 9.22, 0.42, 1)
for j in range(-5, 6):
    box(j * 1.2, 0, 1.373, 0.016, 9.21, 0.008, 4)
for j in range(-3, 4):
    box(0, j * 1.2, 1.373, 13.1, 0.016, 0.008, 4)
layer = "frame"
for i in range(3):
    z = 1.37 + i * 3.04
    roof = z + 3.04
    for x in xs:
        for y in ys:
            box(x, y, z + 1.36, 0.53, 0.53, 2.72)
            for a in (0.42, 1.27, 2.13):
                box(x, y - 0.267, z + a, 0.049, 0.005, 0.049, 3)
                box(x + 0.267, y, z + a, 0.005, 0.049, 0.049, 3)
            if i == 2:
                for dx in (-0.17, 0, 0.17):
                    for dy in (-0.17, 0.17):
                        rod(x + dx, y + dy, roof, 0.7 if dx else 0.85)
                for a in (0.16, 0.43):
                    for b in (-0.19, 0.19):
                        box(x + b, y, roof + a, 0.023, 0.41, 0.022, 2)
                        box(x, y + b, roof + a, 0.41, 0.023, 0.022, 2)
        box(x, 0, roof - 0.44, 0.46, 8.46, 0.4)
    for y in ys:
        box(0, y, roof - 0.445, 12.23, 0.42, 0.4)
    # Cast wall panels, core return and open lift shaft.
    for x in (-3.39, -2.34, -1.29):
        box(x, 1.44, z + 1.4, 1.039, 0.35, 2.80)
        for a in (0.38, 1.24, 2.17):
            for dx in (-0.34, 0.34):
                box(x + dx, 1.26, z + a, 0.047, 0.01, 0.047, 3)
    box(-0.92, 2.69, z + 1.4, 0.31, 2.23, 2.8)
    box(0, 0, roof - 0.175, 12.87, 8.96, 0.35)
    for j in range(-5, 6):
        box(j * 1.14, -4.481, roof - 0.175, 0.013, 0.006, 0.34, 3)
        if i == 2:
            box(j * 1.14, 0, roof + 0.002, 0.009, 8.96, 0.006, 3)
    for j in range(-3, 4):
        box(6.436, j * 1.14, roof - 0.175, 0.006, 0.013, 0.34, 3)
        if i == 2:
            box(0, j * 1.14, roof + 0.002, 12.87, 0.009, 0.006, 3)
for x in (-3.9, -0.92):
    box(x, 2.62, roof + 0.84, 0.29, 2.42, 1.68)
    for j in range(13):
        rod(x, 1.47 + j * 0.192, roof + 1.68, 0.48, 0.018)
    for a in (0.31, 0.91, 1.47):
        for d in (1.75, 2.4, 3.05, 3.55):
            box(x + 0.147, d, roof + a, 0.008, 0.048, 0.048, 3)
for x in (-3.23, -2.37, -1.51):
    box(x, 1.44, roof + 0.84, 0.85, 0.29, 1.68)
    for j in range(5):
        rod(x - 0.33 + j * 0.17, 1.44, roof + 1.68, 0.5, 0.017)
    for a in (0.32, 0.89, 1.46):
        for dx in (-0.27, 0.27):
            box(x + dx, 1.287, roof + a, 0.049, 0.014, 0.049, 3)
for x in [-3.9 + i * 0.187 for i in range(52)]:
    box(x, -2.07, roof + 0.063, 0.026, 3.58, 0.028, 2)
for y in [-3.79 + i * 0.19 for i in range(19)]:
    box(0.9, y, roof + 0.035, 9.72, 0.03, 0.028, 2)
# Perimeter starter dowels.
for j in range(29):
    rod(6, -3.54 + 0.25 * j, roof, 0.29, 0.015)

objects = []
for (name, m), (vs, fs) in parts.items():
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vs, [], fs)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mats[m])
    if m in [0, 1, 5]:
        bevel = obj.modifiers.new("Eased edges", "BEVEL")
        bevel.width = 0.022
        bevel.segments = 2
    objects.append((name, obj))
# The wire drawings use the same orthographic camera as the material layers.
bpy.context.view_layer.update()
matrix = cam.matrix_world.inverted()
for layer in ("base", "dock", "frame"):
    strokes = []
    for (name, m), (vs, fs) in parts.items():
        if name != layer or m == 3:
            continue
        projected = [matrix @ Vector(v) for v in vs]
        for f in fs:
            a, b, c = (projected[i] for i in f[:3])
            if (b - a).cross(c - a).z <= 0:
                continue
            coords = [projected[i] for i in f]
            xy = " ".join(
                f"{500 + 1000 * v.x / cam.data.ortho_scale:.1f},{500 - 1000 * v.y / cam.data.ortho_scale:.1f}"
                for v in coords
            )
            depth = sum(vs[i][2] for i in f) / len(f)
            tone = (
                "#90beff"
                if m == 1
                else "#fbfdff"
                if abs(a.z - b.z) < 0.001
                else "#e1edff"
            )
            stroke = f'<polygon points="{xy}" fill="{tone}" stroke-width="{0.6 if m == 2 else 1.05}"/>'
            strokes.append(
                (round(depth, 2), sum(v.z for v in coords) / len(coords), stroke)
            )
    body = "".join(item[2] for item in sorted(strokes))
    (out / f"{layer}.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" stroke="#235cb2" stroke-linejoin="round" fill-opacity=".86">'
        + body
        + "</svg>"
    )

for part in os.environ.get("CM_LAYERS", "base,dock,frame,uncovered").split(","):
    if part == "lines":
        continue
    for name, obj in objects:
        obj.hide_render = part == "uncovered" and name != "dock"
        obj.visible_camera = part in ("all", name, "uncovered")
    scene.render.filepath = str(out / f"{part}.png")
    bpy.ops.render.render(write_still=True)
