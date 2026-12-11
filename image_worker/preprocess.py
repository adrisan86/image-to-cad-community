"""Preprocesado de imagen: carga, gris, umbralizado y limpieza morfologica.

Termina en una mascara binaria (objeto = 255, fondo = 0) lista para extraer
contornos. Usa las operaciones que OpenCV documenta para este caso:
thresholding, Otsu y morfologia open/close.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


@dataclass(frozen=True)
class PreprocessOptions:
    blur_ksize: int = 5            # kernel gaussiano impar; 0 desactiva
    threshold: str = "otsu"        # "otsu" | "adaptive"
    invert: bool | None = None     # None = autodeteccion segun el borde
    morph_ksize: int = 3           # kernel de open/close; 0 desactiva


def load_grayscale(path: str) -> np.ndarray:
    """Carga cualquier formato raster soportado y devuelve gris uint8."""
    try:
        with Image.open(path) as im:
            oriented = ImageOps.exif_transpose(im)
            # Ignore the hidden RGB values of transparent background pixels.
            # Palette PNGs can also encode transparency without an alpha band.
            if "A" in oriented.getbands() or "transparency" in oriented.info:
                rgba = oriented.convert("RGBA")
                paper = Image.new("L", rgba.size, 255)
                paper.paste(rgba.convert("L"), mask=rgba.getchannel("A"))
                return np.asarray(paper)
            return np.asarray(oriented.convert("L"))
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"No se pudo leer la imagen: {exc}") from exc


def _border_is_bright(gray: np.ndarray) -> bool:
    """True si el marco de la imagen es mayoritariamente claro (fondo claro)."""
    edges = np.concatenate(
        [gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]]
    )
    return float(edges.mean()) > 127.0


def image_to_binary_mask(
    path: str, opts: PreprocessOptions | None = None
) -> np.ndarray:
    """Imagen -> mascara binaria con el objeto en primer plano (255)."""
    opts = opts or PreprocessOptions()
    gray = load_grayscale(path)
    if gray.ndim != 2 or gray.size == 0:
        raise ValueError("La imagen no tiene contenido utilizable")

    if opts.blur_ksize and opts.blur_ksize >= 3:
        k = opts.blur_ksize | 1  # fuerza impar
        gray = cv2.GaussianBlur(gray, (k, k), 0)

    if opts.threshold == "adaptive":
        mask = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 31, 5,
        )
    else:
        _, mask = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )

    # El objeto debe quedar en 255. Si el fondo era claro, invertimos.
    invert = _border_is_bright(gray) if opts.invert is None else opts.invert
    if invert:
        mask = cv2.bitwise_not(mask)

    if opts.morph_ksize and opts.morph_ksize >= 3:
        kernel = np.ones((opts.morph_ksize, opts.morph_ksize), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    return mask
