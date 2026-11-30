import math

import numpy as np
import pandas as pd
from scipy import stats


def newey_west_lag(n):
    return max(1, int(math.floor(4 * (n / 100) ** (2 / 9))))


def long_run_variance(d, lag):
    d = np.asarray(d, dtype=float)
    centered = d - d.mean()
    n = len(d)
    variance = centered @ centered / n
    for k in range(1, lag + 1):
        gamma = centered[k:] @ centered[:-k] / n
        variance += 2 * (1 - k / (lag + 1)) * gamma
    return variance


def diebold_mariano(loss_model, loss_baseline, horizon=1, lag=None, small_sample=True):
    d = np.asarray(loss_model, dtype=float) - np.asarray(loss_baseline, dtype=float)
    n = len(d)
    lag = newey_west_lag(n) if lag is None else lag
    variance = max(long_run_variance(d, lag), 1e-12)
    statistic = d.mean() / math.sqrt(variance / n)
    if small_sample:
        statistic *= math.sqrt((n + 1 - 2 * horizon + horizon * (horizon - 1) / n) / n)
        p_value = 2 * stats.t.sf(abs(statistic), df=n - 1)
    else:
        p_value = 2 * stats.norm.sf(abs(statistic))
    return {"mean_loss_difference": float(d.mean()), "statistic": float(statistic), "p_value": float(p_value),
            "n": n, "lag": lag, "small_sample": small_sample}


def per_round_losses(frame, actual, model, baseline, round_column="round_id"):
    losses = pd.DataFrame({
        round_column: frame[round_column].to_numpy(),
        "model": (np.asarray(actual) - np.asarray(model)) ** 2,
        "baseline": (np.asarray(actual) - np.asarray(baseline)) ** 2,
    })
    return losses.groupby(round_column)[["model", "baseline"]].mean().sort_index()


def round_bootstrap(per_round, reps=10000, seed=42, level=0.95):
    rng = np.random.default_rng(seed)
    difference = (per_round.model - per_round.baseline).to_numpy()
    n = len(difference)
    draws = difference[rng.integers(0, n, size=(reps, n))].mean(axis=1)
    tail = (1 - level) / 2
    low, high = np.quantile(draws, [tail, 1 - tail])
    p_value = min(1.0, 2 * min((draws <= 0).mean(), (draws >= 0).mean()))
    return {"model_mse": float(per_round.model.mean()), "baseline_mse": float(per_round.baseline.mean()),
            "difference": float(difference.mean()), "ci_low": float(low), "ci_high": float(high),
            "p_value": float(p_value), "reps": reps, "rounds": n}
