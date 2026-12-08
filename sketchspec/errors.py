"""Contrato de error compartido por API y workers.

Cada etapa del pipeline debe ser observable y, cuando proceda, reintentable
por separado. El cuerpo de error sigue el formato del documento de diseno.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict


class ErrorCode(str, Enum):
    UNSUPPORTED_FILE_TYPE = "UNSUPPORTED_FILE_TYPE"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    MALWARE_DETECTED = "MALWARE_DETECTED"
    VECTORIZATION_FAILED = "VECTORIZATION_FAILED"
    SVG_OPEN_PATHS = "SVG_OPEN_PATHS"
    SVG_SELF_INTERSECTION = "SVG_SELF_INTERSECTION"
    FREECAD_IMPORT_FAILED = "FREECAD_IMPORT_FAILED"
    FREECAD_EXPORT_FAILED = "FREECAD_EXPORT_FAILED"
    QUEUE_TIMEOUT = "QUEUE_TIMEOUT"
    MODEL_OUTPUT_INVALID = "MODEL_OUTPUT_INVALID"
    RATE_LIMITED = "RATE_LIMITED"


# Errores que tiene sentido reintentar sin intervencion del usuario.
RETRYABLE_CODES: frozenset[ErrorCode] = frozenset(
    {ErrorCode.QUEUE_TIMEOUT, ErrorCode.RATE_LIMITED}
)


class ErrorDetail(BaseModel):
    model_config = ConfigDict(extra="allow")

    code: ErrorCode
    message: str
    retryable: bool = False
    details: dict = {}


class ErrorEnvelope(BaseModel):
    """Cuerpo HTTP de error: {"error": {...}}."""

    error: ErrorDetail


class PipelineError(Exception):
    """Excepcion tipada que cualquier etapa puede lanzar.

    Se serializa a ErrorEnvelope para la respuesta HTTP o el registro del job.
    """

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        *,
        stage: str | None = None,
        details: dict | None = None,
        retryable: bool | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.stage = stage
        self.details = dict(details or {})
        if stage:
            self.details.setdefault("stage", stage)
        self.retryable = code in RETRYABLE_CODES if retryable is None else retryable

    def to_envelope(self) -> ErrorEnvelope:
        return ErrorEnvelope(
            error=ErrorDetail(
                code=self.code,
                message=self.message,
                retryable=self.retryable,
                details=self.details,
            )
        )

    def to_dict(self) -> dict:
        return self.to_envelope().model_dump(mode="json")
