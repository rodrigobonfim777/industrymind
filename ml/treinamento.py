import json
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .dados import SENSORES, ler_medicoes, separar_periodos

MODELO = "regressao_logistica_v1"
LIMIAR = 0.50


@dataclass
class Treinamento:
    modelo: object
    teste: pd.DataFrame
    relatorio: dict


def treinar():
    dados = ler_medicoes()
    treino, teste = separar_periodos(dados)
    x_treino, x_teste = treino[list(SENSORES)], teste[list(SENSORES)]
    y_treino, y_teste = treino["falha"], teste["falha"]
    modelo = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression())
    modelo.fit(x_treino, y_treino)
    referencia = DummyClassifier(strategy="prior").fit(x_treino, y_treino)
    pontuacoes = modelo.predict_proba(x_teste)[:, 1]
    classes = (pontuacoes >= LIMIAR).astype(int)
    vn, fp, fn, vp = (int(n) for n in confusion_matrix(y_teste, classes, labels=[0, 1]).ravel())
    coeficientes = modelo.named_steps["logisticregression"].coef_[0]

    relatorio = {
        "modelo": MODELO,
        "limiar": LIMIAR,
        "total_csv": len(dados),
        "falhas_csv": int(dados["falha"].sum()),
        "motores_csv": int(dados["codigo_motor"].nunique()),
        "ausencias_por_sensor": {k: int(dados[k].isna().sum()) for k in SENSORES},
        "treino": resumir_periodo(treino),
        "teste": resumir_periodo(teste),
        "metricas": {
            "precisao_media": float(average_precision_score(y_teste, pontuacoes)),
            "precisao_media_referencia": float(average_precision_score(
                y_teste, referencia.predict_proba(x_teste)[:, 1]
            )),
            "roc_auc": float(roc_auc_score(y_teste, pontuacoes)),
            "precisao": float(precision_score(y_teste, classes, zero_division=0)),
            "sensibilidade": float(recall_score(y_teste, classes, zero_division=0)),
            "verdadeiros_negativos": vn,
            "falsos_positivos": fp,
            "falsos_negativos": fn,
            "verdadeiros_positivos": vp,
        },
        "coeficientes_padronizados": dict(zip(SENSORES, np.asarray(coeficientes).tolist())),
    }
    return Treinamento(modelo, teste, relatorio)


def resumir_periodo(dados):
    return {
        "medicoes": len(dados),
        "falhas": int(dados["falha"].sum()),
        "inicio": dados["data_hora"].min().isoformat(),
        "fim": dados["data_hora"].max().isoformat(),
    }


if __name__ == "__main__":
    print(json.dumps(treinar().relatorio, ensure_ascii=False, indent=2))
