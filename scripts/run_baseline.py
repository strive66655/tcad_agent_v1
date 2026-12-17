"""基础仿真入口：默认物理参数下的基础仿真。"""
import argparse
from tcad.simulator import simulate


def main():
    parser = argparse.ArgumentParser(description="运行默认参数基准仿真")
    parser.add_argument("--batch", action="store_true")
    args = parser.parse_args()
    rows = simulate(mu=None, batch=args.batch)
    print("最后一个数据点 [Vg, Id]:", rows[-1])


if __name__ == "__main__":
    main()
