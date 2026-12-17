"""单参数粗到细搜索；不依赖 SSH，可独立测试。"""
import math
from tcad.loss import calculate_loss


def optimize_parameter(simulate_func, target_rows, lower=900, upper=1500,
                       initial=1000, points=6, rounds=3, on_result=None):
    """给定仿真函数和目标曲线，搜索最优 mumax_As。"""
    if not all(math.isfinite(v) for v in (lower, upper, initial)):
        raise ValueError("参数范围必须为有限数值")
    if not 0 < lower < upper or not lower <= initial <= upper:
        raise ValueError("需要 0 < lower < upper 且 initial 在范围内")
    if points < 3 or rounds < 1:
        raise ValueError("points 至少为 3，rounds 至少为 1")

    evaluated = {}

    def evaluate(mu, round_no):
        # 对重复候选值复用本次校准的计算，避免重复仿真。
        mu = round(float(mu), 8)
        if mu not in evaluated:
            rows = simulate_func(mu)
            loss = calculate_loss(rows, target_rows)
            evaluated[mu] = {"mu": mu, "loss": loss, "rows": rows}
            if on_result is not None:
                on_result(round_no, mu, loss)
        return evaluated[mu]

    evaluate(initial, 0)
    lo, hi = lower, upper
    for round_no in range(1, rounds + 1):
        print(f"\n第 {round_no} 轮：搜索 [{lo:.6g}, {hi:.6g}]", flush=True)
        candidates = [lo + (hi - lo) * k / (points - 1) for k in range(points)]
        for mu in candidates:
            evaluate(mu, round_no)

        best = min(evaluated.values(), key=lambda r: r["loss"])
        sampled = sorted(mu for mu in evaluated if lo - 1e-7 <= mu <= hi + 1e-7)
        index = sampled.index(best["mu"])
        left = sampled[max(0, index - 1)]
        right = sampled[min(len(sampled) - 1, index + 1)]
        print(f"当前最优：mu={best['mu']:.8g}, NRMSE={best['loss']:.4%}",
              flush=True)
        if best["loss"] == 0 or right - left < 1e-7:
            break
        lo, hi = left, right

    best = min(evaluated.values(), key=lambda r: r["loss"])
    return best, list(evaluated.values())
