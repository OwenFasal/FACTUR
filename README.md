# FACTUR

Aplicación de escritorio para crear facturas y recibos, conservar un historial local y exportar documentos profesionales a PDF A4.

## Requisitos

- Windows 10/11 de 64 bits o macOS 14 (Sonoma) o superior (Intel y Apple Silicon)
- Python 3.11 o superior para ejecutar desde el código fuente

## Ejecutar en desarrollo

### Windows

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

### macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Crear aplicaciones

### Windows

Con el entorno virtual activado:

```powershell
pyinstaller --noconfirm --clean --onefile --windowed --name FACTUR --icon app/assets/icons/factur-icon.ico --collect-all reportlab --add-data "app/assets/icons/factur-icon.png;app/assets/icons" --add-data "app/assets/icons/chevron-down.png;app/assets/icons" main.py
```

El ejecutable listo para abrir se genera en `dist\FACTUR.exe`.

### macOS

Con el entorno virtual activado:

```bash
chmod +x scripts/build_mac.sh
./scripts/build_mac.sh
```

El script genera un DMG para la arquitectura del Mac que realiza la compilación. Abre el DMG y arrastra FACTUR a Aplicaciones. Este comando local crea un paquete de desarrollo sin notarizar; los DMG públicos Intel y Apple Silicon se generan mediante la publicación firmada de GitHub Actions.

## Firma y publicación para macOS

Gatekeeper puede bloquear una aplicación que no esté firmada y notarizada. La firma Developer ID y la notarización permiten a macOS verificar el desarrollador y el paquete. Al abrir una descarga por primera vez, macOS puede mostrar su propio aviso de confirmación; FACTUR no puede forzar ni personalizar el texto exacto de ese diálogo. Antes de publicar una etiqueta de versión, configura estos secretos en **Settings → Secrets and variables → Actions** del repositorio:

- `MACOS_CERTIFICATE_P12_BASE64`: certificado Developer ID Application exportado como `.p12` y codificado en Base64
- `MACOS_CERTIFICATE_PASSWORD`: contraseña del `.p12`
- `APPLE_ID`: Apple ID asociado al programa Apple Developer
- `APPLE_APP_SPECIFIC_PASSWORD`: contraseña específica para la notarización
- `APPLE_TEAM_ID`: identificador del equipo Apple Developer

La acción de publicación valida el certificado, firma la aplicación, crea un DMG nativo para Intel y otro para Apple Silicon, los envía a notarizar y adjunta los tickets antes de publicar. No añadas certificados ni contraseñas al repositorio ni los compartas en incidencias. La versión 1.4.0 incluye paquetes experimentales de Mac sin firma ni notarización de Apple; Gatekeeper podría advertir o impedir que se abran. No se puede garantizar que macOS muestre un aviso concreto.

## Datos e historial

Las facturas guardadas se conservan en una base de datos SQLite local:

- Windows: `%APPDATA%\FACTUR\factur.db`
- macOS: `~/Library/Application Support/FACTUR/factur.db`
- Linux: `~/.local/share/FACTUR/factur.db`

Desde **Historial** puedes buscar por número, tipo, fecha o cliente, consultar los datos completos de una factura, volver a exportarla a PDF o eliminarla. La base de datos permanece fuera de la carpeta de la aplicación para conservarla al actualizar; puedes incluirla en tu propia copia de seguridad.

Al guardar un documento o crear su PDF para exportar o imprimir, FACTUR también lo archiva automáticamente en Historial. Las nuevas facturas usan la fecha actual, IVA al 0 % y numeración anual consecutiva (`2026 001`, `2026 002`, etc.). Puedes guardar y reutilizar perfiles de emisor y cliente y conceptos con cantidad y precio.

## Sitio web

Sitio web de FACTUR: [https://owenfasal.github.io/FACTUR/](https://owenfasal.github.io/FACTUR/) · [archivos de la web](./website/).

La página de presentación está en `website/` y se despliega automáticamente con GitHub Pages. Los botones de descarga buscan el `.exe` y los DMG para Intel y Apple Silicon de la última publicación estable.

## Actualizaciones y publicación

Al iniciar, FACTUR comprueba si hay una versión estable más reciente publicada en GitHub. Si la encuentra, puedes aceptar la actualización y FACTUR descarga el paquete de tu sistema, verifica su tamaño y SHA-256, reemplaza la aplicación y la vuelve a abrir. La versión instalada debe estar en una carpeta donde tu usuario tenga permiso de escritura; si no, FACTUR ofrece abrir la página de descargas. En Mac, Gatekeeper puede advertir o impedir la apertura porque los DMG actuales no están firmados ni notarizados. La versión publicada 1.3.0 no podía instalar actualizaciones por sí sola, así que quienes aún la usen tendrán que descargar manualmente la primera versión con actualizador integrado.

Para publicar una versión:

1. Actualiza `APP_VERSION` en `app/version.py`.
2. Comprueba que el tag coincida exactamente con esa versión (por ejemplo, `v1.4.0`).
3. Asegúrate de que están configurados los secretos de firma de macOS.
4. Crea y sube el tag. GitHub Actions prueba, compila y publica `FACTUR.exe`, `FACTUR-mac-arm64.dmg` y `FACTUR-mac-x86_64.dmg`.

Las versiones anteriores a 1.0.1 deben actualizarse manualmente una primera vez para recibir avisos de nuevas versiones.

## Versión 1.4.0 — actualizaciones integradas

- Aviso al iniciar cuando hay una nueva versión estable.
- Descarga automática del paquete para Windows o la arquitectura de Mac.
- Verificación del tamaño y del SHA-256 publicado por GitHub antes de instalar.
- Reemplazo y reinicio automáticos cuando la carpeta de la aplicación permite escritura; si no, ofrece la página oficial.
- La versión 1.3.0 requiere una descarga manual inicial para acceder a las actualizaciones integradas.
- En Mac los DMG continúan sin firma ni notarización de Apple; Gatekeeper puede bloquear una nueva versión.

## Versión 1.3.0 — Windows, Apple Silicon e Intel publicados

- Factura seleccionada por defecto, fecha actual, numeración anual consecutiva e IVA al 0 %.
- Presets locales para emisor, cliente y conceptos reutilizables.
- Guardado automático en Historial al guardar, exportar o preparar la impresión.
- Descargas directas de `FACTUR.exe` para Windows y DMG experimentales para Mac Apple Silicon e Intel.
- El DMG de Mac no tiene firma ni notarización de Apple.
- Icono FACTUR integrado en las ventanas y paquetes; icono macOS rediseñado.
- Historial local con búsqueda, consulta detallada, exportación y eliminación de documentos.
- Web renovada con funciones, flujo de trabajo, privacidad, preguntas frecuentes y efectos accesibles.
- Sin firma Developer ID, macOS puede mostrar avisos de Gatekeeper o impedir la apertura de los DMG.
