"""用 Blender 渲染整机装配图。

    /Applications/Blender.app/Contents/MacOS/Blender -b -P hardware/scripts/render_blender.py -- [视角...]

读取 hardware/assembly/*.stl（单位 mm，Z 朝上），按文件名上色，输出到 renders/。
可选视角：iso（默认）、top、front、detail。环境变量 TL_SAMPLES 调采样数，TL_RES 调宽度。
"""
import glob
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASM = os.path.join(ROOT, "hardware", "assembly")
OUT = os.path.join(ROOT, "renders")
SAMPLES = int(os.environ.get("TL_SAMPLES", "96"))
RES = int(os.environ.get("TL_RES", "2000"))
PREFIX = os.environ.get("TL_PREFIX", "TouchLab-整机")
ONLY = os.environ.get("TL_ONLY", "")  # 只导入文件名含此串的网格（调试用）
EXTRA = os.environ.get("TL_EXTRA", "")  # 额外加载的网格目录（相对 hardware/assembly），如 overhead
LAYOUT = os.environ.get("TL_LAYOUT", "")  # 非空时改为渲染 hardware/print/stl 下全部打印件的平铺图
TIP = Vector((98.2, 4.4, 12.0))           # 触头附近，detail 视角对准这里

# 文件名关键字 → (颜色 RGB, 粗糙度, 金属度)
MATS = [
    ("T2", (0.30, 0.42, 0.55), 0.6, 0.0),             # 底板：灰蓝
    ("T", (0.95, 0.45, 0.10), 0.55, 0.0),             # 本项目新增件：橙
    ("U1", (0.16, 0.17, 0.19), 0.6, 0.0),             # 机身：深灰
    ("U2", (0.22, 0.23, 0.26), 0.6, 0.0),
    ("U3", (0.16, 0.17, 0.19), 0.6, 0.0),
    ("U4", (0.88, 0.88, 0.86), 0.5, 0.0),             # 连杆：浅灰白
    ("U5", (0.88, 0.88, 0.86), 0.5, 0.0),
    ("U6", (0.80, 0.82, 0.84), 0.5, 0.0),
    ("U7", (0.80, 0.82, 0.84), 0.5, 0.0),
    ("servo_main", (0.55, 0.57, 0.62), 0.35, 0.8),
    ("servo_lift", (0.10, 0.25, 0.65), 0.45, 0.0),
    ("electronics", (0.05, 0.35, 0.20), 0.5, 0.1),
    ("other", (0.05, 0.35, 0.20), 0.5, 0.1),
    ("stand", (0.10, 0.10, 0.11), 0.35, 0.85),        # 俯拍支架：黑色金属
    ("camera", (0.06, 0.06, 0.07), 0.45, 0.0),
    ("lens", (0.02, 0.03, 0.08), 0.05, 0.3),
    ("fov", (0.98, 0.75, 0.10), 0.4, 0.0),           # 视野线：琥珀色
    ("phone_screen", (0.02, 0.02, 0.03), 0.08, 0.0),
    ("phone", (0.30, 0.32, 0.36), 0.35, 0.6),
    ("tip", (0.20, 0.20, 0.22), 0.9, 0.0),            # 导电布头：黑灰
    ("rod", (0.75, 0.75, 0.78), 0.3, 1.0),
    ("workspace", (0.10, 0.75, 0.95), 0.4, 0.0),
]


def material(name, rgb, rough, metal, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    views = argv or ["iso"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.scale_length = 0.001

    objs = []
    src = os.path.join(ROOT, "hardware", "print", "stl") if LAYOUT else ASM
    if os.environ.get("TL_DIR"):  # 只渲染 hardware/assembly 下某个子目录（如 xy 对比方案）
        src = os.path.join(ASM, os.environ["TL_DIR"])
    cursor_x, cursor_y, row_h = 0.0, 0.0, 0.0
    paths = glob.glob(os.path.join(src, "*.stl"))
    if EXTRA and not LAYOUT:
        paths += glob.glob(os.path.join(ASM, EXTRA, "*.stl"))
    for path in sorted(paths, key=lambda p: ("T2" in p, p)):
        base = os.path.splitext(os.path.basename(path))[0]
        if LAYOUT:
            base = "print-" + base
        if ONLY and ONLY not in base:
            continue
        bpy.ops.wm.stl_import(filepath=path)
        o = bpy.context.selected_objects[0]
        o.name = base
        key = base.split("-", 1)[1] if "-" in base else base
        spec = next((s for s in MATS if key.startswith(s[0]) or s[0] in key), ("x", (0.6, 0.6, 0.6), 0.5, 0.0))
        emit = 0.6 if ("workspace" in key or "fov" in key) else 0.0
        o.data.materials.append(material(base, spec[1], spec[2], spec[3], emit))
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
        if LAYOUT:  # 平铺：一行放满 230 mm 换行，件间隔 12 mm
            dx, dy = o.dimensions.x, o.dimensions.y
            if cursor_x + dx > 230 and cursor_x > 0:
                cursor_x, cursor_y, row_h = 0.0, cursor_y - row_h - 14, 0.0
            o.location = (cursor_x, cursor_y - dy, 0)
            cursor_x += dx + 12
            row_h = max(row_h, dy)
        objs.append(o)

    bpy.context.view_layer.update()  # 平铺改了位置，先刷新 matrix_world 再算包围盒
    lo = Vector((min(v[i] for o in objs for v in (o.matrix_world @ Vector(c) for c in o.bound_box)) for i in range(3)))
    hi = Vector((max(v[i] for o in objs for v in (o.matrix_world @ Vector(c) for c in o.bound_box)) for i in range(3)))
    center = (lo + hi) / 2
    size = max(hi - lo)

    # 桌面
    bpy.ops.mesh.primitive_plane_add(size=size * 12, location=(center.x, center.y, lo.z - 0.05))
    bpy.context.object.data.materials.append(material("desk", (0.86, 0.84, 0.80), 0.8, 0.0))

    # 灯光
    def area(loc, energy, sz):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.data.energy = energy
        l.data.size = sz
        d = center - Vector(loc)
        l.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    k = size
    area((center.x + k, center.y - k, hi.z + 1.4 * k), 9e5 * (k / 200) ** 2, k * 1.2)
    area((center.x - 1.3 * k, center.y - 0.3 * k, hi.z + 0.8 * k), 4e5 * (k / 200) ** 2, k * 1.5)
    area((center.x, center.y + 1.4 * k, hi.z + 0.6 * k), 3e5 * (k / 200) ** 2, k * 1.5)
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.92, 0.95, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.35

    scene.render.engine = "CYCLES"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = "GPU"
    except Exception as e:  # 没有 GPU 时用 CPU
        print("GPU 不可用，用 CPU：", e)
    scene.view_settings.view_transform = "Standard"

    cams = {
        "iso": ((1.25, -1.45, 1.15), 50, (RES, int(RES * 0.72))),
        "top": ((0.0, -0.001, 2.2), 50, (RES, int(RES * 0.8))),
        "front": ((0.0, -2.0, 0.35), 60, (RES, int(RES * 0.6))),
        "back": ((-1.2, 1.5, 1.0), 50, (RES, int(RES * 0.72))),
        "detail": ((1.0, -1.2, 0.55), 60, (RES, int(RES * 0.75))),
        "side": ((0.25, -1.6, 0.55), 50, (RES, int(RES * 0.8))),
    }
    os.makedirs(OUT, exist_ok=True)
    for v in views:
        dirv, lens, res = cams[v]
        bpy.ops.object.camera_add()
        cam = bpy.context.object
        cam.data.lens = lens
        cam.data.clip_end = size * 50
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y = res
        if v == "detail":
            cam.location = TIP + Vector(dirv).normalized() * 105
            cam.rotation_euler = (TIP - cam.location).to_track_quat("-Z", "Y").to_euler()
        elif v == "top":  # 俯视用正交，避免透视把高处的机身放大
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = max(hi.x - lo.x, (hi.y - lo.y) * res[0] / res[1]) * 1.12
            cam.location = Vector((center.x, center.y, hi.z + size))
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.location = center + Vector(dirv).normalized() * size * 2.0
            cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.ops.view3d.camera_to_view_selected()
            cam.location += (cam.location - center).normalized() * size * 0.12
        scene.render.filepath = os.path.join(OUT, "%s-%s.png" % (PREFIX, v))
        bpy.ops.render.render(write_still=True)
        print("已输出", scene.render.filepath)


main()
