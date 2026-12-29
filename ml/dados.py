from pathlib import Path

import numpy as np
import pandas as pd

CSV_PATH = Path(__file__).resolve().parents[1] / "medicoes_motores.csv"
SENSORES = ("temperatura_c", "vibracao_mm_s", "corrente_a", "tensao_v", "rotacao_rpm")
COLUNAS_CSV = ("codigo_motor", "data_hora", *SENSORES, "falha")


class DadosInsuficientes(ValueError):
    pass


def ler_medicoes(path: Path = CSV_PATH):
    dados = pd.read_csv(path, usecols=list(COLUNAS_CSV), dtype={"codigo_motor": "string"})
    dados["codigo_motor"] = dados["codigo_motor"].str.strip()
    dados["data_hora"] = pd.to_datetime(dados["data_hora"], utc=True, errors="raise")
    if (
        dados["data_hora"].isna().any()
        or dados["codigo_motor"].isna().any()
        or dados["codigo_motor"].eq("").any()
        or not dados["falha"].isin([0, 1]).all()
        or dados.duplicated(["codigo_motor", "data_hora"]).any()
    ):
        raise ValueError("CSV com códigos, horários ou rótulos inválidos, ou medições duplicadas.")

    dados[list(SENSORES)] = dados[list(SENSORES)].apply(pd.to_numeric, errors="raise")
    dados[list(SENSORES)] = dados[list(SENSORES)].replace([np.inf, -np.inf], np.nan)
    return dados.sort_values("data_hora", kind="stable").reset_index(drop=True)


def separar_periodos(dados):
    if len(dados) < 2:
        raise DadosInsuficientes("O CSV precisa de medições em períodos distintos.")
    corte = dados.iloc[int(len(dados) * 0.8)]["data_hora"]
    treino = dados[dados["data_hora"] < corte].dropna(subset=list(SENSORES), how="all")
    teste = dados[dados["data_hora"] >= corte].dropna(subset=list(SENSORES), how="all")
    if treino["falha"].nunique() != 2 or teste["falha"].nunique() != 2:
        raise DadosInsuficientes("Treino e teste precisam conter as duas classes.")
    if treino[list(SENSORES)].isna().all().any():
        raise DadosInsuficientes("Cada sensor precisa estar representado no treino.")
    return treino, teste
