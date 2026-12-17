"""单参数仿真入口：运行指定迁移率参数的仿真。"""
import argparse
from tcad.simulator import simulate


def main():
    parser = argparse.ArgumentParser(description="指定 mumax_As 进行一次仿真")
    parser.add_argument("mu", type=float)
    parser.add_argument("--batch", action="store_true")
    args = parser.parse_args()
    rows = simulate(mu=args.mu, batch=args.batch)
    print("最后一个数据点 [Vg, Id]:", rows[-1])


if __name__ == "__main__":
    main()
