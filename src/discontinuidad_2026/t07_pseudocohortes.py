"""T7 — Pseudo-cohortes de nacimiento: las mismas cohortes no ganan títulos después de los 35 (descarta H1).

Cohortes: año de nacimiento aproximado = ANIO − P6040, entre 1966 y 1986 (config.DANE_COHORTES), es decir,
personas con 35–60 años en todos los años 2022–2026; 7 bandas de 3 años. Celdas: banda × dominio
(23 ciudades = CLASE == 1 y AREA ∈ 23 ciudades; resto urbano; rural = CLASE == 2) y banda sola (nacional).
Periodo: ene.–sep. de cada año (los 9 meses agrupados; 2026 solo llega a septiembre).
Resultados por celda c y año t (% ponderado con FEX_C18 y sin ponderar):
  - tit_univ: título universitario o de posgrado, P3043 ∈ 7–10 (sin P3043 = sin título);
  - sup_p3042: nivel universitario o más, P3042 ∈ 10–13;
  - hs: hasta bachillerato, P3042 ∈ 1–6.
Denominador: personas con P3042 informado.
Modelo: s_ct = α_c + θ·(t − 2022) + β·I(t = 2026) + e_ct; ponderado por la población de la celda en 2022
(promedio mensual), EE agrupados por cohorte. β es el salto de 2026 sobre la tendencia de la propia cohorte.
Comparación con src/07 (test 2a): misma regresión para % hasta bachillerato con cohortes nacidas en
1957–1992 (bandas de 3 años × dominio, sin la dimensión de sexo ni las fusiones de src/07).

Predicciones:
  H1 (cambio real / reemplazo de cohortes): dentro de una cohorte fija de 35+ años, el % con título casi
      no se mueve (θ ≈ 0, a lo sumo levemente positivo) y no hay salto en 2026 (β ≈ 0). El reemplazo
      de cohortes queda fuera por construcción: las cohortes son las mismas todos los años.
  H2 (registro) y H3 (muestra): β > 0 en tit_univ y sup_p3042, β < 0 en hs, concentrado en 23 ciudades.
  (T11 distingue H2 de H3: con registro, P3042 sube sin títulos ni semestres.)

Salidas: t07_pseudocohortes_panel.csv (celda × año), t07_pseudocohortes_reg.csv (β y θ),
figura t07_pseudocohortes.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DANE_COHORTES  # noqa: E402
from src.discontinuidad_2026.base import (AZUL, AZUL_CLARO, AZUL_OSCURO, FIG, cargar_adultos, estilo,  # noqa: E402
                                          guardar)

ANIOS = [2022, 2023, 2024, 2025, 2026]
VARS = {"tit_univ": "% con título universitario o posgrado (P3043 7–10)",
        "sup_p3042": "% con nivel universitario o más (P3042 10–13)",
        "hs": "% con hasta bachillerato (P3042 1–6)"}


def panel(d: pd.DataFrame, celda: list[str], vars_: list[str]) -> pd.DataFrame:
    g = d.groupby(celda + ["ANIO"])
    out = g.agg(n=("FEX_C18", "size"), pob=("FEX_C18", "sum"))
    for v in vars_:
        out[f"{v}_pond"] = 100 * (d[v] * d.FEX_C18).groupby([d[c] for c in celda + ["ANIO"]]).sum() / out.pob
        out[f"{v}_sin_pond"] = 100 * g[v].mean()
    out["pob"] = out.pob / 9
    out = out.reset_index()
    out["cohorte"] = out[celda].astype(str).agg("|".join, axis=1)
    out["t"] = out.ANIO - 2022
    out["d2026"] = (out.ANIO == 2026).astype(float)
    out = out.merge(out[out.ANIO == 2022][["cohorte", "pob"]].rename(columns={"pob": "pob_2022"}), on="cohorte")
    return out


def regresion(p: pd.DataFrame, y: str, pond: bool) -> dict:
    p = p.dropna(subset=[y])
    f = f"{y} ~ t + d2026 + C(cohorte)"
    kw = {"cov_type": "cluster", "cov_kwds": {"groups": pd.factorize(p.cohorte)[0]}}
    r = (smf.wls(f, p, weights=p.pob_2022) if pond else smf.ols(f, p)).fit(**kw)
    medias = {a: (np.average(p[p.ANIO == a][y], weights=p[p.ANIO == a].pob_2022) if pond else p[p.ANIO == a][y].mean())
              for a in ANIOS}
    return {"theta_pp_anio": r.params["t"], "theta_p": r.pvalues["t"], "beta_2026_pp": r.params["d2026"],
            "beta_se": r.bse["d2026"], "beta_p": r.pvalues["d2026"], "n_celdas": p.cohorte.nunique(), "n_obs": int(r.nobs),
            "n_min_celda_anio": int(p.n.min()), **{f"media_{a}": medias[a] for a in ANIOS},
            "dif_2026_2025": medias[2026] - medias[2025], "dif_prom_anual_22_25": (medias[2025] - medias[2022]) / 3}


def main() -> None:
    lo, hi, paso = DANE_COHORTES
    d = cargar_adultos(["P3042", "P3043"], edad=None)
    d = d[(d.MESN <= 9) & d.P3042.notna()].copy()
    d["nac"] = d.ANIO - d.P6040
    d["tit_univ"] = d.P3043.isin([7, 8, 9, 10]).astype(float)
    d["sup_p3042"] = d.P3042.between(10, 13).astype(float)
    d["hs"] = d.P3042.between(1, 6).astype(float)

    c = d[d.nac.between(lo, hi)].copy()
    c["banda"] = (lo + (c.nac - lo) // paso * paso).astype(int).astype(str) + "–" + \
                 (lo + (c.nac - lo) // paso * paso + paso - 1).astype(int).astype(str)
    paneles = {"banda × dominio": panel(c, ["banda", "dom"], list(VARS)),
               "banda (nacional)": panel(c, ["banda"], list(VARS))}
    filas = []
    for nombre, p in paneles.items():
        subconj = {"todas": p}
        if "dom" in p:
            subconj.update({f"solo {x}": p[p.dom == x] for x in ("23 ciudades", "resto urbano", "rural")})
        for sc, ps in subconj.items():
            for v in VARS:
                for pond in (True, False):
                    y = f"{v}_{'pond' if pond else 'sin_pond'}"
                    filas.append({"especificacion": "F2 1966–1986", "celdas": nombre, "subconjunto": sc, "variable": v,
                                  "ponderado": pond, **regresion(ps, y, pond)})

    # Especificación de src/07 (test 2a, adultos 30–65 en 2022): nacidos 1957–1992, % hasta bachillerato
    c7 = d[d.nac.between(1957, 1992)].copy()
    b = 1957 + (c7.nac - 1957) // 3 * 3
    c7["banda"] = b.astype(int).astype(str) + "–" + (b + 2).astype(int).astype(str)
    p7 = panel(c7, ["banda", "dom"], ["hs"])
    for pond in (True, False):
        filas.append({"especificacion": "como src/07 (1957–1992)", "celdas": "banda × dominio", "subconjunto": "todas",
                      "variable": "hs", "ponderado": pond, **regresion(p7, f"hs_{'pond' if pond else 'sin_pond'}", pond)})
    R = pd.DataFrame(filas)
    guardar(pd.concat({k: v for k, v in paneles.items()}, names=["celdas"]).reset_index(level=0), "t07_pseudocohortes_panel.csv")
    guardar(R, "t07_pseudocohortes_reg.csv")
    with pd.option_context("display.width", 250, "display.max_rows", 200):
        print(R[["especificacion", "celdas", "subconjunto", "variable", "ponderado", "theta_pp_anio", "beta_2026_pp", "beta_p",
                 "n_celdas", "n_min_celda_anio", "media_2025", "media_2026"]].round(3).to_string(index=False))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    p = paneles["banda × dominio"]
    fig, axs = plt.subplots(1, 3, figsize=(10, 3.4), sharey=False)
    for ax, dom, col in zip(axs, ("23 ciudades", "resto urbano", "rural"), (AZUL_OSCURO, AZUL, AZUL_CLARO)):
        for coh, x in p[p.dom == dom].groupby("banda"):
            ax.plot(x.ANIO, x.tit_univ_pond, color=col, lw=1, marker="o", ms=2.5)
            ax.annotate(coh, (2026.05, x.tit_univ_pond.iloc[-1]), fontsize=5)
        ax.set_xticks(ANIOS)
        estilo(ax, dom, "% con título universitario o posgrado")
    fig.suptitle("Mismas cohortes de nacimiento (1966–1986), ene.–sep. de cada año", fontsize=9, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(FIG / "t07_pseudocohortes.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
