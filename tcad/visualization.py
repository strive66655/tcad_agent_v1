"""从已完成的校准目录生成四张 PNG 图，无需 SSH 或图形界面。"""
import argparse
import csv
from itertools import accumulate
import json
import math
from pathlib import Path

from tcad.loss import calculate_loss, read_iv_csv


NAVY = "#162e46"
ORANGE = "#cc580e"
TEAL = "#00857c"
BLUE = "#3666aa"


def _initial_curve(run, mu):
    # 兼容未单独保存 initial_iv.csv 的历史校准目录。
    snapshot = run / "initial_iv.csv"
    if snapshot.is_file():
        return read_iv_csv(snapshot)
    for path in (run / "simulations").glob("*/metadata.json"):
        meta = json.loads(path.read_text(encoding="utf-8"))
        if meta.get("status") == "completed" and meta.get("mumax_As") == mu:
            return read_iv_csv(path.parent / "iv.csv")
    raise FileNotFoundError(f"未找到初始仿真曲线，mumax_As = {mu}")


def _axes(title, xlabel, ylabel):
    from matplotlib.figure import Figure

    fig = Figure(figsize=(8, 5))
    ax = fig.subplots()
    fig.subplots_adjust(left=0.115, right=0.96, bottom=0.15, top=0.76)
    fig.text(0.11, 0.9, title, fontsize=17, weight="bold", color=NAVY)
    ax.set_xlabel(xlabel, fontsize=11, labelpad=8)
    ax.set_ylabel(ylabel, fontsize=11, labelpad=8)
    ax.set_axisbelow(True)
    ax.grid(color="#dee6ee", linewidth=0.8)
    ax.tick_params(length=0, pad=6, colors=NAVY)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("bottom", "left"):
        ax.spines[side].set_color("#99adbf")
    return ax


def _save(ax, path):
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.03), borderaxespad=0,
              ncol=3, handlelength=2.7, frameon=False)
    ax.figure.savefig(path, dpi=180, facecolor="white")


def _plot_iv(output, target, initial, best, initial_mu, best_mu, log):
    title = "Id–Vg comparison" + ("  ·  Log scale" if log else "")
    ax = _axes(title, "Gate voltage  Vg (V)",
               "Drain current  |Id| (A)" if log else "Drain current  Id (µA)")
    if log:
        ax.set_yscale("log")

    def values(rows):
        vg, current = zip(*rows)
        # 对数轴上让零电流处断线，避免人为引入电流下限。
        if log:
            return vg, [abs(i) if i else math.nan for i in current]
        return vg, [i * 1e6 for i in current]

    ax.plot(*values(target), "o", color=NAVY, mfc="none", mew=1.3, ms=6.5,
            zorder=4, label="Target")
    ax.plot(*values(initial), "--", color=ORANGE, lw=1.3 if log else 2.3, zorder=3,
            label=f"Initial  ·  {initial_mu:.8g}")
    ax.plot(*values(best), color=TEAL, lw=1.3 if log else 1.9, label=f"Best  ·  {best_mu:.8g}")
    _save(ax, output / ("iv_comparison_log.png" if log else "iv_comparison.png"))


def _plot_history(output, parameters, losses):
    from matplotlib.ticker import MaxNLocator

    steps = range(1, len(losses) + 1)
    best = losses.index(min(losses))

    def history_axes(title, ylabel):
        ax = _axes(title, "Simulation number", ylabel)
        if len(steps) <= 20:
            ax.set_xticks(steps)
        else:
            ax.xaxis.set_major_locator(MaxNLocator(nbins=12, integer=True))
        ax.set_xlim(0.65, len(steps) + 0.35)
        return ax

    ax = history_axes("Error convergence", "NRMSE (%)")
    percent = [v * 100 for v in losses]
    ax.plot(steps, percent, "o--", color=BLUE, lw=1.4, ms=5, label="Simulation")
    ax.step(steps, list(accumulate(percent, min)), where="post", color=TEAL,
            lw=2.2, label=f"Best so far  ·  final {losses[best]:.4%}")
    ax.set_ylim(bottom=0)
    _save(ax, output / "error_convergence.png")

    ax = history_axes("Parameter search", "mumax_As")
    ax.plot(steps, parameters, "o-", color=BLUE, lw=1.6, ms=5, label="Simulation")
    ax.plot(1, parameters[0], "s", ms=8, color=ORANGE,
            label=f"Initial  ·  {parameters[0]:.8g}")
    ax.plot(best + 1, parameters[best], "o", ms=12, mfc="none", mew=2,
            color=TEAL, label=f"Best  ·  {parameters[best]:.8g}")
    _save(ax, output / "parameter_history.png")


def generate_plots(result_dir):
    """读取校准记录，按实际仿真顺序作图，返回图片目录。"""
    run = Path(result_dir)
    with (run / "history.csv").open(encoding="utf-8-sig", newline="") as f:
        history = list(csv.DictReader(f))
    if not history:
        raise ValueError("校准历史为空")
    parameters = [float(row["mumax_As"]) for row in history]
    losses = [float(row["NRMSE"]) for row in history]
    best_index = losses.index(min(losses))

    target_path = run / "target_iv.csv"
    if not target_path.is_file():
        summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        target_path = Path(summary["target_file"])
    target = read_iv_csv(target_path)
    initial = _initial_curve(run, parameters[0])
    best = read_iv_csv(run / "best_iv.csv")
    for rows, index in ((initial, 0), (best, best_index)):
        if not math.isclose(calculate_loss(rows, target), losses[index], abs_tol=1e-12):
            raise ValueError("曲线与 history.csv 中的误差不符，请核对本次校准的目标文件")

    output = run / "plots"
    output.mkdir(exist_ok=True)
    for log in (False, True):
        _plot_iv(output, target, initial, best, parameters[0], parameters[best_index], log)
    _plot_history(output, parameters, losses)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_dir", type=Path, help="包含 history.csv 的校准结果目录")
    print("图片目录:", generate_plots(parser.parse_args().result_dir))
