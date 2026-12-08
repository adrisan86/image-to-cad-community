"""CLI de vectorización local. No requiere red, claves ni servidor."""
import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw

from image_worker import PipelineOptions, vectorize_image
from image_worker.vectorize import VectorizeOptions
from sketchspec import PipelineError


def positive_finite(value):
    n = float(value)
    if not math.isfinite(n) or not 1e-3 <= n <= 1e6:
        raise argparse.ArgumentTypeError("Usa una anchura positiva y finita (mm).")
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="Generar y vectorizar un dibujo sintético")
    source.add_argument("--input", type=Path, help="PNG/JPG/WEBP/BMP o familia PNM, local")
    parser.add_argument("--output", required=True, type=Path, help="Carpeta nueva de salida")
    parser.add_argument("--width-mm", type=positive_finite, help="Anchura de todo el lienzo")
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("La salida debe ser una carpeta nueva (no se sobrescribe).")
    image_path = args.input
    try:
        # A temporary input is needed only for a generated demo image.
        from tempfile import TemporaryDirectory

        with TemporaryDirectory(prefix="imagecad-") as workdir:
            if args.demo:
                image_path = Path(workdir) / "demo.png"
                image = Image.new("L", (500, 300), 255)
                draw = ImageDraw.Draw(image)
                draw.rectangle((50, 50, 450, 250), fill=0)
                for x in (110, 390):
                    for y in (105, 195):
                        draw.ellipse((x - 22, y - 22, x + 22, y + 22), fill=255)
                image.save(image_path)
            result = vectorize_image(str(image_path), PipelineOptions(
                vectorize=VectorizeOptions(canvas_width_mm=args.width_mm)
            ))
            args.output.mkdir()
            (args.output / "profile.svg").write_text(result.svg, encoding="utf-8")
            (args.output / "sketchspec.json").write_text(
                result.sketchspec.model_dump_json(indent=2) + "\n", encoding="utf-8"
            )
            if args.demo:
                (args.output / "demo.png").write_bytes(image_path.read_bytes())
        print(f"{len(result.sketchspec.outer_profiles())} contorno(s); {len(result.sketchspec.holes())} agujero(s).")
        for warning in result.warnings:
            print(f"Aviso {warning.code}: {warning.message}")
    except (PipelineError, OSError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
