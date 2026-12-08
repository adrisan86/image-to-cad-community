"""Orquestacion del pipeline imagen -> SVG + SketchSpec.

vectorize_image() es el punto de entrada: valida, preprocesa, vectoriza y
emite el SVG editable junto a la especificacion canonica.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

from sketchspec import (
    ErrorCode,
    Operations,
    PipelineError,
    SketchSpec,
    SpecWarning,
    build_svg,
)

from image_worker.preprocess import PreprocessOptions, image_to_binary_mask
from image_worker.vectorize import VectorizeOptions, mask_to_profiles

SUPPORTED_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".pbm", ".ppm", ".pgm",
}
DEFAULT_MAX_BYTES = 25 * 1024 * 1024


@dataclass
class PipelineOptions:
    preprocess: PreprocessOptions = field(default_factory=PreprocessOptions)
    vectorize: VectorizeOptions = field(default_factory=VectorizeOptions)
    max_bytes: int = DEFAULT_MAX_BYTES

    @classmethod
    def from_dict(cls, data: dict | None) -> "PipelineOptions":
        data = data or {}
        return cls(
            preprocess=PreprocessOptions(**data.get("preprocess", {})),
            vectorize=VectorizeOptions(**data.get("vectorize", {})),
            max_bytes=int(data.get("max_bytes", DEFAULT_MAX_BYTES)),
        )


@dataclass
class PipelineResult:
    svg: str
    sketchspec: SketchSpec
    mask: np.ndarray
    warnings: list[SpecWarning]


def validate_image(path: str, max_bytes: int = DEFAULT_MAX_BYTES) -> None:
    """Defensa de entrada: extension permitida, tamano y que sea imagen real."""
    p = Path(path)
    if not p.is_file():
        raise PipelineError(
            ErrorCode.UNSUPPORTED_FILE_TYPE,
            "El archivo de entrada no existe.", stage="upload",
        )
    if p.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise PipelineError(
            ErrorCode.UNSUPPORTED_FILE_TYPE,
            f"Extension no soportada: {p.suffix or '(sin extension)'}.",
            stage="upload",
        )
    if p.stat().st_size > max_bytes:
        raise PipelineError(
            ErrorCode.FILE_TOO_LARGE,
            "La imagen supera el tamano maximo permitido.",
            stage="upload", details={"max_bytes": max_bytes},
        )
    try:
        with Image.open(path) as im:
            if im.width * im.height > 16_000_000:
                raise PipelineError(ErrorCode.FILE_TOO_LARGE, "Máximo: 16 megapíxeles.")
            im.verify()
    except Image.DecompressionBombError as exc:
        raise PipelineError(ErrorCode.FILE_TOO_LARGE, "Imagen demasiado grande.") from exc
    except (UnidentifiedImageError, OSError) as exc:
        raise PipelineError(
            ErrorCode.UNSUPPORTED_FILE_TYPE,
            "El archivo no es una imagen valida.", stage="upload",
        ) from exc


def vectorize_image(
    input_path: str, opts: PipelineOptions | None = None
) -> PipelineResult:
    opts = opts or PipelineOptions()
    validate_image(input_path, opts.max_bytes)

    try:
        mask = image_to_binary_mask(input_path, opts.preprocess)
    except ValueError as exc:
        raise PipelineError(
            ErrorCode.VECTORIZATION_FAILED, str(exc), stage="preprocess"
        ) from exc

    result = mask_to_profiles(mask, opts.vectorize)
    if not result.profiles:
        raise PipelineError(
            ErrorCode.VECTORIZATION_FAILED,
            "No se detecto ningun contorno utilizable en la imagen.",
            stage="vectorize",
            details={"warnings": [w.model_dump() for w in result.warnings]},
        )

    spec = SketchSpec(
        source_type="image",
        canvas=result.canvas,
        profiles=result.profiles,
        operations=Operations(),
        warnings=result.warnings,
    )
    return PipelineResult(
        svg=build_svg(result.profiles, result.canvas),
        sketchspec=spec,
        mask=mask,
        warnings=result.warnings,
    )
