"""Fixtures: imagenes sinteticas con geometria conocida."""

import cv2
import numpy as np
import pytest


@pytest.fixture
def rect_image(tmp_path):
    """Rectangulo negro sobre fondo blanco."""
    img = np.full((300, 400), 255, np.uint8)
    cv2.rectangle(img, (80, 60), (320, 240), 0, -1)
    path = tmp_path / "rect.png"
    cv2.imwrite(str(path), img)
    return str(path)


@pytest.fixture
def circle_image(tmp_path):
    """Disco negro sobre fondo blanco."""
    img = np.full((400, 400), 255, np.uint8)
    cv2.circle(img, (200, 200), 140, 0, -1)
    path = tmp_path / "circle.png"
    cv2.imwrite(str(path), img)
    return str(path)


@pytest.fixture
def donut_image(tmp_path):
    """Disco con agujero circular concentrico."""
    img = np.full((400, 400), 255, np.uint8)
    cv2.circle(img, (200, 200), 150, 0, -1)
    cv2.circle(img, (200, 200), 55, 255, -1)
    path = tmp_path / "donut.png"
    cv2.imwrite(str(path), img)
    return str(path)


@pytest.fixture
def inverted_rect_image(tmp_path):
    """Rectangulo blanco sobre fondo negro (objeto claro)."""
    img = np.zeros((300, 400), np.uint8)
    cv2.rectangle(img, (90, 70), (310, 230), 255, -1)
    path = tmp_path / "inv_rect.png"
    cv2.imwrite(str(path), img)
    return str(path)


@pytest.fixture
def plate_with_holes_image(tmp_path):
    """Placa rectangular con cuatro agujeros: caso mecanico tipico."""
    img = np.full((300, 500), 255, np.uint8)
    cv2.rectangle(img, (50, 50), (450, 250), 0, -1)
    for cx, cy in [(110, 110), (390, 110), (110, 190), (390, 190)]:
        cv2.circle(img, (cx, cy), 22, 255, -1)
    path = tmp_path / "plate.png"
    cv2.imwrite(str(path), img)
    return str(path)


@pytest.fixture
def blank_image(tmp_path):
    """Imagen uniforme sin objeto."""
    img = np.full((200, 200), 255, np.uint8)
    path = tmp_path / "blank.png"
    cv2.imwrite(str(path), img)
    return str(path)
