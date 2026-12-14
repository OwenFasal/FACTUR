# FACTUR

Aplicación de escritorio para crear facturas y recibos, guardar documentos localmente y exportarlos a PDF A4.

## Requisitos
- Windows 10/11 de 64 bits o macOS 14 (Sonoma) o superior
- Python 3.11 o superior

## Ejecutar en desarrollo en Windows

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Ejecutar en desarrollo en macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Crear el ejecutable en Windows

```powershell
pip install pyinstaller
pyinstaller --noconfirm --clean --windowed --name FACTUR --collect-all reportlab --collect-all PySide6 --add-data "app/assets/icons/factur-icon.png;app/assets/icons" main.py
```

El ejecutable se generará en `dist\FACTUR\FACTUR.exe` (modo carpeta, recomendado para esta primera versión).

## Crear la aplicación en macOS

Con el entorno virtual activado, ejecuta:

```bash
chmod +x scripts/build_mac.sh
./scripts/build_mac.sh
```

La aplicación se generará en `dist/FACTUR.app`. Arrástrala a la carpeta Aplicaciones de macOS para instalarla.

## Datos
- Windows: `%APPDATA%\FACTUR\factur.db`
- macOS: `~/Library/Application Support/FACTUR/factur.db`
- Linux: `~/.local/share/FACTUR/factur.db`

La base de datos se guarda fuera de la carpeta del programa para conservar los documentos al actualizar la aplicación.

## Sitio web

Sitio web de FACTUR: [https://owenfasal.github.io/FACTUR/](https://owenfasal.github.io/FACTUR/) · [archivos de la web](./website/).

La página de presentación está en `website/` y se despliega automáticamente con GitHub Pages.

## Actualizaciones

Desde FACTUR 1.0.1, la aplicación comprueba al iniciar si hay una versión estable más reciente publicada en GitHub. Si la encuentra, pregunta si quieres abrir la página de descargas. La descarga e instalación se realizan manualmente. Las versiones anteriores deben actualizarse manualmente una primera vez.

Las actualizaciones del programa se publican como versiones estables de GitHub. Para publicar una versión nueva, actualiza `APP_VERSION` en `app/version.py` y crea el tag correspondiente (por ejemplo, `v1.1.1`). GitHub Actions compila Windows y macOS y adjunta los paquetes a la versión.

## Estado actual — versión 1.1.0
- Interfaz renovada y adaptable con acciones principales siempre accesibles.
- Editor de facturas y recibos.
- Datos de emisor y cliente.
- Numeración sugerida y única para facturas y recibos.
- Historial local con búsqueda, exportación y eliminación.
- Importes localizados, validación de cantidades y total automático.
- Método de pago.
- Exportación PDF A4.
- Guardado local de documentos.
- Aviso al iniciar cuando hay una versión estable más reciente.

## Próximas mejoras
- Firma manuscrita mediante panel de dibujo.
- Edición de documentos guardados.
- Configuración de datos habituales del emisor.
- Plantillas visuales adicionales y validaciones fiscales.
