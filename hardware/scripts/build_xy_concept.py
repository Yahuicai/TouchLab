#!/usr/bin/env python3
"""对比方案：X/Y 直角坐标龙门（只用于渲染和估算，不是可下单的图纸）。

结构：
  - 两根 Ø8 光杆沿手机长边（Y）架在四个打印端座上，Y 步进电机在一端，同步带拉动横梁
  - 横梁是两根 Ø6 光杆（X），两端各一个打印滑块骑在 Y 光杆上，X 步进电机装在右滑块上
  - 刀架滑块在横梁上，带 SG90 抬落 + 现有 T1 触头套筒
  - 一个俯拍摄像头（单支架）
坐标：桌面 Z=0，手机中心在原点，长边沿 Y。输出 hardware/assembly/xy/。
"""
import math
import os

from build123d import Align, Axis, Box, BuildPart, Compound, Cylinder, Locations, Pos, Rot, Solid, Vector, export_stl, fillet

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assembly", "xy")
PLATE = (250.0, 200.0, 4.0)
PHONE = (70.8, 150.5, 8.9)
SCREEN_Z = PLATE[2] + PHONE[2]
DISPLAY = (64.0, 140.0)          # Pixel 8 显示区约尺寸
RAIL_X, RAIL_Z, RAIL_L = 72.0, 48.0, 220.0
BRIDGE_Y = 18.0                  # 渲染时横梁所在位置
TOOL_X = -14.0                   # 刀架所在位置


def cyl_between(a, b, r):
    a, b = Vector(*a), Vector(*b)
    d = b - a
    c = Cylinder(r, d.length, align=(Align.CENTER, Align.CENTER, Align.MIN))
    z = Vector(0, 0, 1)
    axis = z.cross(d)
    ang = math.degrees(math.acos(max(-1, min(1, z.dot(d) / d.length))))
    if axis.length > 1e-9:
        c = c.rotate(Axis((0, 0, 0), tuple(axis.normalized())), ang)
    return Pos(a.X, a.Y, a.Z) * c


def rbox(cx, cy, z0, w, l, h, r=2.0):
    with BuildPart() as p:
        with Locations((cx, cy, z0)):
            Box(w, l, h, align=(Align.CENTER, Align.CENTER, Align.MIN))
        if r:
            fillet(p.edges().filter_by(Axis.Z), r)
    return p.part


def save(shape, name):
    export_stl(shape, os.path.join(OUT, "xy-" + name + ".stl"), tolerance=0.03, angular_tolerance=0.2)


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    W, L, T = PLATE
    save(rbox(0, 0, 0, W, L, T, 8), "T2底板")
    # 手机与屏幕
    with BuildPart() as ph:
        with Locations((0, 0, T)):
            Box(PHONE[0], PHONE[1], PHONE[2] - 0.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(ph.edges().filter_by(Axis.Z), 9)
    save(ph.part, "phone")
    save(rbox(0, 0, SCREEN_Z - 0.6, PHONE[0] - 0.6, PHONE[1] - 0.6, 0.6, 8.7), "phone_screen")
    # 可点范围：几乎整块显示区（青框）
    dw, dl = DISPLAY
    frame = rbox(0, 0, SCREEN_Z + 0.02, dw, dl, 0.15, 0) - rbox(0, 0, SCREEN_Z + 0.02, dw - 1.6, dl - 1.6, 0.15, 0)
    save(frame, "workspace")
    # 手机挡边（两侧 + 一端）
    rails = [rbox(PHONE[0] / 2 + 3, 0, T, 4, PHONE[1] + 10, 3, 0), rbox(-PHONE[0] / 2 - 3, 0, T, 4, PHONE[1] + 10, 3, 0),
             rbox(0, -PHONE[1] / 2 - 3, T, PHONE[0] + 10, 4, 3, 0)]
    save(Compound(rails), "T2挡边")
    # Y 轴：四个端座 + 两根 Ø8 光杆
    ends = []
    for x in (-RAIL_X, RAIL_X):
        for y in (-RAIL_L / 2 + 8, RAIL_L / 2 - 8):
            ends.append(rbox(x, y, T, 22, 16, RAIL_Z - T + 9, 2))
    save(Compound(ends), "T端座")
    rods = [cyl_between((x, -RAIL_L / 2, RAIL_Z), (x, RAIL_L / 2, RAIL_Z), 4) for x in (-RAIL_X, RAIL_X)]
    # 横梁：两根 Ø6 光杆
    rods += [cyl_between((-RAIL_X, BRIDGE_Y + dy, RAIL_Z + 2), (RAIL_X, BRIDGE_Y + dy, RAIL_Z + 2), 3) for dy in (-9, 9)]
    # 触头螺杆
    tip_z = SCREEN_Z
    rods.append(Pos(TOOL_X, BRIDGE_Y, tip_z + 6) * Cylinder(3.15, 2.4, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    rods.append(Pos(TOOL_X, BRIDGE_Y, tip_z + 6) * Cylinder(1.5, 46, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    save(Compound(rods), "rod")
    # Y 滑块（横梁两端）+ 刀架
    sliders = [rbox(x, BRIDGE_Y, RAIL_Z - 9, 26, 34, 20, 3) for x in (-RAIL_X, RAIL_X)]
    sliders.append(rbox(TOOL_X, BRIDGE_Y, RAIL_Z - 8, 30, 30, 18, 3))
    # T1 套筒（沿用五连杆方案的触头）
    sleeve_z = tip_z + 6 + 2.4 + 2.0
    sliders.append(Pos(TOOL_X, BRIDGE_Y, sleeve_z) * Cylinder(5, 30, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    save(Compound(sliders), "T滑块与刀架")
    with BuildPart() as tip:
        with Locations((TOOL_X, BRIDGE_Y, tip_z)):
            Cylinder(3.5, 6, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(tip.edges().group_by(Axis.Z)[0], 2)
    save(tip.part, "tip")
    # 抬落舵机 SG90（刀架上）
    save(rbox(TOOL_X + 16, BRIDGE_Y, RAIL_Z - 4, 12.4, 23, 22, 1), "servo_lift")
    # 步进电机：Y 电机在左后端座外侧，X 电机在右滑块上（42 步进，42×42×34）
    motors = [rbox(-RAIL_X, -RAIL_L / 2 - 14, T, 42, 34, 42, 3), rbox(RAIL_X + 30, BRIDGE_Y, RAIL_Z - 12, 34, 42, 42, 3)]
    save(Compound(motors), "stand-步进电机")
    # 同步带（示意）
    belts = [rbox(-RAIL_X + 9, 0, RAIL_Z + 4, 1.5, RAIL_L - 20, 6, 0), rbox(0, BRIDGE_Y + 13, RAIL_Z + 8, 2 * RAIL_X - 20, 1.5, 6, 0)]
    save(Compound(belts), "camera-同步带")
    # 单个俯拍摄像头 + 支架（立柱在底板 +X 外侧）
    cam_z = SCREEN_Z + 280
    pole = (W / 2 + 50, 0)
    base = rbox(pole[0], pole[1], 0, 90, 120, 12, 10)
    stand = [base, Pos(pole[0], pole[1], 12) * Cylinder(8, cam_z + 48, align=(Align.CENTER, Align.CENTER, Align.MIN)),
             cyl_between((pole[0], 0, cam_z + 45), (0, 0, cam_z + 45), 6.5),
             cyl_between((0, 0, cam_z + 45), (0, 0, cam_z + 18), 4.5), Pos(0, 0, cam_z + 18) * Solid.make_sphere(8)]
    save(Compound(stand), "stand")
    save(rbox(0, 0, cam_z, 30, 95, 26, 6), "camera_top")
    save(Pos(0, 0, cam_z + 0.5) * Cylinder(9, 2, align=(Align.CENTER, Align.CENTER, Align.MAX)), "lens_top")
    hx, hy = PHONE[0] / 2, PHONE[1] / 2
    save(Compound([cyl_between((0, 0, cam_z - 1.5), (x, y, SCREEN_Z + 0.3), 0.6)
                   for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]), "fov")
    print("占地约 %.0f × %.0f mm（不含相机支架），横梁高 %.0f mm，可点范围约 %.0f × %.0f mm"
          % (W, L, RAIL_Z, dw, dl))


if __name__ == "__main__":
    main()
