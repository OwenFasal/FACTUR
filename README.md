# FACTUR

Aplicación de escritorio para crear facturas y recibos, guardar documentos localmente y exportarlos a PDF A4.

## Requisitos
- Windows 10/11 de 64 bits o macOS 13 (Ventura) o superior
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
pyinstaller --noconfirm --clean --windowed --name FACTUR --collect-all reportlab --collect-all PySide6 main.py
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

La página de presentación se encuentra en `website/` y puede desplegarse automáticamente con GitHub Pages.

## Estado actual
Primera versión funcional de base:
- Editor de facturas y recibos.
- Datos de emisor y cliente.
- Líneas de concepto, cantidad y precio.
- IVA configurable y total automático.
- Método de pago.
- Exportación PDF A4.
- Guardado local de documentos.

## Próximas mejoras
- Firma manuscrita mediante panel de dibujo.
- Historial y búsqueda de documentos.
- Edición de documentos guardados.
- Configuración de datos habituales del emisor.
- Plantillas visuales adicionales y validaciones fiscales.
