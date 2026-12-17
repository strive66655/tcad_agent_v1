"""导入已有目标曲线，或生成新的合成目标曲线（默认不覆盖）。"""
import argparse
import json
from pathlib import Path

from config import TARGET_FILE, TARGET_GENERATION_DIR, VG_START, VG_END
from tcad.loss import read_iv_csv, validate_iv
from tcad.data_io import write_iv_csv


def main():
    parser = argparse.ArgumentParser(description="准备目标 I-V 数据")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--from-csv", help="已有清洗后的 Vg,Id 文件")
    group.add_argument("--mu", type=float, help="用指定参数生成合成目标")
    parser.add_argument("--batch", action="store_true")
    parser.add_argument("--replace", action="store_true",
                        help="明确允许替换已存在的目标数据")
    args = parser.parse_args()

    if TARGET_FILE.exists() and not args.replace:
        parser.error("目标已存在，未覆盖。仅在确实需要更换目标时使用 --replace")

    if args.from_csv:
        rows = read_iv_csv(args.from_csv)
        metadata = {"source": "existing_csv", "file": str(Path(args.from_csv).resolve())}
    else:
        from tcad.simulator import simulate
        rows = validate_iv(simulate(args.mu, output_dir=TARGET_GENERATION_DIR,
                                    batch=args.batch))
        metadata = {"source": "synthetic_sentaurus", "generation_mu": args.mu}

    if abs(rows[0][0] - VG_START) > 1e-6 or abs(rows[-1][0] - VG_END) > 1e-6:
        raise ValueError("目标数据的栅压范围与本工程设置不匹配")
    write_iv_csv(rows, TARGET_FILE)
    TARGET_FILE.with_suffix(".json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("目标数据已保存:", TARGET_FILE)


if __name__ == "__main__":
    main()
