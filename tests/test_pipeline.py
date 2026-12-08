import xml.etree.ElementTree as ET

import pytest

from sketchspec import ErrorCode, PipelineError, SketchSpec

from image_worker import PipelineOptions, vectorize_image
from image_worker.vectorize import VectorizeOptions


def test_rect_produces_one_outer_polygon(rect_image):
    result = vectorize_image(rect_image)
    spec = result.sketchspec
    assert len(spec.outer_profiles()) == 1
    assert spec.holes() == []
    outer = spec.outer_profiles()[0]
    assert outer.kind == "polygon"
    assert 4 <= len(outer.points) <= 6


def test_circle_detected_as_circle(circle_image):
    result = vectorize_image(circle_image)
    outer = result.sketchspec.outer_profiles()[0]
    assert outer.kind == "circle"
    assert outer.r > 100


def test_donut_has_outer_and_hole(donut_image):
    spec = vectorize_image(donut_image).sketchspec
    assert len(spec.outer_profiles()) == 1
    assert len(spec.holes()) == 1


def test_inverted_object_is_autodetected(inverted_rect_image):
    spec = vectorize_image(inverted_rect_image).sketchspec
    assert len(spec.outer_profiles()) == 1
    assert spec.outer_profiles()[0].kind == "polygon"


def test_plate_detects_four_holes(plate_with_holes_image):
    spec = vectorize_image(plate_with_holes_image).sketchspec
    assert len(spec.outer_profiles()) == 1
    assert len(spec.holes()) == 4
    assert all(h.kind == "circle" for h in spec.holes())


def test_result_sketchspec_validates(rect_image):
    spec = vectorize_image(rect_image).sketchspec
    # Round-trip por el validador: el artefacto es un SketchSpec legal.
    SketchSpec.model_validate(spec.model_dump())
    assert spec.source_type == "image"


def test_svg_is_wellformed_xml(plate_with_holes_image):
    svg = vectorize_image(plate_with_holes_image).svg
    root = ET.fromstring(svg)  # no debe lanzar
    assert root.tag.endswith("svg")
    assert root.get("viewBox") is not None


def test_canvas_scaling_to_mm(rect_image):
    opts = PipelineOptions(vectorize=VectorizeOptions(canvas_width_mm=200.0))
    spec = vectorize_image(rect_image, opts).sketchspec
    assert spec.canvas.width == pytest.approx(200.0, abs=0.01)
    assert spec.canvas.height == pytest.approx(150.0, abs=0.5)


def test_blank_image_raises_vectorization_failed(blank_image):
    with pytest.raises(PipelineError) as exc:
        vectorize_image(blank_image)
    assert exc.value.code == ErrorCode.VECTORIZATION_FAILED


def test_unsupported_extension_raises(tmp_path):
    bad = tmp_path / "notes.txt"
    bad.write_text("esto no es una imagen")
    with pytest.raises(PipelineError) as exc:
        vectorize_image(str(bad))
    assert exc.value.code == ErrorCode.UNSUPPORTED_FILE_TYPE


def test_corrupt_image_raises(tmp_path):
    fake = tmp_path / "fake.png"
    fake.write_bytes(b"PNG-no-de-verdad")
    with pytest.raises(PipelineError) as exc:
        vectorize_image(str(fake))
    assert exc.value.code == ErrorCode.UNSUPPORTED_FILE_TYPE

