from typing import Annotated

from fastapi import Path
from pydantic import BaseModel, Field, StringConstraints, model_validator

MAX_ID = 2_147_483_647
RegistroId = Annotated[int, Path(gt=0, le=MAX_ID)]
CodigoMotor = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
Sensor = Annotated[float, Field(allow_inf_nan=False)]
SensorPositivo = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class EmpresaRequest(BaseModel):
    nome: str
    setor: str
    cidade: str


class MotorRequest(BaseModel):
    empresa_id: int
    codigo_motor: str


class AnaliseCsvRequest(BaseModel):
    codigo_motor: CodigoMotor


class PrevisaoRequest(BaseModel):
    temperatura_c: Sensor | None = None
    vibracao_mm_s: SensorPositivo | None = None
    corrente_a: SensorPositivo | None = None
    tensao_v: SensorPositivo | None = None
    rotacao_rpm: SensorPositivo | None = None

    @model_validator(mode="after")
    def validar_sensores(self):
        if all(value is None for value in self.model_dump().values()):
            raise ValueError("Informe pelo menos um sensor.")
        return self
