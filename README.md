# IndustryMind AI

Aplicação de portfólio para desenvolvimento Python Backend e Machine Learning aplicado à Indústria 4.0. O FastAPI integra o cadastro de empresas e motores no PostgreSQL a um classificador de falha em medições industriais. O dashboard React exibe cadastros, indicadores do modelo e resultados por medição.

## Executar localmente

Requisitos usados neste projeto — Python 3.14, PostgreSQL, Node.js 22 e npm. No WSL, execute o Python, o Node e o npm a partir do Ubuntu.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
```

Configure `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER` e `PGPASSWORD` em `.env` ou no ambiente. As variáveis do ambiente têm precedência. O arquivo local está no `.gitignore`.

Use o banco atual se já estiver configurado. O esquema é `empresas (1) → (N) motores (1) → (N) medicoes`. O código do motor é único dentro da empresa. Para uma instalação independente, um administrador pode criar um banco vazio com UTF-8 e aplicar o mesmo esquema, sem carregar registros de exemplo:

```bash
psql -d postgres -c 'CREATE ROLE industry_user LOGIN'
psql -d postgres -c '\password industry_user'
createdb --encoding=UTF8 industrymind
psql -v ON_ERROR_STOP=1 -d industrymind -f sql/esquema.sql
```

Em um banco já existente, o usuário da aplicação precisa de CRUD nas tabelas de cadastro, uso das sequências correspondentes e leitura de `medicoes`. Procure a configuração de permissões ao final de [sql/esquema.sql](sql/esquema.sql).

```bash
npm ci --prefix frontend
npm run build --prefix frontend
uvicorn main:app
```

- Dashboard em [localhost:8000/app/](http://localhost:8000/app/).
- Documentação interativa em [localhost:8000/docs](http://localhost:8000/docs).
- Em desenvolvimento, execute `uvicorn main:app --reload` e, em outro terminal, `npm run dev --prefix frontend`. O dashboard estará em [localhost:5173/app/](http://localhost:5173/app/).
- Com o banco vazio, selecione um motor do CSV no painel **Diagnóstico de falha** para experimentar a análise com os registros disponíveis. Um motor cadastrado precisa de medições próprias no PostgreSQL para ser analisado por ID.

## Endpoints

O cadastro mantém os formatos da implementação original. As novas rotas estão em `analysis_routes.py`.

| Método | Rota | Entrada ou retorno |
| --- | --- | --- |
| GET | `/` | Estado básico da aplicação |
| GET | `/empresas` | Linhas `[id, nome, setor, cidade]` |
| POST | `/empresas` | Recebe `nome`, `setor`, `cidade`. Retorna mensagem e ID |
| GET, PUT, DELETE | `/empresas/{empresa_id}` | Consulta retorna objeto da empresa. PUT recebe os campos do cadastro. Mutações retornam mensagem e ID quando concluídas |
| GET | `/motores` | Linhas `[id, empresa_id, codigo_motor]` |
| POST | `/motores` | Recebe `empresa_id` e `codigo_motor`. Retorna mensagem e ID |
| GET, PUT, DELETE | `/motores/{motor_id}` | GET e PUT retornam a linha do motor. PUT recebe o mesmo corpo do POST e atualiza o código. DELETE retorna mensagem |
| GET | `/empresas/{empresa_id}/motores` | Linhas `[nome_empresa, codigo_motor]` |
| GET | `/modelo` | Cobertura do CSV, períodos, métricas e códigos presentes no teste |
| POST | `/previsoes` | Recebe uma medição e retorna pontuação e classificação |
| POST | `/analises` | Recebe `codigo_motor` e analisa as medições do período de teste no CSV. Retorna 201 com o resultado |
| POST | `/motores/{motor_id}/analises` | Analisa até as 500 medições mais recentes do motor no PostgreSQL. Retorna 201 com o resultado |
| GET | `/analises/{analise_id}` | Recupera um resultado pelo UUID |

Nas novas rotas, entradas inválidas retornam 422, registros inexistentes retornam 404 e motor cadastrado sem medições retorna 409. Falhas de acesso ao banco, ao CSV de treinamento ou ao armazenamento podem retornar 503. As análises ficam em arquivos JSON locais, com caminho configurável por `INDUSTRYMIND_ANALYSIS_DIR` e padrão em `runtime/analises`. O ID também fica na URL do dashboard para reabrir o resultado.

## Machine Learning

`medicoes_motores.csv` contém 2.000 medições de 12 códigos entre janeiro e junho de 2026. Há 186 linhas com `falha=1`, o equivalente a 9,3%. O repositório não documenta a procedência do CSV nem o critério de rotulagem. Os códigos do CSV são independentes dos cadastros PostgreSQL e não são associados automaticamente a empresas.

A regressão logística usa temperatura, vibração, corrente, tensão e rotação para estimar a classe `falha` da **medição avaliada**. O problema é supervisionado e as cinco variáveis permitem inspecionar os coeficientes do modelo. Os dados são ordenados no tempo. Imputação pela mediana, padronização e ajuste usam somente a parcela anterior ao corte. ID, código do motor, tempo, horas de operação e rótulo ficam fora das variáveis de entrada. O teste posterior pode conter motores presentes no treino.

| Avaliação cronológica | Resultado |
| --- | ---: |
| Treino | 1.600 medições / 149 falhas |
| Teste | 400 medições / 37 falhas |
| Precisão média, regressão logística | 0,407 |
| Precisão média, referência de prevalência | 0,093 |
| ROC AUC | 0,852 |
| Precisão e sensibilidade no limiar 0,50 | 63,6% e 18,9% |
| Matriz no limiar 0,50 | 7 verdadeiros positivos, 4 falsos positivos, 30 falsos negativos, 359 verdadeiros negativos |

As pontuações servem para exploração e triagem. O modelo recuperou 7 das 37 falhas de teste. Para estimar falhas futuras, seria necessário registrar eventos de manutenção e falha com horários confiáveis e construir rótulos para um horizonte definido. Para avaliar uso em campo, é preciso validar com dados de outros motores ou plantas e definir o limiar segundo os custos de alertas e falhas omitidas.

```bash
python -m ml.treinamento
```

A API treina sob demanda e reaproveita o modelo em memória durante o processo. Reinicie a API após trocar o CSV. Os módulos `ml/dados.py`, `ml/treinamento.py` e `ml/inferencia.py` cobrem ingestão, avaliação e inferência, respectivamente. Sensores individuais podem faltar. Uma medição sem nenhum sensor disponível fica sem classificação ou, em `POST /previsoes`, gera erro de validação.

## Testes

```bash
python -m pytest -q
python check_frontend.py
npm run build --prefix frontend
```

A suíte padrão verifica o corte cronológico, as rotas publicadas, a previsão, a validação de entrada e a recuperação das análises. `check_frontend.py` precisa do build e do PostgreSQL configurado. Para exercitar o CRUD e a leitura de medições, prepare um banco **descartável** chamado `industrymind_test` com o esquema acima, aponte as variáveis PostgreSQL para ele e execute a suíte com `INDUSTRYMIND_TEST_POSTGRES=1` e `INDUSTRYMIND_TEST_ADMIN_DSN` configurada para esse banco. Esse teste escreve e remove os próprios registros no ambiente descartável.
