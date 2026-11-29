"""Estadística ponderada, EE por conglomerados y TWFE de celdas."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm


def wmean(y, w):
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    return float(np.sum(w * y) / np.sum(w))


def wquantile(x, w, q=0.5):
    x = np.asarray(x, float)
    w = np.asarray(w, float)
    o = np.argsort(x)
    x, w = x[o], w[o]
    cw = np.cumsum(w)
    return float(x[np.searchsorted(cw, q * cw[-1])])


def se_ratio_cluster(y, w, cl):
    """EE por linealización de la media ponderada (razón) con conglomerados `cl`."""
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    m = np.sum(w * y) / np.sum(w)
    z = w * (y - m) / np.sum(w)
    s = pd.Series(z).groupby(np.asarray(cl)).sum().to_numpy()
    g = len(s)
    return float(np.sqrt(g / (g - 1) * np.sum(s**2)))


def se_total_cluster(y, w, cl, k=1.0):
    """EE de un total ponderado sum(w*y)/k con conglomerados (estimador con reemplazo)."""
    t = pd.Series(np.asarray(w, float) * np.asarray(y, float) / k).groupby(np.asarray(cl)).sum().to_numpy()
    g = len(t)
    return float(np.sqrt(g / (g - 1) * np.sum((t - t.mean()) ** 2)))


def twfe(pan: pd.DataFrame, y: str, eventos: bool = False):
    p = pan.dropna(subset=[y]).copy()
    X = pd.get_dummies(p.celda, prefix="c", drop_first=True, dtype=float)
    X = X.join(pd.get_dummies(p.q, prefix="t", drop_first=True, dtype=float))
    if eventos:
        qs = sorted(p.q.unique())
        for q in qs:
            if q == "2025Q4":
                continue
            X[f"B_{q}"] = p.bite * (p.q == q)
            X[f"L_{q}"] = p.leyexp * (p.q == q)
    else:
        X["bite_post"] = p.bite * p.post
        X["ley_post"] = p.leyexp * p.post
    X = sm.add_constant(X)
    r = sm.WLS(p[y], X, weights=p.pet25).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(p.celda)[0]})
    return r
