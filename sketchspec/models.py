"""SketchSpec: especificacion intermedia canonica del MVP imagen-a-cad.

Tanto el pipeline de imagen como el de prompt convergen en este artefacto.
De aqui se derivan el SVG editable y el documento FreeCAD.
"""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field

Units = Literal["mm", "cm", "in"]
SourceType = Literal["image", "prompt", "hybrid"]
ProfileRole = Literal["outer", "hole"]

Point = tuple[float, float]


class CanvasSpec(BaseModel):
    """Lienzo de trabajo en unidades reales (no pixeles)."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    width: float = Field(gt=0)
    height: float = Field(gt=0)


class _ProfileBase(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    id: str = Field(min_length=1)
    role: ProfileRole = "outer"
    closed: bool = True


class PolygonProfile(_ProfileBase):
    kind: Literal["polygon"] = "polygon"
    points: list[Point] = Field(min_length=2)

    def is_degenerate(self) -> bool:
        return self.closed and len(self.points) < 3


class CircleProfile(_ProfileBase):
    kind: Literal["circle"] = "circle"
    closed: Literal[True] = True
    cx: float
    cy: float
    r: float = Field(gt=0)


class RectProfile(_ProfileBase):
    kind: Literal["rect"] = "rect"
    closed: Literal[True] = True
    x: float
    y: float
    width: float = Field(gt=0)
    height: float = Field(gt=0)


Profile = Annotated[
    Union[PolygonProfile, CircleProfile, RectProfile],
    Field(discriminator="kind"),
]


class Operations(BaseModel):
    """Sugerencias de operaciones CAD. La extrusion es opcional en el MVP."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    suggested_extrusion_mm: float | None = Field(default=None, gt=0)


class SpecWarning(BaseModel):
    """Aviso topologico/geometrico no fatal. El usuario decide si corrige."""

    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    profile_id: str | None = None


class SketchSpec(BaseModel):
    """Especificacion intermedia validable. Es el contrato entre pipelines y CAD."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    version: Literal["1.0"] = "1.0"
    units: Units = "mm"
    source_type: SourceType
    canvas: CanvasSpec
    profiles: list[Profile] = Field(min_length=1)
    operations: Operations = Field(default_factory=Operations)
    warnings: list[SpecWarning] = Field(default_factory=list)

    def outer_profiles(self) -> list[Profile]:
        return [p for p in self.profiles if p.role == "outer"]

    def holes(self) -> list[Profile]:
        return [p for p in self.profiles if p.role == "hole"]

