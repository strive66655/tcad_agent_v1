# TCAD Agent · MOSFET 参数自动校准

给定一条目标 Id–Vg 曲线，程序从 Windows 通过 SSH 调用 Linux 虚拟机中的 Sentaurus，逐轮缩小搜索范围，找出使曲线误差（NRMSE）最小的硅迁移率参数 `mumax_As`。

**校准示例**　用 `mumax_As = 1200` 生成合成目标后，从初值 `1000` 开始搜索。经过 3 轮、15 次仿真，最优值为 `1197.6`，NRMSE 从 `4.4429%` 降至 `0.0495%`。

## 运行环境

- Windows 端需要 Python 3.8+ 和 OpenSSH（`ssh`、`scp`）。用 `python -m pip install matplotlib` 安装绘图依赖，未安装时仍会保存校准数据。
- Linux 虚拟机需要可运行的 Sentaurus（`sdevice`、`svisual`）。工程目录中需有 `n9_fps.tdr`、`pp25_des.cmd` 和 `export_iv.tcl`。
- 在 [config.py](config.py) 中核对虚拟机地址、用户名、工程目录和 Sentaurus 路径。当前配置对应 Vd = 0.05 V、Vg = 0～2.5 V，实际偏置由虚拟机中的 `pp25_des.cmd` 决定。

## 快速开始

在项目根目录打开 PowerShell，执行以下命令。

### 1. 检查环境

```powershell
python -m unittest discover -s tests -v
python -m scripts.check_ssh
```

第一条命令在本地运行测试，第二条检查 SSH 免交互登录。若需输入密码，检查连接和运行校准时都可加 `--manual-password`。

### 2. 准备目标曲线

已有 `data/target/target_iv.csv` 时跳过此步。否则任选一种方式，程序默认不会覆盖已有目标。

```powershell
# 方式一：用 Sentaurus 生成合成目标
python -m scripts.prepare_target --mu 1200

# 方式二：导入已有曲线，将路径换成自己的 CSV 文件
python -m scripts.prepare_target --from-csv .\my_iv.csv
```

导入文件需包含 `Vg,Id` 表头。栅压须严格递增，起止值与配置一致，电流单位和测试条件应与仿真一致。

### 3. 运行校准

```powershell
python -m scripts.run_calibration
```

默认从 `1000` 开始，在 `900～1500` 范围内搜索 3 轮，每轮取 6 个网格点，重复参数复用已有结果。可通过 `--initial`、`--lower`、`--upper`、`--rounds` 和 `--points` 调整。

## 查看结果

每次校准会在 `results/calibration/<运行ID>/` 下生成独立目录。先看 `summary.json` 中的 `best_value` 和 `best_NRMSE`，误差越小表示曲线越接近目标。

| 文件或目录 | 内容 |
| --- | --- |
| `summary.json` | 初值、最优参数、对应误差和仿真次数 |
| `history.csv` | 每次评估的轮次、参数和 NRMSE |
| `target_iv.csv`、`initial_iv.csv`、`best_iv.csv` | 当次目标、初始和最优曲线 |
| `plots/` | 自动生成的四张 PNG 图 |
| `simulations/` | 每次仿真的原始数据、清洗后曲线和运行状态 |

`data/` 和 `results/` 默认不纳入 Git 版本管理。新克隆的项目需先准备目标曲线。

### 可视化

- `iv_comparison.png` 和 `iv_comparison_log.png` 对比 Target、Initial 和 Best。前者显示原始电流的正负，后者用对数轴显示电流绝对值，零值处留空。
- `error_convergence.png` 显示每次仿真的 NRMSE 和历史最低误差。
- `parameter_history.png` 显示每次仿真的 `mumax_As`，并标记初值和最优值。

已有结果可离线重绘，将下方目录替换为实际运行目录。旧版结果需保留原目标文件和 `simulations/`。

```powershell
python -m tcad.visualization results/calibration/20261217_170423_95ed21
```

## 常用命令

| 用途 | 命令 |
| --- | --- |
| 使用默认物理参数运行基线仿真 | `python -m scripts.run_baseline` |
| 指定参数运行一次仿真 | `python -m scripts.run_parameter 1000` |
| 离线计算已有曲线与目标的误差 | `python -m scripts.compare_iv .\my_iv.csv` |

仿真、数据清洗、误差计算和搜索算法位于 [tcad/](tcad/)，命令行入口位于 [scripts/](scripts/)。[remote_templates/](remote_templates/) 仅存放远程脚本和参数示例。每次仿真使用独立的工程副本，原始工程文件保持不变。
