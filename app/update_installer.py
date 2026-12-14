import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InstallTarget:
    system: str
    path: Path


class UpdateInstallError(RuntimeError):
    pass


WINDOWS_UPDATE_SCRIPT = r"""
param(
    [int]$ProcessId,
    [int]$ParentProcessId,
    [string]$TargetExe,
    [string]$DownloadedExe,
    [string]$ScriptPath
)

$ErrorActionPreference = "Stop"
$StagedExe = "$TargetExe.factur-update"
$BackupExe = "$TargetExe.factur-backup"

try {
    foreach ($Id in @($ProcessId, $ParentProcessId)) {
        if ($Id -gt 0 -and $Id -ne $PID) {
            while (Get-Process -Id $Id -ErrorAction SilentlyContinue) {
                Start-Sleep -Milliseconds 250
            }
        }
    }

    Copy-Item -LiteralPath $DownloadedExe -Destination $StagedExe -Force
    if (Test-Path -LiteralPath $BackupExe) {
        Remove-Item -LiteralPath $BackupExe -Force
    }
    Move-Item -LiteralPath $TargetExe -Destination $BackupExe
    try {
        Move-Item -LiteralPath $StagedExe -Destination $TargetExe
        Start-Process -FilePath $TargetExe
    }
    catch {
        if (Test-Path -LiteralPath $TargetExe) {
            Remove-Item -LiteralPath $TargetExe -Force
        }
        if (Test-Path -LiteralPath $BackupExe) {
            Move-Item -LiteralPath $BackupExe -Destination $TargetExe
        }
        throw
    }
    if (Test-Path -LiteralPath $BackupExe) {
        Remove-Item -LiteralPath $BackupExe -Force
    }
}
catch {
    $FailureMessage = $_.Exception.Message
    if (-not (Test-Path -LiteralPath $TargetExe) -and
        (Test-Path -LiteralPath $BackupExe)) {
        Move-Item -LiteralPath $BackupExe -Destination $TargetExe
    }
    try {
        Add-Type -AssemblyName System.Windows.Forms
        [System.Windows.Forms.MessageBox]::Show(
            "FACTUR no pudo completar la actualización. La versión anterior se conservará.`n`n$FailureMessage",
            "Actualización de FACTUR",
            [System.Windows.Forms.MessageBoxButtons]::OK,
            [System.Windows.Forms.MessageBoxIcon]::Warning
        ) | Out-Null
    }
    catch {}
}
finally {
    foreach ($Path in @($DownloadedExe, $StagedExe, $ScriptPath)) {
        if (Test-Path -LiteralPath $Path) {
            Remove-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
        }
    }
}
"""


MAC_UPDATE_SCRIPT = r"""#!/bin/sh
set -eu

APP_PATH="$1"
DOWNLOAD_PATH="$2"
APP_PID="$3"
SCRIPT_PATH="$4"
TEMP_DIR="$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/factur-update.XXXXXX")"
MOUNT_POINT="$TEMP_DIR/mount"
STAGED_APP="${APP_PATH%/*}/.FACTUR-update-$$.app"
BACKUP_APP="${APP_PATH}.factur-backup"
MOUNTED=0
SUCCESS=0
mkdir -p "$MOUNT_POINT"

show_error() {
    /usr/bin/osascript -e 'display alert "FACTUR no pudo completar la actualización. La versión anterior se conservará. Comprueba los permisos de la app e inténtalo de nuevo." as warning' >/dev/null 2>&1 || true
}

cleanup() {
    if [ "$MOUNTED" -eq 1 ]; then
        /usr/bin/hdiutil detach "$MOUNT_POINT" >/dev/null 2>&1 || true
    fi
    if [ "$SUCCESS" -eq 0 ] && [ -d "$BACKUP_APP" ]; then
        /bin/rm -rf "$APP_PATH"
        /bin/mv "$BACKUP_APP" "$APP_PATH"
    fi
    /bin/rm -rf "$STAGED_APP" "$TEMP_DIR"
    /bin/rm -f "$DOWNLOAD_PATH" "$SCRIPT_PATH"
    if [ "$SUCCESS" -eq 0 ]; then
        show_error
    fi
}
trap cleanup EXIT

while /bin/kill -0 "$APP_PID" 2>/dev/null; do
    /bin/sleep 0.25
done

/usr/bin/hdiutil attach -nobrowse -readonly -mountpoint "$MOUNT_POINT" "$DOWNLOAD_PATH" >/dev/null
MOUNTED=1
/usr/bin/ditto "$MOUNT_POINT/FACTUR.app" "$STAGED_APP"
if /usr/bin/xattr -p com.apple.quarantine "$APP_PATH" >/dev/null 2>&1; then
    QUARANTINE_VALUE="$(/usr/bin/xattr -p com.apple.quarantine "$APP_PATH")"
    /usr/bin/xattr -w com.apple.quarantine "$QUARANTINE_VALUE" "$STAGED_APP"
fi
/usr/bin/hdiutil detach "$MOUNT_POINT" >/dev/null
MOUNTED=0

if [ -e "$BACKUP_APP" ]; then
    /bin/rm -rf "$BACKUP_APP"
fi
/bin/mv "$APP_PATH" "$BACKUP_APP"
/bin/mv "$STAGED_APP" "$APP_PATH"
/usr/bin/open "$APP_PATH"
SUCCESS=1
/bin/rm -rf "$BACKUP_APP"
"""


def _check_writable(directory):
    try:
        with tempfile.NamedTemporaryFile(dir=directory, prefix=".factur-update-check-"):
            pass
    except OSError as error:
        message = "No tienes permiso para modificar la aplicación instalada."
        if sys.platform == "darwin":
            message += (
                " En Mac, mueve FACTUR a una carpeta escribible como Aplicaciones "
                "de tu usuario."
            )
        raise UpdateInstallError(message) from error


def get_install_target():
    if not getattr(sys, "frozen", False):
        raise UpdateInstallError(
            "La actualización automática solo está disponible en la aplicación instalada."
        )

    executable = Path(sys.executable).resolve()
    if sys.platform == "win32":
        target = executable
        system = "Windows"
    elif sys.platform == "darwin":
        app_bundle = next(
            (parent for parent in executable.parents if parent.suffix == ".app"),
            None,
        )
        if app_bundle is None:
            raise UpdateInstallError("No se pudo localizar el paquete de FACTUR para Mac.")
        target = app_bundle
        system = "Darwin"
    else:
        raise UpdateInstallError("La actualización automática no está disponible en este sistema.")

    if not target.exists():
        raise UpdateInstallError(f"No se encontró la aplicación instalada: {target}")
    _check_writable(target.parent)
    return InstallTarget(system=system, path=target)


def start_update(download_path, install_target):
    download = Path(download_path)
    if not download.is_file():
        raise UpdateInstallError("No se encontró el paquete de actualización descargado.")

    if install_target.system == "Windows":
        _start_windows_update(download, install_target.path)
    elif install_target.system == "Darwin":
        _start_mac_update(download, install_target.path)
    else:
        raise UpdateInstallError("Sistema operativo no compatible con la actualización.")


def _start_windows_update(download, target):
    descriptor, script_path = tempfile.mkstemp(
        prefix="FACTUR-update-", suffix=".ps1", text=True
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as script_file:
            script_file.write(WINDOWS_UPDATE_SCRIPT)
        powershell = shutil.which("powershell.exe") or "powershell.exe"
        subprocess.Popen(
            [
                powershell,
                "-NoProfile",
                "-NonInteractive",
                "-WindowStyle",
                "Hidden",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                script_path,
                "-ProcessId",
                str(os.getpid()),
                "-ParentProcessId",
                str(os.getppid()),
                "-TargetExe",
                str(target),
                "-DownloadedExe",
                str(download),
                "-ScriptPath",
                script_path,
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except OSError as error:
        try:
            os.unlink(script_path)
        except FileNotFoundError:
            pass
        raise UpdateInstallError(f"No se pudo iniciar el actualizador de Windows: {error}") from error


def _start_mac_update(download, target):
    descriptor, script_path = tempfile.mkstemp(
        prefix="FACTUR-update-", suffix=".sh", text=True
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as script_file:
            script_file.write(MAC_UPDATE_SCRIPT)
        os.chmod(script_path, 0o700)
        subprocess.Popen(
            ["/bin/sh", script_path, str(target), str(download), str(os.getpid()), script_path],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as error:
        try:
            os.unlink(script_path)
        except FileNotFoundError:
            pass
        raise UpdateInstallError(f"No se pudo iniciar el actualizador de Mac: {error}") from error
