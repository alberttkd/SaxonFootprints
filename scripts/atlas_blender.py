"""Run with Blender 5.1 in background from the repository root."""

import bpy as b
import numpy as np
import sys
import json
import math
from mathutils import Vector
from pathlib import Path

out = Path("reports/atlas").resolve()
args = sys.argv[sys.argv.index("--") + 1 :]
for job in args:
    preview = job.endswith("_draft")
    label = job.removesuffix("_draft")
    hero = label == "row"
    path = Path(
        "runs/edition", "388_5610" if label == "forest" else "424_5646"
    ).resolve()
    b.ops.wm.read_factory_settings(use_empty=True)
    s = b.context.scene
    s.render.engine = "CYCLES"
    prefs = b.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "CUDA"
        if any(d.use for d in prefs.devices):
            s.cycles.device = "GPU"
    except Exception:
        pass
    s.cycles.samples = 4 if preview else 20
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.cycles.seed = 42
    s.render.film_transparent = True
    s.render.resolution_x = 1152 if preview else (3300 if hero else 2200)
    s.render.resolution_y = int(s.render.resolution_x * (0.8 if hero else 0.68))
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    world = b.data.worlds.new("Sky")
    s.world = world
    world.use_nodes = True
    sky = world.node_tree.nodes.get("Background")
    sky.inputs[0].default_value = (0.68, 0.78, 1, 1)
    sky.inputs[1].default_value = 0.65

    def material(name, color):
        mat = b.data.materials.new(name)
        mat.use_nodes = True
        bs = mat.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value = (*color, 1)
        bs.inputs["Roughness"].default_value = 0.85
        return mat

    wall = material("Lime plaster", (0.53, 0.48, 0.39))
    section = material("Section", (0.045, 0.054, 0.06))
    land = material("Orthophoto", (1, 1, 1))
    nodes = land.node_tree.nodes
    link = land.node_tree.links.new

    def tex(filename):
        t = nodes.new("ShaderNodeTexImage")
        t.image = b.data.images.load(str(path / filename))
        return t.outputs[0]

    hsv = nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.53 if hero else 0.91
    hsv.inputs["Value"].default_value = 0.92
    link(tex("rgb.jpg"), hsv.inputs["Color"])
    color = hsv.outputs[0]
    if hero:
        mix = nodes.new("ShaderNodeMixRGB")
        mix.inputs[2].default_value = (1, 0.20, 0.018, 1)
        link(tex("five.png"), mix.inputs[0])
        link(color, mix.inputs[1])
        color = mix.outputs[0]
    link(color, nodes.get("Principled BSDF").inputs["Base Color"])

    def mesh(name, verts, faces, mats, indices=None, smooth=False):
        m = b.data.meshes.new(name)
        m.from_pydata(verts, [], faces)
        m.update()
        for mat in mats:
            m.materials.append(mat)
        if indices is not None:
            m.polygons.foreach_set(
                "material_index", np.asarray(indices, dtype=np.int32)
            )
        if smooth:
            m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), dtype=bool))
        if land in mats:
            vi = np.empty(len(m.loops), dtype=np.int32)
            m.loops.foreach_get("vertex_index", vi)
            uv = np.ascontiguousarray(np.array(verts, dtype=np.float32)[vi, :2] / 2000)
            m.uv_layers.new().data.foreach_set("uv", uv.ravel())
        obj = b.data.objects.new(name, m)
        s.collection.objects.link(obj)
        return obj

    cx, cy, r, step = (1038, 1015, 124, 1) if hero else (1000, 1000, 1000, 2)
    a = np.arange(cx - r, cx + r, step)
    t = np.arange(cy - r, cy + r, step)
    xx, yy = np.meshgrid(a, t)
    zz = np.load(path / ("bare.npy" if hero else "z.npy"))[yy, xx]
    n = len(a)
    vert = np.stack((xx + 0.5, yy + 0.5, zz), axis=-1).reshape(-1, 3)
    ix = np.arange(n * n, dtype=np.int32).reshape(n, n)[:-1, :-1].ravel()
    faces = np.stack([ix, ix + 1, ix + n + 1, ix + n], axis=1)
    mesh("Surface", vert.tolist(), faces.tolist(), [land], smooth=True)
    edge = np.arange(n * n).reshape(n, n)
    ring = np.concatenate(
        [edge[0, :-1], edge[:-1, -1], edge[-1, :0:-1], edge[:0:-1, 0]]
    )
    rim = vert[ring]
    low = rim.copy()
    low[:, 2] = -10 if hero else -78
    h = len(rim)
    mesh(
        "Cut",
        np.vstack([rim, low]).tolist(),
        [(j, j + h, (j + 1) % h + h, (j + 1) % h) for j in range(h)],
        [section],
    )
    vs = []
    fs = []
    ids = []
    for typ, pts in json.loads((path / "faces.json").read_text()):
        if any(abs(x - cx) > r or abs(y - cy) > r for x, y, z in pts):
            continue
        fs.append(tuple(range(len(vs), len(vs) + len(pts))))
        vs += pts
        ids.append(typ)
    mesh("GeoSN LoD2", vs, fs, [land, wall], ids)
    if hero:
        # Procedural crowns indicate the location and approximate scale of surface peaks.
        import random

        rng = random.Random(67)
        mats = [
            material("Foliage", v)
            for v in [
                (0.063, 0.082, 0.047),
                (0.115, 0.13, 0.076),
                (0.19, 0.178, 0.105),
                (0.22, 0.235, 0.127),
                (0.078, 0.098, 0.081),
                (0.097, 0.075, 0.05),
            ]
        ]
        prototypes = []
        for variant in range(5):
            vs = []
            fs = []
            ids = []

            def twig(u, v, radius):
                normal = (v - u).normalized()
                side = normal.orthogonal().normalized() * radius
                side2 = normal.cross(side)
                k = len(vs)
                for pos, scale in [(u, 1), (v, 0.55)]:
                    vs.extend(
                        [
                            pos + side * scale,
                            pos + side2 * scale,
                            pos - side * scale,
                            pos - side2 * scale,
                        ]
                    )
                for i in range(4):
                    j = (i + 1) % 4
                    fs.append((k + i, k + j, k + j + 4, k + i + 4))
                    ids.append(5)

            twig(Vector((0, 0, -0.04)), Vector((0, 0, 0.81)), 0.018)
            for j in range(24):
                az = j * 2.399
                h = 0.44 + 0.48 * j / 24
                rad = rng.uniform(0.09, 0.22) * (1 - 0.5 * (j / 24) ** 4)
                core = Vector((rad * math.sin(az), rad * math.cos(az), h))
                twig(Vector((0, 0, h - 0.23)), core, 0.005)
                for g in range(8):
                    tip = core + Vector(
                        [
                            rng.uniform(-0.075, 0.075),
                            rng.uniform(-0.075, 0.075),
                            rng.uniform(0.01, 0.12),
                        ]
                    )
                    twig(core, tip, 0.002)
                    for leaf in range(22):
                        a = tip + Vector([rng.gauss(0, 0.028) for _ in range(3)])
                        e = Vector([rng.uniform(-0.036, 0.036) for _ in range(3)])
                        f = e.orthogonal()
                        k = len(vs)
                        vs.extend([a - e, a + e, a + f])
                        fs.append((k, k + 1, k + 2))
                        ids.append(rng.choice([variant, variant, 0, 1, 2]))
            tree = mesh("Crown proxy", vs, fs, mats, ids)
            prototypes.append(tree.data)
            b.data.objects.remove(tree, do_unlink=True)
        for x, y, z, height in np.load(path / "trees.npy"):
            if max(abs(x - cx), abs(y - cy)) > r - 3:
                continue
            tree = b.data.objects.new("Surface return", rng.choice(prototypes))
            s.collection.objects.link(tree)
            tree.location = (x, y, z)
            tree.scale = (min(height, 17), min(height, 17), height)
            tree.rotation_euler.z = rng.random() * 6.28
    b.ops.object.light_add(type="SUN")
    sun = b.context.object
    sun.data.energy = 3.1
    sun.data.angle = 0.11
    sun.data.color = (1, 0.84, 0.64)
    sun.rotation_euler = Vector((0.85, 0.35, -0.73)).to_track_quat("-Z", "Y").to_euler()
    target = Vector((cx, cy, 12 if hero else (94 if label == "forest" else 4)))
    view = Vector((-0.9, -0.60, 0.91) if hero else (0.41, -1, 0.59))
    b.ops.object.camera_add(location=target + view * 3300)
    cam = b.context.object
    s.camera = cam
    cam.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2 * r * (1.46 if hero else 1.38)
    cam.data.clip_end = 12000
    s.render.filepath = str(out / (job + ".png"))
    b.ops.render.render(write_still=True)
