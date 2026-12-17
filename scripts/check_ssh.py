"""SSH 连通性检查；默认测试免交互连接。"""
import argparse
from tcad.simulator import check_connection


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manual-password", action="store_true")
    args = parser.parse_args()
    check_connection(batch=not args.manual_password)


if __name__ == "__main__":
    main()
