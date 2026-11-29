"""Utilidades comunes de las pruebas t01…t16 (paquete DANE, discontinuidad de la GEIH en 2026-01).

Hipótesis que contrastan las pruebas:
  H0  error nuestro (lectura, empalme, definiciones);
  H1  cambio real de la población (tendencia o estacionalidad);
  H2  cambio de registro (formulario, recolección, codificación);
  H3  cambio de muestra (los hogares encuestados en las 23 ciudades son otros).

Convenciones:
- "23 ciudades" = CLASE == 1 y AREA ∈ config.CIUDADES23; "rural" = CLASE == 2; el resto es "resto urbano".
- Población: personas de 35–60 años (config.DANE_EDAD), que ya terminaron su formación.
- Las series mensuales son proporciones ponderadas con FEX_C18 (o sin ponderar), en %.
- Escalón: y_t = a + b·t + d·I(t ≥ 2026-01), MCO, en cada ventana de config.DANE_VENTANAS.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config  # noqa: E402
from config import CIUDADES23, DANE_EDAD, DANE_QUIEBRE, DANE_SUPWALD_MIN_TRAMO, DANE_VENTANAS  # noqa: E402
from src.comun.cargar_microdatos import cargar  # noqa: E402

RES = config.RES_DANE
for _f in (sys.stdout, sys.stderr):  # la consola de Windows usa cp1252
    _f.reconfigure(encoding="utf-8", errors="replace")
FIG = RES / "figuras"
FIG.mkdir(parents=True, exist_ok=True)

DOMINIOS = ["23 ciudades", "resto urbano", "rural"]


# --------------------------------------------------------------------------- datos
def dominio(d: pd.DataFrame) -> np.ndarray:
    """23 ciudades = CLASE == 1 y AREA ∈ 23 ciudades; rural = CLASE == 2; resto urbano = lo demás."""
    return np.where(d.CLASE == 2, "rural",
                    np.where((d.CLASE == 1) & d.AREA.isin(CIUDADES23), "23 ciudades", "resto urbano"))


def cargar_adultos(cols: list[str], desde: str = config.DESDE, hasta: str = config.HASTA,
                   edad: tuple[int, int] | None = DANE_EDAD) -> pd.DataFrame:
    base = ["YM", "ANIO", "MESN", "FEX_C18", "P6040", "CLASE", "AREA"]
    d = cargar(desde, hasta, list(dict.fromkeys(base + cols)))
    if edad is not None:
        d = d[d.P6040.between(*edad)].copy()
    d["dom"] = dominio(d)
    return d


def guardar(df: pd.DataFrame, nombre: str, index: bool = False) -> Path:
    p = RES / nombre
    df.to_csv(p, index=index)
    print(f"  → {p.relative_to(config.ROOT)}")
    return p


# --------------------------------------------------------------------------- series
def serie(sub: pd.DataFrame, var: str, pond: bool = True) -> pd.Series:
    """% mensual de `var` (0/1; NaN se excluye) en `sub`, ponderado con FEX_C18 o sin ponderar."""
    x = sub[["YM", var, "FEX_C18"]].dropna(subset=[var])
    w = x.FEX_C18 if pond else pd.Series(1.0, index=x.index)
    num = (w * x[var]).groupby(x.YM).sum()
    den = w.groupby(x.YM).sum()
    return (100 * num / den).sort_index()


def serie_media(sub: pd.DataFrame, var: str, pond: bool = True) -> pd.Series:
    """Media mensual (sin multiplicar por 100) de una variable continua."""
    x = sub[["YM", var, "FEX_C18"]].dropna(subset=[var])
    w = x.FEX_C18 if pond else pd.Series(1.0, index=x.index)
    return ((w * x[var]).groupby(x.YM).sum() / w.groupby(x.YM).sum()).sort_index()


def ventana(s: pd.Series, nombre: str) -> pd.Series:
    a, b = DANE_VENTANAS[nombre]
    return s.dropna().loc[a:b]


def escalon(s: pd.Series, nombre_ventana: str = "2022-26", mes: str = DANE_QUIEBRE) -> dict:
    """y_t = a + b·t + d·I(t ≥ mes) por MCO; también el p de Newey-West (3 rezagos)."""
    s = ventana(s, nombre_ventana)
    X = sm.add_constant(pd.DataFrame({"t": np.arange(len(s), dtype=float),
                                      "d": (s.index >= mes).astype(float)}, index=s.index))
    r = sm.OLS(s.to_numpy(), X.to_numpy()).fit()
    hac = sm.OLS(s.to_numpy(), X.to_numpy()).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
    return {"d": float(r.params[2]), "se": float(r.bse[2]), "t": float(r.tvalues[2]), "p": float(r.pvalues[2]),
            "p_hac": float(hac.pvalues[2]), "pendiente_mes": float(r.params[1]), "n_meses": len(s)}


def _f_escalon(y: np.ndarray, k: int) -> float:
    """F (= t²) del escalón que empieza en la posición k, con constante y tendencia."""
    n = len(y)
    X = np.column_stack([np.ones(n), np.arange(n), (np.arange(n) >= k).astype(float)])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    s2 = e @ e / (n - 3)
    v = s2 * np.linalg.inv(X.T @ X)[2, 2]
    return float(b[2] ** 2 / v)


def candidatos(n: int, tramo: int = DANE_SUPWALD_MIN_TRAMO) -> range:
    """Posiciones k del primer mes del escalón con al menos `tramo` meses antes y después."""
    return range(tramo, n - tramo + 1)


def supwald(s: pd.Series, nombre_ventana: str, tramo: int = DANE_SUPWALD_MIN_TRAMO,
            rango: tuple[str, str] | None = None) -> tuple[dict, dict]:
    """Barre el mes del escalón (sin fijarlo) y devuelve el que maximiza F (Andrews 1993) y el perfil de F."""
    s = ventana(s, nombre_ventana)
    y = s.to_numpy(float)
    idx = list(s.index)
    if rango is None:
        ks = list(candidatos(len(y), tramo))
    else:
        ks = [i for i, m in enumerate(idx) if rango[0] <= m <= rango[1]]
    F = {idx[k]: _f_escalon(y, k) for k in ks}
    mejor = max(F, key=F.get)
    orden = sorted(F.values(), reverse=True)
    return {"mes_supwald": mejor, "supF": F[mejor], "F_2026_01": F.get(DANE_QUIEBRE, np.nan),
            "rango_desde": idx[ks[0]], "rango_hasta": idx[ks[-1]], "n_candidatos": len(ks),
            "segundo_F": orden[1] if len(orden) > 1 else np.nan}, F


def valores_criticos_supF(n: int, tramo: int = DANE_SUPWALD_MIN_TRAMO, reps: int = 4000,
                          semilla: int = 20260101) -> dict:
    """Valores críticos del sup-F simulados bajo H: sin escalón (tendencia + ruido iid normal).

    Se simulan con el mismo conjunto de meses candidatos y el tamaño exacto de cada ventana; los de la tabla
    de Andrews (1993) para una restricción y π0 = 0,15 (≈ 7,1 / 8,7 / 12,2 al 10 / 5 / 1 %) son la referencia.
    """
    rng = np.random.default_rng(semilla)
    ks = list(candidatos(n, tramo))
    t = np.arange(n)
    Xs = [np.column_stack([np.ones(n), t, (t >= k).astype(float)]) for k in ks]
    Ps = [(np.linalg.inv(X.T @ X) @ X.T, np.linalg.inv(X.T @ X)[2, 2]) for X in Xs]
    Y = rng.standard_normal((reps, n))
    sup = np.full(reps, -np.inf)
    for X, (P, c) in zip(Xs, Ps):
        B = Y @ P.T
        E = Y - B @ X.T
        s2 = (E ** 2).sum(1) / (n - 3)
        sup = np.maximum(sup, B[:, 2] ** 2 / (s2 * c))
    return {f"vc_{int(100 * (1 - a))}": float(np.quantile(sup, 1 - a)) for a in (0.10, 0.05, 0.01)}


# --------------------------------------------------------------------------- figuras
AZUL_OSCURO, AZUL, AZUL_CLARO, CREMA, GRIS = "#0B2545", "#1F5FA8", "#8DB3E2", "#FBF7EE", "#6B6B6B"


def estilo(ax, titulo: str = "", ylabel: str = ""):
    ax.set_facecolor(CREMA)
    ax.figure.set_facecolor(CREMA)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#E3DCCB", lw=0.6)
    ax.set_title(titulo, loc="left", fontsize=10, color=AZUL_OSCURO, fontweight="bold")
    ax.set_ylabel(ylabel, fontsize=8, color=GRIS)
    ax.tick_params(labelsize=7, colors=GRIS)


def eje_meses(ax, idx: list[str]):
    pos = [i for i, m in enumerate(idx) if m.endswith("-01")]
    ax.set_xticks(pos, [idx[i][:4] for i in pos])
    if DANE_QUIEBRE in idx:
        ax.axvline(idx.index(DANE_QUIEBRE) - 0.5, color=GRIS, lw=0.8, ls="--")


def fig_series(S: pd.DataFrame, nombre: str, titulo: str, ylabel: str = "%", colores=None) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colores = colores or [AZUL_OSCURO, AZUL, AZUL_CLARO, GRIS]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    idx = list(S.index)
    for c, col in zip(S.columns, colores * 3):
        ax.plot(range(len(idx)), S[c].to_numpy(), color=col, lw=1.4, label=c)
    eje_meses(ax, idx)
    estilo(ax, titulo, ylabel)
    ax.legend(fontsize=7, frameon=False)
    fig.text(0.01, 0.01, "Fuente: GEIH (DANE), microdatos públicos. Línea punteada: enero de 2026.", fontsize=6, color=GRIS)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG / nombre, dpi=160)
    plt.close(fig)
    print(f"  → {(FIG / nombre).relative_to(config.ROOT)}")


# --------------------------------------------------------------------------- CINE 11
ETIQ_CINE = {1: "Ninguno", 2: "Educación básica primaria", 3: "Educación básica secundaria", 4: "Educación media",
             5: "Educación técnica profesional y tecnológica", 6: "Educación técnica profesional y tecnológica",
             7: "Educación universitaria", 8: "Postgrado", 98: "No informa", 99: "No informa"}


def cine11(d: pd.DataFrame) -> pd.Series:
    """Traducción de la sintaxis SAS del DANE (anex-GEIHFLE-2025, marco 2018). En SAS un faltante es menor que todo."""
    educ = d.P3042 * 100 + d.P3042S1  # faltante si cualquiera falta (operador +)
    p43 = d.P3043
    nogt1 = p43.isna() | (p43 <= 1)  # "p3043 not > 1" con faltante = verdadero en SAS
    out = pd.Series(98.0, index=d.index)
    conds = [
        (educ.between(100, 304), 1), (educ.between(305, 403), 2), (educ.between(404, 705) & nogt1, 3),
        (educ.between(502, 1028) & (p43 == 2), 4), (educ.between(602, 1028) & (p43 == 3), 4),
        (educ.between(704, 1028) & (p43 == 4), 4), (educ.between(802, 1028) & (p43 == 5), 5),
        (educ.between(904, 1028) & (p43 == 6), 6), (educ.between(1008, 1306) & (p43 == 7), 7),
        (educ.between(1102, 1306) & (p43 == 8), 8), (educ.between(1204, 1314) & (p43 == 9), 8),
        ((educ >= 1306) & (p43 == 10), 8), (((educ >= 9900) | (p43 == 99)), 99),
    ]
    asignado = pd.Series(False, index=d.index)
    for c, v in conds:  # SELECT/else if: gana la primera condición verdadera
        m = c.fillna(False) & ~asignado
        out[m] = v
        asignado |= m
    out[educ.isna()] = np.nan
    return out


# --------------------------------------------------------------------------- tablas de indicadores (T9–T11, T13)
AMBITOS = ("23 ciudades", "Nacional", "resto urbano", "rural")


def _ambito(d: pd.DataFrame, a: str) -> pd.DataFrame:
    return d if a == "Nacional" else d[d.dom == a]


def prop_enesep(sub: pd.DataFrame, var: str, anio: int, pond: bool, media: bool = False) -> float:
    """Proporción (o media) agrupando ene.–sep. de `anio` (no promedio de porcentajes mensuales)."""
    x = sub[(sub.ANIO == anio) & (sub.MESN <= 9)].dropna(subset=[var])
    w = x.FEX_C18 if pond else pd.Series(1.0, index=x.index)
    return float((100 if not media else 1) * (w * x[var]).sum() / w.sum())


def tabla_indicadores(defs: list[tuple[str, pd.DataFrame, str]], ambitos=AMBITOS, media: tuple[str, ...] = ()
                      ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Para cada (indicador, base, variable) × ámbito × ponderación: niveles ene.–sep. 2025/2026, escalón en
    las dos ventanas y sup-Wald (mes_supwald: ventana 2022–26; mes_supwald24: ventana 2024–26). `media`: indicadores que son medias y no proporciones."""
    filas, series = [], {}
    for nombre, base, var in defs:
        es_media = nombre in media
        for a in ambitos:
            sub = _ambito(base, a)
            for pond in (True, False):
                s = (serie_media if es_media else serie)(sub, var, pond)
                series[(nombre, a, "pond." if pond else "sin pond.")] = s
                e22, e24 = escalon(s, "2022-26"), escalon(s, "2024-26")
                sw, _ = supwald(s, "2022-26")
                sw24, _ = supwald(s, "2024-26")
                v25, v26 = prop_enesep(sub, var, 2025, pond, es_media), prop_enesep(sub, var, 2026, pond, es_media)
                filas.append({"indicador": nombre, "ambito": a, "ponderado": pond, "enesep_2025": v25, "enesep_2026": v26,
                              "dif_enesep_26_25": v26 - v25, "dic2025": s.get("2025-12"), "ene2026": s.get("2026-01"),
                              "escalon_d": e22["d"], "escalon_t": e22["t"], "escalon_p": e22["p"], "escalon_p_hac": e22["p_hac"],
                              "escalon24_d": e24["d"], "escalon24_t": e24["t"], "escalon24_p": e24["p"],
                              "escalon24_p_hac": e24["p_hac"], "mes_supwald": sw["mes_supwald"], "supF": sw["supF"],
                              "F_2026_01": sw["F_2026_01"], "mes_supwald24": sw24["mes_supwald"], "supF24": sw24["supF"],
                              "n_2026_enesep": int(((sub.ANIO == 2026) & (sub.MESN <= 9) & sub[var].notna()).sum())})
    S = pd.DataFrame(series)
    S.columns = [" | ".join(c) for c in S.columns]
    S.index.name = "YM"
    return pd.DataFrame(filas), S
