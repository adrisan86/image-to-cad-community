# Image to CAD Community

Convierte el dibujo plano de una pieza en un perfil vectorial **SVG editable** y su representación estructurada **SketchSpec JSON**. Conserva los contornos exteriores y los agujeros como geometrías separadas. Está pensada para bocetos con un fondo uniforme y buen contraste, no para reconstruir una pieza en 3D a partir de una foto.

## Probar la demostración

Requiere Python 3.11+ y una conexión a internet solo para instalar dependencias. Después funciona en local sin cuenta, claves, servidor ni subidas de archivos.

```bash
git clone https://github.com/adrisan86/image-to-cad-community.git
cd image-to-cad-community
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m image_worker --demo --output demo-out --width-mm 100
```

En PowerShell: usa `py -3 -m venv .venv` y activa con `.venv\Scripts\Activate.ps1`, o ejecuta los comandos de Python por medio de `.venv\Scripts\python.exe`. No hace falta Docker.

La demo genera una placa sintética con cuatro agujeros. Abre `demo-out/profile.svg` en el navegador o en tu editor vectorial. `demo-out/sketchspec.json` guarda la geometría y los avisos; `demo-out/demo.png` es el dibujo sintético de entrada. El dibujo no representa una pieza real.

```bash
python -m image_worker --input mi-imagen.png --output mi-perfil --width-mm 120
```

La ruta de salida debe ser una carpeta nueva: no se modifican archivos existentes. `--width-mm` es la anchura del lienzo completo, **incluidos sus márgenes**, no la medida de la pieza. Sin ese argumento, 1 píxel equivale a 1 mm. La entrada está limitada a 25 MiB y 16 megapíxeles. Revisa las medidas, tolerancias y radios antes de fabricar nada.

### Preparar el dibujo

- Exporta las líneas oscuras sobre un fondo claro o transparente. Las transparencias se componen sobre blanco. Para un trazado blanco usa un fondo oscuro opaco.
- Si la foto tiene orientación EXIF, el programa la aplica antes de calcular la escala. Por ejemplo, una imagen vertical de 100 × 200 píxeles con `--width-mm 50` produce un lienzo de 50 × 100 mm.
- La salida redondea las coordenadas a 0,001 mm. Si el redondeo anula un radio, colapsa vértices o genera un polígono inválido, el programa indica que hay que revisar la escala y termina antes de escribir los archivos. Esta precisión de escritura no garantiza la precisión física del dibujo.

### Abrir el perfil en FreeCAD

Importa `profile.svg` como **geometría**, no como dibujo, con el importador SVG de tu instalación de FreeCAD. Comprueba la escala y transforma los contornos en caras o en un croquis si necesitas editar, unir o extruir. Los agujeros son contornos separados; revisa que queden sustraídos de la cara. Guarda como `.FCStd` desde FreeCAD. Esta edición **no automatiza** FreeCAD, STEP, STL, reconocimiento 3D ni generación desde texto.

## Qué hace por dentro

1. Prepara la imagen en escala de grises y separa el primer plano del fondo.
2. Usa la jerarquía de contornos para distinguir bordes exteriores y agujeros; simplifica los polígonos y reconoce contornos suficientemente circulares.
3. Valida la geometría mediante SketchSpec y exporta un SVG compuesto por trazados simples, círculos o rectángulos.

## Pruebas

```bash
python -m pip install '.[dev]'
python -m pytest -q
```

Las pruebas generan sus propias imágenes: rectángulo, círculo, anillo, placa y fondo vacío. También verifican orientación EXIF, transparencias, escalado, entradas rechazadas y funcionamiento de la CLI. El exportador de SketchSpec conserva los polígonos abiertos como trazos sin relleno.

## Alcance y créditos

Edición pública del núcleo de vectorización de **Imagen a CAD**, proyecto de Adrián Sanchis. No distribuye el backend, los monitores, los despliegues ni los datos del proyecto original. OpenCV, NumPy, Shapely, Pillow y Pydantic se instalan por separado y mantienen sus propias licencias. No se añade una licencia de redistribución general a esta edición.
