"""自动校准程序入口。"""
import argparse
import csv
import json
import math
import sys
import uuid
from datetime import datetime
from pathlib import Path

from config import (TARGET_FILE, CALIBRATION_DIR, LOWER_MU, UPPER_MU,
                    INITIAL_MU, SEARCH_POINTS, SEARCH_ROUNDS)
from tcad.data_io import write_iv_csv
from tcad.loss import read_iv_csv
from tcad.optimizer import optimize_parameter
from tcad.visualization import generate_plots


def main():
    from tcad.simulator import simulate, check_connection

    parser = argparse.ArgumentParser(description="自动校准 mumax_As")
    parser.add_argument("--target", default=str(TARGET_FILE))
    parser.add_argument("--lower", type=float, default=LOWER_MU)
    parser.add_argument("--upper", type=float, default=UPPER_MU)
    parser.add_argument("--initial", type=float, default=INITIAL_MU)
    parser.add_argument("--points", type=int, default=SEARCH_POINTS)
    parser.add_argument("--rounds", type=int, default=SEARCH_ROUNDS)
    parser.add_argument("--manual-password", action="store_true",
                        help="允许每次 SSH/SCP 交互输入密码")
    args = parser.parse_args()

    if not all(math.isfinite(v) for v in (args.lower, args.upper, args.initial)):
        parser.error("参数范围必须为有限数值")
    if not 0 < args.lower < args.upper or not args.lower <= args.initial <= args.upper:
        parser.error("初值必须在正数搜索区间内")
    if args.points < 3 or args.rounds < 1:
        parser.error("points 至少为 3，rounds 至少为 1")

    target_rows = read_iv_csv(args.target)
    batch = not args.manual_password
    if batch:
        print("检查 SSH 免交互连接...", flush=True)
        try:
            check_connection(batch=True)
        except Exception as exc:
            raise SystemExit(
                "免交互连接失败。请先配置专用 SSH 密钥，"
                "或用 --manual-password 运行（需多次输入密码）。"
            ) from exc

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    result_dir = CALIBRATION_DIR / run_id
    result_dir.mkdir(parents=True)
    history_file = result_dir / "history.csv"

    # 每次仿真完成立即写入历史，出错后仍可检查已完成的数据。
    with history_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["round", "mumax_As", "NRMSE"])
        f.flush()

        def record(round_no, mu, loss):
            writer.writerow([round_no, mu, loss])
            f.flush()
            print(f"mu={mu:.8g}, NRMSE={loss:.6g} ({loss:.4%})", flush=True)

        best, evaluated = optimize_parameter(
            lambda mu: simulate(mu, output_dir=result_dir / "simulations", batch=batch),
            target_rows,
            lower=args.lower, upper=args.upper, initial=args.initial,
            points=args.points, rounds=args.rounds, on_result=record
        )

    write_iv_csv(target_rows, result_dir / "target_iv.csv")
    write_iv_csv(evaluated[0]["rows"], result_dir / "initial_iv.csv")
    write_iv_csv(best["rows"], result_dir / "best_iv.csv")
    summary = {
        "parameter": "mumax_As",
        "best_value": best["mu"],
        "best_NRMSE": best["loss"],
        "initial_value": args.initial,
        "initial_NRMSE": evaluated[0]["loss"],
        "simulations": len(evaluated),
        "search_bounds": [args.lower, args.upper],
        "target_file": str(Path(args.target).resolve()),
    }
    (result_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("\n校准完成")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("结果目录:", result_dir)
    # 数值结果已经保存，绘图环境异常时可单独重绘。
    try:
        print("图片目录:", generate_plots(result_dir))
    except ImportError as exc:
        print(f"无法加载绘图依赖，请检查 Matplotlib（python -m pip install matplotlib）。{exc}",
              file=sys.stderr)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"绘图失败，校准数据已保留。{exc}", file=sys.stderr)


if __name__ == "__main__":
    main()
