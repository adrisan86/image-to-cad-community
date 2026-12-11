import json
import subprocess
import sys
import xml.etree.ElementTree as ET


def test_demo(tmp_path):
    out = tmp_path / "demo"
    command = [sys.executable, "-m", "image_worker", "--demo", "--output", str(out), "--width-mm", "100"]
    first = subprocess.run(command, capture_output=True, text=True, check=True)
    assert "1 contorno(s); 4 agujero(s)." in first.stdout
    spec = json.loads((out / "sketchspec.json").read_text())
    assert spec["canvas"] == {"width": 100.0, "height": 60.0}
    assert [p["role"] for p in spec["profiles"]].count("hole") == 4
    svg = ET.parse(out / "profile.svg").getroot()
    assert svg.get("width") == "100mm"
    assert (out / "demo.png").is_file()
    no_overwrite = subprocess.run(command, capture_output=True, text=True)
    assert no_overwrite.returncode != 0
    assert "no se sobrescribe" in no_overwrite.stderr


def test_file_input(tmp_path, rect_image):
    out = tmp_path / "design"
    subprocess.run([sys.executable, "-m", "image_worker", "--input", rect_image, "--output", str(out)],
                   check=True)
    assert (out / "profile.svg").is_file()
    assert not (out / "demo.png").exists()


def test_invalid_scale(tmp_path):
    no_output = tmp_path / "invalid"
    result = subprocess.run([sys.executable, "-m", "image_worker", "--demo", "--output",
                             str(no_output), "--width-mm", "nan"], capture_output=True)
    assert result.returncode != 0
    assert not no_output.exists()


def test_scale_error_never_leaves_partial_files(tmp_path):
    out = tmp_path / "invalid-scale"
    result = subprocess.run(
        [sys.executable, "-m", "image_worker", "--demo", "--output", str(out), "--width-mm", "0.001"],
        capture_output=True, text=True,
    )
    assert result.returncode == 1
    assert "0,001 mm" in result.stderr and "Traceback" not in result.stderr
    assert not out.exists()
