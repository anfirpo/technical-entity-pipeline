"""Contrato de datos del pipeline de extracción de entidades técnicas.

Define la forma exacta que el LLM está obligado a devolver. Pydantic valida
que el resultado cumpla el esquema: si falta un campo, el tipo es incorrecto
o la lista de tecnologías viene vacía, se lanza un ValidationError.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class NivelCriticidad(str, Enum):
    """Nivel de criticidad técnica detectado en el texto."""

    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"


class EntidadesTecnicas(BaseModel):
    """Entidades técnicas extraídas de un texto sin procesar."""

    tecnologias: list[str] = Field(
        min_length=1,
        description="Tecnologías, frameworks o herramientas mencionadas (no vacía).",
    )
    nivel_de_criticidad: NivelCriticidad = Field(
        description="Criticidad técnica del texto: baja, media o alta.",
    )
    resumen_tecnico: str = Field(
        min_length=1,
        description="Resumen técnico en una o dos frases.",
    )
