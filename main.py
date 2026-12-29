from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from analysis_routes import router as analysis_router
from database import get_connection
from request import EmpresaRequest, MotorRequest

app = FastAPI()
app.mount("/app", StaticFiles(directory=Path(__file__).parent / "frontend" / "dist", html=True, check_dir=False), name="frontend")


@app.get("/")
def home():
    return {"message": "industrymind funcionando"}


@app.post("/empresas")
def criar_empresa(empresa:EmpresaRequest):

    conn = get_connection()       # parte da conexao com o banco
    cursor = conn.cursor()        # objeto para executar comando do sql

    cursor.execute(
        """
        INSERT INTO empresas(nome, setor, cidade)
        VALUES (%s, %s, %s)
        RETURNING id;
        """,
        (empresa.nome, empresa.setor, empresa.cidade)
    )
    empresa_id = cursor.fetchone()[0]

    conn.commit()

    cursor.close()
    conn.close()

    return {
        "mensagem": "Empresa cadastrada com sucesso!",
        "id": empresa_id
    }


@app.get("/empresas")
def listar_empresas():
    conn = get_connection()
    cursor=conn.cursor()

    cursor.execute("""
        SELECT id, nome, setor, cidade
        FROM empresas
        ORDER BY id;
    """)

    empresas = cursor.fetchall()

    cursor.close()
    conn.close()

    return empresas


@app.put("/empresas/{empresa_id}")
def atualizar_empresa(empresa_id: int, empresa: EmpresaRequest):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE empresas
        SET nome = %s, setor = %s, cidade = %s
        WHERE id = %s
        RETURNING id;
    """, (empresa.nome, empresa.setor, empresa.cidade, empresa_id))

    resultado = cursor.fetchone()

    conn.commit()

    cursor.close()
    conn.close()

    if resultado is None:
        return {"mensagem": "Empresa não encontrada!"}

    return {
        "mensagem": "Empresa atualizada com sucesso!",
        "id": resultado[0]
    }


@app.get("/empresas/{empresa_id}")
def buscar_empresa(empresa_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM empresas
        WHERE id = %s;
    """, (empresa_id,))
    resultado = cursor.fetchone()
    cursor.close()
    conn.close()

    if resultado is None:
        return {"mensagem": "Empresa não encontrada!"}

    return {
        "id": resultado[0],
        "nome": resultado[1],
        "setor": resultado[2],
        "cidade": resultado[3]
    }


@app.delete("/empresas/{empresa_id}")
def eliminar_empresa(empresa_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM empresas
        WHERE id = %s
        RETURNING id;
    """, (empresa_id,))
    resultado = cursor.fetchone()

    conn.commit()

    cursor.close()
    conn.close()

    if resultado is None:
        return {"mensagem" : "Empresa não encontrada!"}

    return {
        "mensagem": "Empresa deletada!",
        "id": resultado[0]
    }


@app.get("/motores")
def listar_motores():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM motores
        ORDER BY id;
""")

    resultado = cursor.fetchall()

    cursor.close()
    conn.close()

    return resultado


@app.get("/motores/{motores_id}")
def listar_motores(motores_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM motores
        WHERE id = %s;
""", (motores_id,))

    resultado = cursor.fetchone()

    cursor.close()
    conn.close()

    if resultado is None:
        return {"mensagem": "motor nao encontrado!"}

    return resultado


@app.post("/motores")
def adicionar_motor(motor: MotorRequest):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO motores(empresa_id, codigo_motor)
        VALUES(%s, %s)
        RETURNING id;
    """, (motor.empresa_id, motor.codigo_motor))

    resultado = cursor.fetchone()[0]

    conn.commit()

    cursor.close()
    conn.close()

    return {
        "mensagem":"motor cadastrado com sucesso!",
        "id": resultado
    }


@app.put("/motores/{motor_id}")
def atualizar_motor(motor_id: int, motor: MotorRequest):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE motores
        SET codigo_motor = %s
        WHERE id = %s
        RETURNING id, empresa_id, codigo_motor
""", (motor.codigo_motor, motor_id,))

    resultado = cursor.fetchone()

    conn.commit()
    cursor.close()
    conn.close()

    if resultado is None:
        return {"mensagem":"motor não encontrado"}

    return resultado


@app.delete("/motores/{motor_id}")
def remover_motor(motor_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM motores
        WHERE id = %s
        RETURNING id, empresa_id, codigo_motor
""", (motor_id,))

    resultado = cursor.fetchone()

    conn.commit()
    cursor.close()
    conn.close()

    if resultado is None:
        return {"mensagem": "motor não encontrado"}

    return {"mensagem": "motor removido"}


# retornar motor de certa empresa
@app.get("/empresas/{empresa_id}/motores")
def motor_empresa(empresa_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT empresas.nome, motores.codigo_motor
        FROM empresas
        INNER JOIN motores ON motores.empresa_id = empresas.id
        WHERE empresas.id = %s
        ORDER BY motores.id;
""", (empresa_id,))

    resultado = cursor.fetchall()
    cursor.close()
    conn.close()

    return resultado


app.include_router(analysis_router)
