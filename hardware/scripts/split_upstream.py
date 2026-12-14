#!/usr/bin/env python3
"""把上游 PenBot-Mini 的装配 STEP 拆成：
  1. 可下单的打印件（每件一个 STEP + STL，薄方向朝上、底面落在 Z=0，单位 mm）
  2. 渲染和核对用的整机分组 STL（保持装配位置，Z 朝上）

运行（需要 build123d）：
    python hardware/scripts/split_upstream.py
"""
import json
import os
from build123d import Axis, Compound, Pos, Rot, export_step, export_stl, import_step

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "upstream", "penbot-mini.step")
PRINT_STL = os.path.join(ROOT, "print", "stl")
PRINT_STEP = os.path.join(ROOT, "print", "step")
ASM = os.path.join(ROOT, "assembly")

# 上游装配里打印件的体积（mm³，取整）→ 本项目的零件名
PRINTED = {
    26590: "U1-底壳",
    23601: "U2-上盖",
    2841: "U3-磁吸脚条",
    4158: "U4-主动臂-左",
    4931: "U5-主动臂-右",
    5382: "U6-从动臂-带笔座",
    3858: "U7-从动臂",
}
# 采购件按上游组件名分组，只用于渲染
BOUGHT = {
    "Petoi P1S": "servo_main",
    "SG90": "servo_lift",
    "XIAO": "electronics",
    "proto-board": "electronics",
    "SPDT": "electronics",
}


def to_z_up(shape):
    """上游模型 Y 朝上，转成 Z 朝上（X 不变，Y→Z，Z→-Y）。"""
    return Rot(90, 0, 0) * shape


def main():
    model = import_step(SRC)
    report = {"printed": [], "groups": {}}
    groups = {}
    found = {}
    for top in model.children:
        key = next((v for k, v in BOUGHT.items() if top.label.startswith(k)), None)
        for s in top.solids():
            v = round(s.volume)
            name = next((n for vol, n in PRINTED.items() if abs(vol - v) <= 2), None)
            if name:
                found[name] = s
                g = "printed_body" if name[:2] in ("U1", "U2", "U3") else "printed_arm"
                groups.setdefault(g, []).append(s)
            elif key:
                groups.setdefault(key, []).append(s)
            else:
                groups.setdefault("other", []).append(s)
    missing = set(PRINTED.values()) - set(found)
    assert not missing, "上游模型里没找到：%s" % missing

    for name, s in sorted(found.items()):
        zup = to_z_up(s)
        bb = zup.bounding_box()
        part = Pos(-bb.min.X, -bb.min.Y, -bb.min.Z) * zup
        part.label = name
        export_step(part, os.path.join(PRINT_STEP, name + ".step"))
        export_stl(part, os.path.join(PRINT_STL, name + ".stl"), tolerance=0.01, angular_tolerance=0.1)
        report["printed"].append({
            "name": name,
            "size_mm": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)],
            "volume_cm3": round(s.volume / 1000, 2),
        })
        export_stl(zup, os.path.join(ASM, "upstream-" + name + ".stl"), tolerance=0.02, angular_tolerance=0.15)
    for g, solids in groups.items():
        if g.startswith("printed"):
            continue
        comp = to_z_up(Compound(children=solids))
        export_stl(comp, os.path.join(ASM, "upstream-" + g + ".stl"), tolerance=0.03, angular_tolerance=0.2)
        report["groups"][g] = len(solids)
    with open(os.path.join(ASM, "upstream-拆件报告.json"), "w") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
