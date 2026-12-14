#!/usr/bin/env python3
"""按上游固件的五连杆逆解，算触头可达区域和其中最大的矩形（单位 mm）。

坐标：原点在两只主舵机轴心连线的中点，x 为横向（沿两轴连线），y 为向前。
限制条件（比固件更保守，避免靠近奇异位形和连杆打架）：
  - 两根从动臂夹角在 MIN_ELBOW..MAX_ELBOW 之间
  - 主动臂角度在舵机行程内，且不向后扫进机身（CRANK_MIN..CRANK_MAX）
只用标准库。结果写到 hardware/assembly/workspace.json。
"""
import json
import math
import os

L1 = 50.8          # 主动臂
L2 = 50.8          # 从动臂
DIST = 25.4        # 两主舵机轴距
PEN = 19.05        # 触头沿右侧从动臂向外的偏置
MIN_ELBOW, MAX_ELBOW = 25.0, 155.0
CRANK_MIN, CRANK_MAX = -20.0, 200.0   # 主动臂相对 +x 的角度范围（度）
STEP = 1.0


def ik(tx, ty):
    """照固件 solveInternalFromTip + IK。返回 (t1, t2, 关节点) 或 None。"""
    mag = math.hypot(tx, ty)
    if mag < 1e-6:
        return None
    px, py = tx - PEN * tx / mag, ty - PEN * ty / mag
    for _ in range(12):
        dx2 = px - DIST / 2
        r2 = math.hypot(dx2, py)
        if r2 > L1 + L2 or r2 < abs(L1 - L2) or r2 < 1e-6:
            return None
        t2 = math.atan2(py, dx2) - math.acos((L1 * L1 + r2 * r2 - L2 * L2) / (2 * L1 * r2))
        j2x, j2y = DIST / 2 + L1 * math.cos(t2), L1 * math.sin(t2)
        vx, vy = px - j2x, py - j2y
        vl = math.hypot(vx, vy)
        if vl < 1e-6:
            return None
        px, py = tx - PEN * vx / vl, ty - PEN * vy / vl
    dx1, dx2 = px + DIST / 2, px - DIST / 2
    r1, r2 = math.hypot(dx1, py), math.hypot(dx2, py)
    for r in (r1, r2):
        if r > L1 + L2 or r < abs(L1 - L2) or r < 1e-6:
            return None
    t1 = math.atan2(py, dx1) + math.acos((L1 * L1 + r1 * r1 - L2 * L2) / (2 * L1 * r1))
    t2 = math.atan2(py, dx2) - math.acos((L1 * L1 + r2 * r2 - L2 * L2) / (2 * L1 * r2))
    j1 = (-DIST / 2 + L1 * math.cos(t1), L1 * math.sin(t1))
    j2 = (DIST / 2 + L1 * math.cos(t2), L1 * math.sin(t2))
    return t1, t2, j1, j2, (px, py)


def ok(tx, ty):
    s = ik(tx, ty)
    if not s:
        return False
    t1, t2, j1, j2, p = s
    a = (j1[0] - p[0], j1[1] - p[1])
    b = (j2[0] - p[0], j2[1] - p[1])
    c = (a[0] * b[0] + a[1] * b[1]) / (math.hypot(*a) * math.hypot(*b))
    elbow = math.degrees(math.acos(max(-1, min(1, c))))
    if not MIN_ELBOW <= elbow <= MAX_ELBOW:
        return False
    d1 = math.degrees(t1) % 360
    d2 = math.degrees(t2)
    d2 = (d2 + 180) % 360 - 180
    # 左臂朝左前、右臂朝右前（elbows out）
    if not (180 - CRANK_MAX <= d2 <= 180 - CRANK_MIN):
        return False
    if not (CRANK_MIN <= d1 <= CRANK_MAX):
        return False
    return j1[0] < j2[0]


def main():
    xs = [x * STEP for x in range(-130, 131)]
    ys = [y * STEP for y in range(0, 131)]
    grid = [[ok(x, y) for x in xs] for y in ys]
    n = sum(map(sum, grid))
    # 最大内接矩形（直方图法）
    best = (0, 0, 0, 0, 0)
    h = [0] * len(xs)
    for yi, row in enumerate(grid):
        h = [h[i] + 1 if row[i] else 0 for i in range(len(xs))]
        stack = []
        for i, hv in enumerate(h + [0]):
            start = i
            while stack and stack[-1][1] >= hv:
                s, sh = stack.pop()
                area = sh * (i - s)
                if area > best[0]:
                    best = (area, s, i - 1, yi - sh + 1, yi)
                start = s
            stack.append((start, hv))
    _, x0, x1, y0, y1 = best
    rect = {"x_min": xs[x0], "x_max": xs[x1], "y_min": ys[y0], "y_max": ys[y1]}
    rect["宽"] = rect["x_max"] - rect["x_min"]
    rect["深"] = rect["y_max"] - rect["y_min"]
    reach_y = [ys[i] for i, r in enumerate(grid) if any(r)]
    reach_x = [xs[i] for r in grid for i, v in enumerate(r) if v]
    out = {
        "参数": {"L1": L1, "L2": L2, "DIST": DIST, "PEN": PEN, "夹角限制": [MIN_ELBOW, MAX_ELBOW]},
        "可达面积_cm2": round(n * STEP * STEP / 100, 1),
        "可达范围": {"x": [min(reach_x), max(reach_x)], "y": [min(reach_y), max(reach_y)]},
        "最大矩形": rect,
        "outline": [[xs[i], ys[yi]] for yi, r in enumerate(grid) for i, v in enumerate(r)
                    if v and (i == 0 or not r[i - 1] or i == len(r) - 1 or not r[i + 1]
                              or yi == 0 or not grid[yi - 1][i] or yi == len(grid) - 1 or not grid[yi + 1][i])],
    }
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assembly", "workspace.json")
    with open(path, "w") as f:
        json.dump(out, f, ensure_ascii=False)
    print({k: v for k, v in out.items() if k != "outline"})
    for yi in range(len(ys) - 1, -1, -6):
        print("%4d " % ys[yi] + "".join("#" if grid[yi][i] else "." for i in range(0, len(xs), 4)))


if __name__ == "__main__":
    main()
