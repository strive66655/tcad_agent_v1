"""比较已有仿真曲线和目标曲线，不再调用虚拟机。"""
import argparse
from config import TARGET_FILE
from tcad.loss import calculate_loss, read_iv_csv


def main():
    parser = argparse.ArgumentParser(description="计算两条 I-V 曲线的 NRMSE")
    parser.add_argument("sim_csv")
    parser.add_argument("--target", default=str(TARGET_FILE))
    args = parser.parse_args()
    loss = calculate_loss(read_iv_csv(args.sim_csv), read_iv_csv(args.target))
    print(f"NRMSE = {loss:.8g} ({loss:.4%})")


if __name__ == "__main__":
    main()
