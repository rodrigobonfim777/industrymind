import logging
from uuid import UUID

import pandas as pd
from fastapi import APIRouter, HTTPException

from database import db_cursor
from ml.dados import SENSORES
from ml.inferencia import classificar, consultar_analise, criar_analise, obter_treinamento
from ml.treinamento import LIMIAR, MODELO
from request import AnaliseCsvRequest, PrevisaoRequest, RegistroId

router = APIRouter(tags=["Análises"])
logger = logging.getLogger(__name__)
LIMITE_MEDICOES = 500


def treinamento_disponivel():
    try:
        return obter_treinamento()
    except (OSError, ValueError) as exc:
        logger.error("Treinamento indisponível (%s)", type(exc).__name__)
        raise HTTPException(503, "Modelo indisponível. Verifique o CSV de treinamento.") from exc


def publicar_analise(treinamento, medicoes, **referencia):
    try:
        return criar_analise(treinamento, medicoes, **referencia)
    except OSError as exc:
        logger.error("Erro ao gravar análise (%s)", type(exc).__name__)
        raise HTTPException(503, "Armazenamento de análises indisponível.") from exc


@router.get("/modelo")
def consultar_modelo():
    treinamento = treinamento_disponivel()
    return {
        **treinamento.relatorio,
        "motores_periodo_teste": sorted(treinamento.teste["codigo_motor"].unique().tolist()),
    }


@router.post("/previsoes")
def prever_falha(medicao: PrevisaoRequest):
    dados = pd.DataFrame([medicao.model_dump()])
    resultado = classificar(treinamento_disponivel(), dados)[0]
    return {"modelo": MODELO, "limiar": LIMIAR, **resultado}


@router.post("/analises", status_code=201)
def analisar_csv(analise: AnaliseCsvRequest):
    treinamento = treinamento_disponivel()
    dados = treinamento.teste[treinamento.teste["codigo_motor"] == analise.codigo_motor]
    if dados.empty:
        raise HTTPException(404, "Motor sem medições no período de teste do CSV.")
    return publicar_analise(treinamento, dados, codigo_motor=analise.codigo_motor, fonte="csv_teste")


@router.post("/motores/{motor_id}/analises", status_code=201)
def analisar_motor(motor_id: RegistroId):
    with db_cursor() as cursor:
        cursor.execute("""
            SELECT motores.codigo_motor, medicoes.data_hora, medicoes.temperatura_c,
                   medicoes.vibracao_mm_s, medicoes.corrente_a, medicoes.tensao_v, medicoes.rotacao_rpm
            FROM motores
            LEFT JOIN medicoes ON medicoes.motor_id = motores.id
            WHERE motores.id = %s
            ORDER BY medicoes.data_hora DESC, medicoes.id DESC
            LIMIT %s;
        """, (motor_id, LIMITE_MEDICOES))
        resultados = cursor.fetchall()
    if not resultados:
        raise HTTPException(404, "Motor não encontrado.")
    if resultados[0][1] is None:
        raise HTTPException(409, "O motor ainda não possui medições no PostgreSQL.")
    dados = pd.DataFrame(
        [linha[1:] for linha in reversed(resultados)],
        columns=["data_hora", *SENSORES],
    )
    return publicar_analise(
        treinamento_disponivel(), dados,
        codigo_motor=resultados[0][0], fonte="postgresql", motor_id=motor_id,
    )


@router.get("/analises/{analise_id}")
def buscar_analise(analise_id: UUID):
    try:
        return consultar_analise(analise_id)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Análise não encontrada.") from exc
    except (OSError, ValueError) as exc:
        logger.error("Erro ao ler análise (%s)", type(exc).__name__)
        raise HTTPException(503, "Armazenamento de análises indisponível.") from exc
