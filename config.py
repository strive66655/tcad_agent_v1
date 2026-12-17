"""集中管理 Windows 工程位置、虚拟机连接和仿真条件。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

HOST = "192.168.111.134"
USERNAME = "tcad2017"
PROJECT_DIR = "/home/tcad2017/STDB/SimpleMOS_cli"
BIN_DIR = "/usr/synopsys/sentaurus/L_2016.03-SP2/bin"

# 这些与现有 pp25_des.cmd 保持一致。
VG_START = 0.0
VG_END = 2.5
VD = 0.05

TARGET_FILE = ROOT / "data" / "target" / "target_iv.csv"
REFERENCE_DIR = ROOT / "data" / "reference"
BASELINE_DIR = ROOT / "results" / "baseline"
PARAMETER_TEST_DIR = ROOT / "results" / "parameter_tests"
TARGET_GENERATION_DIR = ROOT / "results" / "target_generation"
CALIBRATION_DIR = ROOT / "results" / "calibration"

# 首个单参数校准的默认搜索设置；不是目标参数值。
INITIAL_MU = 1000.0
LOWER_MU = 900.0
UPPER_MU = 1500.0
SEARCH_POINTS = 6
SEARCH_ROUNDS = 3
