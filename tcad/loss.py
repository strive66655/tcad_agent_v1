"""I-V 数据读取、插值对齐与归一化误差。"""
import csv
import math
from bisect import bisect_right


def validate_iv(rows):
    """检查有限数值、至少两个采样点、严格递增的 Vg。"""
    values = [(float(vg), float(current)) for vg, current in rows]
    if len(values) < 2:
        raise ValueError("I-V 曲线至少需要两个有效数据点")
    if any(not math.isfinite(x) or not math.isfinite(y) for x, y in values):
        raise ValueError("I-V 曲线含 NaN 或 Inf")
    if any(values[i][0] <= values[i - 1][0] for i in range(1, len(values))):
        raise ValueError("Vg 必须严格递增，不能存在重复或倒序采样点")
    return values


def read_iv_csv(file_path):
    """读取清洗后的 Vg,Id CSV 文件。"""
    with open(file_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or not {"Vg", "Id"}.issubset(reader.fieldnames):
            raise ValueError(f"{file_path} 缺少 Vg,Id 表头")
        rows = [(row["Vg"], row["Id"]) for row in reader]
    return validate_iv(rows)


def align_iv(sim_rows, target_rows):
    """把仿真 Id 线性插值到目标 Vg；禁止在仿真范围之外外推。"""
    sim = validate_iv(sim_rows)
    target = validate_iv(target_rows)
    sim_vg = [row[0] for row in sim]
    sim_id = [row[1] for row in sim]
    aligned = []
    tol = 1e-6
    for vg, _ in target:
        if vg < sim_vg[0] - tol or vg > sim_vg[-1] + tol:
            raise ValueError("仿真曲线没有覆盖目标栅压范围")
        # 容许端点浮点舍入误差。
        if vg <= sim_vg[0]:
            aligned.append(sim_id[0])
        elif vg >= sim_vg[-1]:
            aligned.append(sim_id[-1])
        else:
            j = bisect_right(sim_vg, vg)
            fraction = (vg - sim_vg[j - 1]) / (sim_vg[j] - sim_vg[j - 1])
            aligned.append(sim_id[j - 1] + fraction * (sim_id[j] - sim_id[j - 1]))
    return aligned


def calculate_loss(sim_rows, target_rows):
    """返回 NRMSE，无量纲。例如 0.02 表示 2%。"""
    target = validate_iv(target_rows)
    aligned = align_iv(sim_rows, target)
    reference = [current for _, current in target]
    scale = max(abs(x) for x in reference)
    if scale == 0:
        raise ValueError("目标电流全部为零，无法作此归一化")
    return math.sqrt(
        sum(((sim - ref) / scale) ** 2
            for sim, ref in zip(aligned, reference)) / len(reference)
    )


