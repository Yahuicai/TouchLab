#!/usr/bin/env python3
"""TouchLab 自己设计的适配件（单位 mm）。

  T1-触头套筒       插进上游 U6 的 10.16 mm 笔夹，M3 螺杆在里面上下浮动，底部装导电布笔头
  T2-手机定位底板   机器人和手机放在同一块板上：机身限位、磁铁坑、手机槽（单侧 + 一端做基准）
  T3-手机垫块       填手机和近侧挡边之间的空隙，按手机宽度出几种厚度

另外输出渲染用的场景件（手机外形、屏幕、可达矩形、笔头、螺杆），全部放在装配坐标系
（和 split_upstream.py 的整机一致：Z 朝上，两只主舵机轴心在 (18.0, -31.4) 和 (18.0, -6.0)）。

运行：python hardware/scripts/build_touchlab_parts.py
"""
import json
import os

from build123d import (Align, Axis, Box, BuildPart, BuildSketch, Cylinder, Locations, Mode,
                       Pos, Rectangle, RectangleRounded, Text, export_step, export_stl, extrude,
                       fillet, chamfer, Plane)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRINT_STL = os.path.join(ROOT, "print", "stl")
PRINT_STEP = os.path.join(ROOT, "print", "step")
ASM = os.path.join(ROOT, "assembly")
WS = json.load(open(os.path.join(ASM, "workspace.json")))

# ---- 上游装配里量到的基准（split_upstream.py 坐标系） ----
CLAMP_XY = (98.2, 4.4)       # U6 笔夹孔中心，孔径 10.16，Z 27.0–33.3
CLAMP_BORE = 10.16
FOOT_Z = -6.35               # U3 磁吸脚条底面 = 机器人落在底板上的高度
BODY = (-47.6, 31.2, -40.6, 3.2)          # 机身外形 x0,x1,y0,y1
MAGNETS = [(-39.9, -8.9), (-39.9, -28.5)] # U3 底面磁铁坑（直径 5.08）
MOTOR_MID = (18.0, -18.7)                 # 两主舵机轴心中点 = 固件坐标原点

# 固件坐标 (fx 横向, fy 向前) → 装配坐标
def fw_to_asm(fx, fy):
    return MOTOR_MID[0] + fy, MOTOR_MID[1] - fx

r = WS["最大矩形"]
WX0, WY1 = fw_to_asm(r["x_min"], r["y_min"])
WX1, WY0 = fw_to_asm(r["x_max"], r["y_max"])
WS_RECT = (min(WX0, WX1), max(WX0, WX1), min(WY0, WY1), max(WY0, WY1))

# ---- 手机 ----
PHONES = {  # 长、宽、厚（官方外形，不含壳）
    "Pixel8": (150.5, 70.8, 8.9),
    "iPhone11": (150.9, 75.7, 8.3),
}
POCKET_W, POCKET_L = 82.0, 160.0   # 手机槽内净宽、净长（够放带薄壳的手机）
RAIL_H, RAIL_T = 3.0, 4.0          # 挡边高、厚（3 mm 低于两款手机侧键下沿）
PLATE_T = 3.0
CABLE_NOTCH = 18.0                 # 两端挡边中间留口，走充电线
WS_CX = (WS_RECT[2] + WS_RECT[3]) / 2
FAR_X = 133.0                      # 远侧挡边内侧 = 手机基准边
POCKET = (FAR_X - POCKET_W, FAR_X, WS_CX - POCKET_L / 2, WS_CX + POCKET_L / 2)
PLATE = (BODY[0] - 7.4, FAR_X + RAIL_T, POCKET[2] - RAIL_T, POCKET[3] + RAIL_T)


def save(part, name, print_part=True):
    """print_part=True 时另存一份落地（底面 Z=0）的可打印件。"""
    export_stl(part, os.path.join(ASM, "new-" + name + ".stl"), tolerance=0.02, angular_tolerance=0.15)
    if print_part:
        bb = part.bounding_box()
        p = Pos(-bb.min.X, -bb.min.Y, -bb.min.Z) * part
        export_stl(p, os.path.join(PRINT_STL, name + ".stl"), tolerance=0.01, angular_tolerance=0.1)
        export_step(p, os.path.join(PRINT_STEP, name + ".step"))
        return [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)], round(part.volume / 1000, 2)


def t1_sleeve(z0):
    """触头套筒。外径 10.0 插进 10.16 笔夹，靠笔夹螺丝锁紧，高度可调。
    中心 3.4 通孔让 M3×40 螺丝上下滑；底部 5.8×9 沉孔放笔芯弹簧（外径 ≤5.5）；
    顶部有 1.6 宽的走线槽，把螺丝头下压的接地线引出。"""
    L = 30.0
    with BuildPart() as p:
        with Locations((CLAMP_XY[0], CLAMP_XY[1], z0)):
            Cylinder(5.0, L, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((CLAMP_XY[0], CLAMP_XY[1], z0)):
            Cylinder(1.7, L, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
            Cylinder(2.9, 9.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        with Locations((CLAMP_XY[0] + 3.4, CLAMP_XY[1], z0 + L - 2.0)):
            Box(3.6, 1.6, 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        # 每 2 mm 一道浅刻线，方便记录插入深度
        for i in range(1, 6):
            with Locations((CLAMP_XY[0], CLAMP_XY[1], z0 + 10 + i * 2.0)):
                Cylinder(5.0, 0.4, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
                Cylinder(4.75, 0.4, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        chamfer(p.edges().filter_by(Axis.Z, reverse=True).group_by(Axis.Z)[0], 0.4)
    return p.part


def t2_plate():
    x0, x1, y0, y1 = PLATE
    top = FOOT_Z
    with BuildPart() as p:
        with Locations(((x0 + x1) / 2, (y0 + y1) / 2, top)):
            Box(x1 - x0, y1 - y0, PLATE_T, align=(Align.CENTER, Align.CENTER, Align.MAX))
        fillet(p.edges().filter_by(Axis.Z), 6.0)
        # 手机槽：远侧挡边（基准）+ 近侧挡边 + 两端挡边（中间留线口）
        px0, px1, py0, py1 = POCKET
        rails = [
            ((px1 + RAIL_T / 2, (py0 + py1) / 2), (RAIL_T, py1 - py0 + 2 * RAIL_T)),
            ((px0 - RAIL_T / 2, (py0 + py1) / 2), (RAIL_T, py1 - py0 + 2 * RAIL_T)),
        ]
        seg = (POCKET_W - CABLE_NOTCH) / 2
        for y in (py0 - RAIL_T / 2, py1 + RAIL_T / 2):
            rails.append(((px0 + seg / 2, y), (seg, RAIL_T)))
            rails.append(((px1 - seg / 2, y), (seg, RAIL_T)))
        for (cx, cy), (w, l) in rails:
            with Locations((cx, cy, top)):
                Box(w, l, RAIL_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # 机身限位：后边和右侧各一条 L 形挡条，留 0.4 间隙
        bx0, bx1, by0, by1 = BODY
        g = 0.4
        with Locations((bx0 - g - 1.5, (by0 + by1) / 2, top)):
            Box(3.0, by1 - by0 + 6, RAIL_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations(((bx0 + bx1) / 2 - 15, by0 - g - 1.5, top)):
            Box(bx1 - bx0 - 30, 3.0, RAIL_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # 磁铁坑：对准 U3 底面的两颗磁铁，5.2×2.1
        for mx, my in MAGNETS:
            with Locations((mx, my, top)):
                Cylinder(2.6, 2.1, align=(Align.CENTER, Align.CENTER, Align.MAX), mode=Mode.SUBTRACT)
        # 手机槽底部减重窗，同时方便从下面顶出手机
        with Locations(((px0 + px1) / 2, (py0 + py1) / 2, top - PLATE_T)):
            Box(36, 90, PLATE_T, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        # 近侧挡边上的取手机缺口
        with Locations((px0 - RAIL_T / 2, (py0 + py1) / 2, top)):
            Box(RAIL_T + 0.2, 30, RAIL_H, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        # 底板标记：可达矩形的四个角在槽外的延长刻线
        wx0, wx1, wy0, wy1 = WS_RECT
        for y in (wy0, wy1):
            with Locations((px0 - RAIL_T - 6, y, top)):
                Box(8, 0.8, 0.4, align=(Align.CENTER, Align.CENTER, Align.MAX), mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(top)) as s:
            with Locations(((bx0 + bx1) / 2 + 8, by1 + 10)):
                Text("TouchLab T2", 6)
        extrude(amount=-0.4, mode=Mode.SUBTRACT)
    return p.part


def t3_spacer(width):
    """近侧挡边和手机之间的垫块，长 60，高 2.8（略低于挡边）。"""
    px0 = POCKET[0]
    with BuildPart() as p:
        with Locations((px0 + width / 2, WS_CX, FOOT_Z)):
            Box(width, 60, 2.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(p.edges().filter_by(Axis.Z), min(1.0, width / 2 - 0.05))
        with Locations((px0 + width / 2, WS_CX, FOOT_Z)):
            Box(width - 2, 24, 1.4, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    return p.part


def scene(phone="Pixel8"):
    L, W, T = PHONES[phone]
    px1 = FAR_X
    cx, cy = px1 - W / 2, WS_CX
    with BuildPart() as body:
        with Locations((cx, cy, FOOT_Z)):
            Box(W, L, T - 0.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(body.edges().filter_by(Axis.Z), 9.0)
        fillet(body.edges().group_by(Axis.Z)[0], 1.2)
    with BuildPart() as glass:
        with Locations((cx, cy, FOOT_Z + T - 0.6)):
            Box(W - 0.6, L - 0.6, 0.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(glass.edges().filter_by(Axis.Z), 8.7)
    screen_z = FOOT_Z + T
    wx0, wx1, wy0, wy1 = WS_RECT
    with BuildPart() as ws:
        with Locations(((wx0 + wx1) / 2, (wy0 + wy1) / 2, screen_z + 0.02)):
            Box(wx1 - wx0, wy1 - wy0, 0.15, align=(Align.CENTER, Align.CENTER, Align.MIN))
            Box(wx1 - wx0 - 1.6, wy1 - wy0 - 1.6, 0.15, align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT)
    # 导电布笔头（直径 7，高 6）+ M3 螺母，压在屏幕上；M3×40 螺杆穿过套筒
    tip_z = screen_z
    with BuildPart() as tip:
        with Locations((CLAMP_XY[0], CLAMP_XY[1], tip_z)):
            Cylinder(3.5, 6.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(tip.edges().group_by(Axis.Z)[0], 2.0)
    nut_z = tip_z + 6.0
    sleeve_z = nut_z + 2.4 + 2.0   # 螺母 2.4 厚，套筒底离螺母 2 mm（弹簧还有 2 mm 余量）
    with BuildPart() as rod:
        with Locations((CLAMP_XY[0], CLAMP_XY[1], nut_z)):
            Cylinder(3.15, 2.4, align=(Align.CENTER, Align.CENTER, Align.MIN))
            Cylinder(1.5, 40, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((CLAMP_XY[0], CLAMP_XY[1], sleeve_z + 30)):
            Cylinder(2.75, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return body.part, glass.part, ws.part, tip.part, rod.part, sleeve_z, screen_z


def main():
    rep = {"可达矩形_装配坐标": [round(v, 1) for v in WS_RECT], "parts": []}
    body, glass, ws, tip, rod, sleeve_z, screen_z = scene("Pixel8")
    s = t1_sleeve(sleeve_z)
    size, vol = save(s, "T1-触头套筒")
    rep["parts"].append({"name": "T1-触头套筒", "size_mm": size, "volume_cm3": vol,
                         "装配": "套筒底 Z=%.1f，笔夹 Z 27.0–33.3，屏幕 Z=%.2f（Pixel 8 裸机）" % (sleeve_z, screen_z)})
    plate = t2_plate()
    size, vol = save(plate, "T2-手机定位底板")
    rep["parts"].append({"name": "T2-手机定位底板", "size_mm": size, "volume_cm3": vol})
    for phone, (L, W, T) in PHONES.items():
        gap = POCKET_W - W
        w = round(gap - 0.3, 1)   # 留 0.3 间隙
        sp = t3_spacer(w)
        name = "T3-手机垫块-%s-%.1fmm" % (phone, w)
        size, vol = save(sp, name)
        rep["parts"].append({"name": name, "size_mm": size, "volume_cm3": vol})
        if phone == "Pixel8":
            export_stl(sp, os.path.join(ASM, "new-T3-垫块.stl"))
    os.remove(os.path.join(ASM, "new-T3-手机垫块-Pixel8-10.9mm.stl")) if os.path.exists(
        os.path.join(ASM, "new-T3-手机垫块-Pixel8-10.9mm.stl")) else None
    for f in os.listdir(ASM):
        if f.startswith("new-T3-手机垫块-"):
            os.remove(os.path.join(ASM, f))
    for part, name in ((body, "scene-phone"), (glass, "scene-phone_screen"), (ws, "scene-workspace"),
                       (tip, "scene-tip"), (rod, "scene-rod")):
        export_stl(part, os.path.join(ASM, name + ".stl"), tolerance=0.03, angular_tolerance=0.2)
    rep["底板外形"] = [round(PLATE[1] - PLATE[0], 1), round(PLATE[3] - PLATE[2], 1)]
    with open(os.path.join(ASM, "touchlab-适配件报告.json"), "w") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    print(json.dumps(rep, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
