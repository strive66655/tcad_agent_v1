"""通用 I-V CSV 清洗与数据保存。"""
import csv
import math
from pathlib import Path

from config import VG_END


def write_iv_csv(rows, output_file):
    """保存统一格式 Vg,Id。"""
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Vg", "Id"])
        writer.writerows(rows)


def clean_iv_csv(raw_file, output_file, expected_vg_end=VG_END):
    """清洗 SVisual 原始 CSV；返回 [[Vg, Id], ...]。"""
    rows = []
    with open(raw_file, "r", newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        next(reader, None)
        for line_no, row in enumerate(reader, 2):
            if not row or all(not value.strip() for value in row):
                continue
            if len(row) != 2:
                raise ValueError(f"第 {line_no} 行数据格式异常: {row}")
            vg, current = map(float, row)
            if not math.isfinite(vg) or not math.isfinite(current):
                raise ValueError(f"第 {line_no} 行含非有限数值")
            rows.append([vg, current])

    if not rows:
        raise ValueError("未读取到有效仿真数据")
    if expected_vg_end is not None and abs(rows[-1][0] - expected_vg_end) > 1e-6:
        raise ValueError("仿真数据未完成预期的栅压扫描")
    write_iv_csv(rows, output_file)
    return rows
