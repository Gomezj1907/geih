"""Deflactor (base dic. 2025) y aumento real del salario mínimo 2026.

Cifras: M01 (aumento real ex ante, con el IPC anual de dic. 2025), M02 (aumento real a oct. 2026).
Tablas: resultados/brief/tablas/minimo_real.csv, deflactor_dic2025.csv.

Fuente única: índice IPC total nacional del DANE (anex-IPC-Indices-oct2026.xlsx), leído por
src/comun/deflactor.py. Los meses de referencia (dic. 2024/2025, oct. 2025/2026) son parte de la
definición de cada cifra y van en sus rótulos, que src/brief/cifras.py usa para leerlas.
"""
from __future__ import annotations

import sys

import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import MES_BASE_DEFLACTOR, SMMLV, TABLAS_BRIEF as RES  # noqa: E402
from src.comun.deflactor import ipc_mensual  # noqa: E402


def main() -> None:
    ipc = ipc_mensual()
    nom = SMMLV[2026] / SMMLV[2025] - 1
    inf_dic25 = ipc["2025-12"] / ipc["2024-12"] - 1
    inf_oct26 = ipc["2026-10"] / ipc["2025-10"] - 1
    inf_ytd_oct26 = ipc["2026-10"] / ipc["2025-12"] - 1
    m25 = ipc[[f"2025-{m:02d}" for m in range(1, 10)]].mean()
    m26 = ipc[[f"2026-{m:02d}" for m in range(1, 10)]].mean()
    filas = [
        ("Aumento nominal SMMLV 2026 (%)", 100 * nom),
        ("IPC anual dic. 2025 (%)", 100 * inf_dic25),
        ("Aumento real SMMLV ex ante, deflactado por IPC anual dic. 2025 (%)", 100 * ((1 + nom) / (1 + inf_dic25) - 1)),
        ("IPC anual oct. 2026 (%)", 100 * inf_oct26),
        ("Aumento real SMMLV a oct. 2026, deflactado por IPC anual oct. 2026 (%)", 100 * ((1 + nom) / (1 + inf_oct26) - 1)),
        ("IPC acumulado dic. 2025 → oct. 2026 (%)", 100 * inf_ytd_oct26),
        ("SMMLV 2026 en pesos de oct. 2026 → pesos dic. 2025", SMMLV[2026] * ipc["2025-12"] / ipc["2026-10"]),
        ("IPC medio ene.–sep. 2026 vs. 2025 (%)", 100 * (m26 / m25 - 1)),
        ("Aumento real con IPC medio ene.–sep. (%)", 100 * ((1 + nom) / (m26 / m25) - 1)),
        ("Índice IPC dic. 2025", ipc["2025-12"]),
    ]
    out = pd.DataFrame(filas, columns=["cifra", "valor"])
    out.to_csv(RES / "minimo_real.csv", index=False)
    print(out.to_string(index=False))
    defl = (ipc.loc[MES_BASE_DEFLACTOR] / ipc).rename("factor_a_dic2025")
    defl.loc["2021-12":].to_csv(RES / "deflactor_dic2025.csv")


if __name__ == "__main__":
    main()
