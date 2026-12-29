import json
import os
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID, uuid4

from .dados import SENSORES
from .treinamento import LIMIAR, MODELO, treinar

DIRETORIO_PADRAO = Path(__file__).resolve().parents[1] / "runtime" / "analises"


@lru_cache(maxsize=1)
def obter_treinamento():
    return treinar()


def classificar(treinamento, dados):
    sensores = dados[list(SENSORES)].astype(float)
    contagens = sensores.notna().sum(axis=1)
    disponiveis = contagens > 0
    pontuacoes = dict(zip(
        sensores.index[disponiveis],
        treinamento.modelo.predict_proba(sensores.loc[disponiveis])[:, 1],
    )) if disponiveis.any() else {}
    return [
        {
            "pontuacao_falha": float(pontuacoes[i]) if i in pontuacoes else None,
            "falha_prevista": bool(pontuacoes[i] >= LIMIAR) if i in pontuacoes else None,
            "sensores_informados": int(total),
        }
        for i, total in contagens.items()
    ]


def criar_analise(treinamento, medicoes, *, codigo_motor, fonte, motor_id=None):
    previsoes = classificar(treinamento, medicoes)
    resultados = [
        {
            **previsao,
            "data_hora": medicao.data_hora.isoformat(),
            "falha_registrada": bool(medicao.falha) if fonte == "csv_teste" else None,
        }
        for medicao, previsao in zip(medicoes.itertuples(index=False), previsoes, strict=True)
    ]
    analise = {
        "id": str(uuid4()),
        "criada_em": datetime.now(timezone.utc).isoformat(),
        "motor_id": motor_id,
        "codigo_motor": codigo_motor,
        "fonte": fonte,
        "modelo": MODELO,
        "limiar": LIMIAR,
        "total_medicoes": len(resultados),
        "total_classificadas": sum(item["falha_prevista"] is not None for item in resultados),
        "total_sinalizadas": sum(item["falha_prevista"] is True for item in resultados),
        "resultados": resultados,
    }
    guardar_analise(analise)
    return analise


def diretorio_analises():
    return Path(os.environ.get("INDUSTRYMIND_ANALYSIS_DIR") or DIRETORIO_PADRAO)


def guardar_analise(analise):
    diretorio = diretorio_analises()
    diretorio.mkdir(parents=True, exist_ok=True)
    destino = diretorio / f"{analise['id']}.json"
    with NamedTemporaryFile(dir=diretorio, encoding="utf-8", mode="w", delete=False) as arquivo:
        temporario = Path(arquivo.name)
        try:
            json.dump(analise, arquivo, ensure_ascii=False, allow_nan=False)
            arquivo.close()
            temporario.replace(destino)
        finally:
            temporario.unlink(missing_ok=True)


def consultar_analise(analise_id: UUID):
    with (diretorio_analises() / f"{analise_id}.json").open(encoding="utf-8") as arquivo:
        return json.load(arquivo)
