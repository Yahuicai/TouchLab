#!/usr/bin/env python3
"""俯拍方案的示意件（只用于渲染，不打印）：一个桌面悬臂支架，横臂挂俯拍摄像头，
立柱下段夹侧拍摄像头（不另用三脚架），外加视野线。

外形按常见的桌面 1/4 悬臂支架和夹显示器的摄像头近似，不是具体商品的精确尺寸。
坐标与整机一致（装配坐标，Z 朝上，桌面 Z=-9.35）。输出到 hardware/assembly/overhead/。
"""
import math
import os

from build123d import (Align, Box, BuildPart, Cylinder, Locations, Pos, Rot, Vector, export_stl,
                       fillet, Axis, Solid, Compound)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assembly", "overhead")
DESK = -9.35
SCREEN_Z = 2.55
PHONE = (62.2, 133.0, -90.0, 60.5)          # Pixel 8 外形 x0,x1,y0,y1（贴远侧挡边）
CX, CY = (PHONE[0] + PHONE[1]) / 2, (PHONE[2] + PHONE[3]) / 2
CAM_Z = SCREEN_Z + 280                      # 镜头离屏幕约 28 cm
POLE = (185.0, CY)                          # 立柱放在底板远侧外面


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


def main():
    os.makedirs(OUT, exist_ok=True)
    # 支架：加重底座 + 立柱 + 横臂 + 云台球头
    with BuildPart() as base:
        with Locations((POLE[0], POLE[1], DESK)):
            Box(90, 120, 12, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(base.edges().filter_by(Axis.Z), 10)
    pole = Pos(POLE[0], POLE[1], DESK + 12) * Cylinder(8, CAM_Z + 60 - DESK - 12,
                                                         align=(Align.CENTER, Align.CENTER, Align.MIN))
    arm_z = CAM_Z + 45
    arm = cyl_between((POLE[0] + 6, POLE[1], arm_z), (CX, CY, arm_z), 6.5)
    knob = Pos(POLE[0], POLE[1], arm_z) * Cylinder(12, 22, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    ball = cyl_between((CX, CY, arm_z), (CX, CY, CAM_Z + 18), 4.5) + Pos(CX, CY, CAM_Z + 18) * Solid.make_sphere(8)
    stand = Compound([base.part, pole, arm, knob, ball])
    export_stl(stand, os.path.join(OUT, "scene-stand.stl"), tolerance=0.05, angular_tolerance=0.2)

    # 俯拍摄像头（按海康威视 E14a 这类横条形摄像头近似：约 95×30×30，镜头朝下）
    with BuildPart() as cam:
        with Locations((CX, CY, CAM_Z)):
            Box(30, 95, 26, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(cam.edges(), 6)
    lens = Pos(CX, CY, CAM_Z + 0.5) * Cylinder(9, 2.0, align=(Align.CENTER, Align.CENTER, Align.MAX))
    export_stl(cam.part, os.path.join(OUT, "scene-camera_top.stl"))
    export_stl(lens, os.path.join(OUT, "scene-lens_top.stl"))

    # 视野线：镜头到手机四角
    corners = [(PHONE[0], PHONE[2]), (PHONE[1], PHONE[2]), (PHONE[1], PHONE[3]), (PHONE[0], PHONE[3])]
    lines = [cyl_between((CX, CY, CAM_Z - 1.5), (x, y, SCREEN_Z + 0.3), 0.6) for x, y in corners]
    export_stl(Compound(lines), os.path.join(OUT, "scene-fov.stl"))

    # 侧拍摄像头：夹在同一根立柱下段，低角度对着触头
    tip = (98.2, 4.4, SCREEN_Z + 4)
    side = (POLE[0] - 22.0, POLE[1] + 4.0, 55.0)
    d = Vector(*tip) - Vector(*side)
    yaw = math.degrees(math.atan2(d.Y, d.X))
    pitch = math.degrees(math.atan2(-d.Z, math.hypot(d.X, d.Y)))
    body = Box(26, 60, 24)
    body = Rot(0, pitch, yaw) * body
    body = Pos(*side) * body
    clamp = cyl_between((POLE[0] - 10, side[1], side[2]), (POLE[0] + 10, side[1], side[2]), 0.1)  # 占位
    clamp = Pos(POLE[0], POLE[1], side[2] - 8) * Cylinder(11, 16, align=(Align.CENTER, Align.CENTER, Align.MIN))
    bracket = cyl_between((POLE[0] - 9, POLE[1], side[2]), (side[0] + 8, side[1], side[2]), 3.5)
    export_stl(Compound([body]), os.path.join(OUT, "scene-camera_side.stl"))
    export_stl(Compound([clamp, bracket]), os.path.join(OUT, "scene-stand_clamp.stl"))
    print("俯拍镜头中心", (round(CX, 1), round(CY, 1), round(CAM_Z, 1)), "离屏", round(CAM_Z - SCREEN_Z), "mm")


if __name__ == "__main__":
    main()
