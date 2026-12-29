import os

import psycopg
import pytest
from fastapi.testclient import TestClient

from database import get_connection
from main import app

pytestmark = pytest.mark.skipif(
    os.getenv("INDUSTRYMIND_TEST_POSTGRES") != "1",
    reason="Requer um PostgreSQL descartável com banco industrymind_test.",
)


def test_crud_e_analise_no_postgres(tmp_path, monkeypatch):
    monkeypatch.setenv("INDUSTRYMIND_ANALYSIS_DIR", str(tmp_path))
    with get_connection() as conn:
        assert conn.info.dbname == "industrymind_test"

    with TestClient(app) as client:
        empresa = {"nome": "Empresa de teste", "setor": "Teste", "cidade": "Teste"}
        empresa_id = client.post("/empresas", json=empresa).json()["id"]
        assert client.get(f"/empresas/{empresa_id}").json() == {"id": empresa_id, **empresa}

        empresa["nome"] = "Empresa atualizada no teste"
        assert client.put(f"/empresas/{empresa_id}", json=empresa).json()["id"] == empresa_id
        assert [empresa_id, *empresa.values()] in client.get("/empresas").json()

        motor = {"empresa_id": empresa_id, "codigo_motor": "TESTE"}
        motor_id = client.post("/motores", json=motor).json()["id"]
        assert client.get(f"/motores/{motor_id}").json() == [motor_id, empresa_id, "TESTE"]
        assert [motor_id, empresa_id, "TESTE"] in client.get("/motores").json()

        motor["codigo_motor"] = "TESTE-EDITADO"
        assert client.put(f"/motores/{motor_id}", json=motor).json() == [motor_id, empresa_id, "TESTE-EDITADO"]
        assert client.get(f"/empresas/{empresa_id}/motores").json() == [[empresa["nome"], "TESTE-EDITADO"]]

        rota = f"/motores/{motor_id}/analises"
        assert client.post(rota).status_code == 409

        dsn = os.environ["INDUSTRYMIND_TEST_ADMIN_DSN"]
        with psycopg.connect(dsn) as admin:
            assert admin.info.dbname == "industrymind_test"
            admin.execute("""
                INSERT INTO medicoes(motor_id, data_hora, temperatura_c, horas_operacao)
                VALUES (%s, now(), 70, 10)
            """, (motor_id,))

        resposta = client.post(rota)
        assert resposta.status_code == 201
        resultado = resposta.json()
        assert resultado["fonte"] == "postgresql"
        assert resultado["total_classificadas"] == 1
        assert resultado["resultados"][0]["sensores_informados"] == 1

        with psycopg.connect(dsn) as admin:
            admin.execute("DELETE FROM medicoes WHERE motor_id = %s", (motor_id,))

        assert client.delete(f"/motores/{motor_id}").json() == {"mensagem": "motor removido"}
        assert client.delete(f"/empresas/{empresa_id}").json()["id"] == empresa_id
        assert client.get(f"/empresas/{empresa_id}").json() == {"mensagem": "Empresa não encontrada!"}
