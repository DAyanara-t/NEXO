from typing import Literal
from pydantic import BaseModel, Field, field_validator
import re

class Extracted(BaseModel):
    tipo: Literal['cotizacion', 'consulta', 'modificacion', 'reclamo', 'otro']
    servicio: Literal['power_bi', 'excel', 'python'] | None = None
    participantes: int | None = Field(default=None, ge=1, le=10000)
    modalidad: Literal['virtual', 'presencial'] | None = None
    duracion_horas: int | None = Field(default=None, ge=1, le=200)
    fecha_solicitada: str | None = Field(default=None, max_length=100)

class Intake(BaseModel):
    message_id: str = Field(min_length=1, max_length=200)
    cliente: str = Field(min_length=1, max_length=200)
    email: str = Field(max_length=254)
    texto: str = Field(min_length=10, max_length=20000)

    @field_validator('email')
    @classmethod
    def check_email(cls, v):
        if not re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+', v):
            raise ValueError('Correo inválido')
        return v.lower()

class Correction(BaseModel):
    revision: int = Field(ge=1)
    datos: Extracted

class Approval(BaseModel):
    revision: int = Field(ge=1)

class Receipt(BaseModel):
    delivery_token: str
    provider_id: str = Field(min_length=1, max_length=300)

class Resolution(BaseModel):
    revision: int = Field(ge=1)
    action: Literal['confirm_sent', 'retry']
    note: str = Field(min_length=10, max_length=1000)
