from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from main import app
from ml.dados import SENSORES, ler_medicoes, separar_periodos
from ml.inferencia import obter_treinamento


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("INDUSTRYMIND_ANALYSIS_DIR", str(tmp_path))
    with TestClient(app) as http:
        yield http


def test_avaliacao_cronologica():
    dados = ler_medicoes()
    treino, teste = separar_periodos(dados)
    assert treino["data_hora"].max() < teste["data_hora"].min()
    assert len(treino) + len(teste) == len(dados)
    resultado = obter_treinamento()
    assert tuple(resultado.modelo.feature_names_in_) == SENSORES
    metricas = resultado.relatorio["metricas"]
    assert metricas["precisao_media"] > metricas["precisao_media_referencia"]


def test_previsao_de_medicao_do_csv(client):
    medicao = ler_medicoes().iloc[0][list(SENSORES)].dropna().to_dict()
    resposta = client.post("/previsoes", json=medicao)
    assert resposta.status_code == 200
    resultado = resposta.json()
    assert 0 <= resultado["pontuacao_falha"] <= 1
    assert resultado["sensores_informados"] == len(medicao)
    assert resultado["falha_prevista"] == (resultado["pontuacao_falha"] >= resultado["limiar"])


@pytest.mark.parametrize("medicao", [{}, {"temperatura_c": "NaN"}, {"vibracao_mm_s": -1}])
def test_previsao_rejeita_entrada_invalida(client, medicao):
    assert client.post("/previsoes", json=medicao).status_code == 422


def test_analise_do_csv_e_consulta(client):
    modelo = client.get("/modelo").json()
    codigo = modelo["motores_periodo_teste"][0]
    resposta = client.post("/analises", json={"codigo_motor": codigo})
    assert resposta.status_code == 201
    analise = resposta.json()
    assert analise["codigo_motor"] == codigo
    assert analise["fonte"] == "csv_teste"
    assert analise["motor_id"] is None
    assert analise["total_medicoes"] == len(analise["resultados"]) > 0
    assert all(item["data_hora"] >= modelo["teste"]["inicio"] for item in analise["resultados"])
    assert client.get(f"/analises/{analise['id']}").json() == analise


def test_analise_inexistente(client):
    assert client.get(f"/analises/{uuid4()}").status_code == 404
    assert client.get("/analises/invalido").status_code == 422
    assert client.post("/analises", json={"codigo_motor": "sem-medicoes"}).status_code == 404


def test_rotas_originais_publicadas(client):
    rotas = client.get("/openapi.json").json()["paths"]
    assert {"get", "post"} <= rotas["/empresas"].keys()
    assert {"get", "put", "delete"} <= rotas["/empresas/{empresa_id}"].keys()
    assert {"get", "post"} <= rotas["/motores"].keys()
    assert "get" in rotas["/motores/{motores_id}"]
    assert {"put", "delete"} <= rotas["/motores/{motor_id}"].keys()
    assert "get" in rotas["/empresas/{empresa_id}/motores"]
