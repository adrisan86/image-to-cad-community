"""Vectorizacion: mascara binaria -> contornos -> perfiles de SketchSpec.

Extrae contornos con OpenCV (jerarquia de dos niveles para detectar agujeros),
los simplifica con Douglas-Peucker via Shapely y emite perfiles tipados.
Reconoce circulos por su circularidad para no representarlos como poligonos.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import cv2
import numpy as np
from shapely.geometry import MultiPolygon, Polygon

from sketchspec import (
    CanvasSpec,
    ErrorCode,
    PipelineError,
    CircleProfile,
    PolygonProfile,
    Profile,
    SpecWarning,
)

WARN_TINY_AREA = "TINY_AREA"
WARN_FRAME_CONTOUR = "FRAME_CONTOUR"
WARN_SELF_INTERSECTION = "SELF_INTERSECTION"
WARN_DEGENERATE = "DEGENERATE_CONTOUR"


@dataclass(frozen=True)
class VectorizeOptions:
    approx_epsilon_ratio: float = 0.01   # epsilon de approxPolyDP = ratio * perimetro
    simplify_tolerance: float = 1.2      # tolerancia Douglas-Peucker, en px
    min_area_px: float = 20.0            # contornos menores se descartan como ruido
    max_area_fraction: float = 0.985     # por encima de esto es el marco, no un objeto
    detect_circles: bool = True
    circularity_threshold: float = 0.86  # 1.0 = circulo perfecto
    min_circle_points: int = 8
    canvas_width_mm: float | None = None  # None = 1 px equivale a 1 mm


@dataclass
class VectorizeResult:
    profiles: list[Profile]
    canvas: CanvasSpec
    warnings: list[SpecWarning] = field(default_factory=list)


def _circularity(contour: np.ndarray) -> float:
    perimeter = cv2.arcLength(contour, True)
    if perimeter <= 0:
        return 0.0
    area = cv2.contourArea(contour)
    return float(4.0 * math.pi * area / (perimeter * perimeter))


def _largest_polygon(geom: Polygon | MultiPolygon) -> Polygon | None:
    if isinstance(geom, MultiPolygon):
        if geom.is_empty:
            return None
        return max(geom.geoms, key=lambda g: g.area)
    return None if geom.is_empty else geom


def mask_to_profiles(
    mask: np.ndarray, opts: VectorizeOptions | None = None
) -> VectorizeResult:
    opts = opts or VectorizeOptions()
    height, width = mask.shape[:2]
    total_area = float(width * height)
    target = opts.canvas_width_mm
    if target is not None and (not math.isfinite(target) or target <= 0):
        raise PipelineError(ErrorCode.VECTORIZATION_FAILED, "Anchura no válida.", stage="scale")
    scale = target / width if target is not None else 1.0

    def resolution_error():
        return PipelineError(
            ErrorCode.VECTORIZATION_FAILED,
            "La escala pierde geometría al redondear a 0,001 mm. Aumenta la anchura del lienzo.",
            stage="scale",
        )

    if min(round(width * scale, 3), round(height * scale, 3)) <= 0:
        raise resolution_error()

    contours, hierarchy = cv2.findContours(
        mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
    )
    profiles: list[Profile] = []
    warnings: list[SpecWarning] = []
    outer_n = hole_n = 0

    for idx, contour in enumerate(contours):
        area = cv2.contourArea(contour)
        is_hole = hierarchy is not None and hierarchy[0][idx][3] != -1

        if area >= opts.max_area_fraction * total_area:
            warnings.append(
                SpecWarning(code=WARN_FRAME_CONTOUR,
                            message="Contorno del tamano del lienzo; ignorado.")
            )
            continue
        if area < opts.min_area_px:
            warnings.append(
                SpecWarning(code=WARN_TINY_AREA,
                            message=f"Contorno de {area:.0f}px ignorado por ruido.")
            )
            continue

        if is_hole:
            hole_n += 1
            pid, role = f"hole_{hole_n}", "hole"
        else:
            outer_n += 1
            pid, role = f"outer_{outer_n}", "outer"

        epsilon = opts.approx_epsilon_ratio * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)

        if (
            opts.detect_circles
            and len(approx) >= opts.min_circle_points
            and _circularity(contour) >= opts.circularity_threshold
        ):
            (cx, cy), radius = cv2.minEnclosingCircle(contour)
            if round(radius * scale, 3) <= 0:
                raise resolution_error()
            profiles.append(CircleProfile(
                id=pid, role=role,
                cx=round(cx * scale, 3),
                cy=round(cy * scale, 3),
                r=round(radius * scale, 3),
            ))
            continue

        pts = approx.reshape(-1, 2)
        if len(pts) < 3:
            warnings.append(SpecWarning(
                code=WARN_DEGENERATE, profile_id=pid,
                message="Contorno con menos de 3 vertices; descartado."))
            continue

        poly = Polygon(pts)
        if not poly.is_valid:
            warnings.append(SpecWarning(
                code=WARN_SELF_INTERSECTION, profile_id=pid,
                message="Contorno con auto-interseccion; corregido automaticamente."))
            poly = _largest_polygon(poly.buffer(0))
            if poly is None:
                continue

        poly = poly.simplify(opts.simplify_tolerance, preserve_topology=True)
        coords = list(poly.exterior.coords)[:-1]  # el ultimo repite el primero
        if len(coords) < 3:
            warnings.append(SpecWarning(
                code=WARN_DEGENERATE, profile_id=pid,
                message="Contorno degenerado tras simplificar; descartado."))
            continue

        points = [(round(x * scale, 3), round(y * scale, 3)) for x, y in coords]
        if len(set(points)) != len(points) or not Polygon(points).is_valid:
            raise resolution_error()
        profiles.append(PolygonProfile(id=pid, role=role, closed=True, points=points))

    canvas = CanvasSpec(
        width=round(width * scale, 3),
        height=round(height * scale, 3),
    )
    return VectorizeResult(profiles=profiles, canvas=canvas, warnings=warnings)
