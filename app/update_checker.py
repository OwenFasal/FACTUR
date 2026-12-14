import hashlib
import json
import logging
import os
import platform
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

GITHUB_RELEASE_API = "https://api.github.com/repos/OwenFasal/FACTUR/releases/latest"
RELEASES_URL = "https://github.com/OwenFasal/FACTUR/releases/latest"
VERSION_PATTERN = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$", re.IGNORECASE)
SHA256_PATTERN = re.compile(r"^sha256:([a-f0-9]{64})$", re.IGNORECASE)
MAX_DOWNLOAD_BYTES = 500 * 1024 * 1024
ALLOWED_DOWNLOAD_HOSTS = ("github.com", "githubusercontent.com")


@dataclass(frozen=True)
class ReleaseUpdate:
    version: str
    asset_name: str
    download_url: str
    sha256: str
    size: int


def parse_version(version):
    match = VERSION_PATTERN.fullmatch(version)
    if not match:
        raise ValueError(f"Unsupported version format: {version}")
    return tuple(int(part) for part in match.groups())


def newer_version(current_version, latest_version):
    if parse_version(latest_version) > parse_version(current_version):
        return latest_version.lstrip("vV")
    return None


def _asset_name_for(system, machine):
    if system == "Windows":
        return "FACTUR.exe"
    if system != "Darwin":
        return None

    architecture = machine.lower()
    if architecture in {"arm64", "aarch64"}:
        suffix = "arm64"
    elif architecture in {"x86_64", "amd64"}:
        suffix = "x86_64"
    else:
        return None
    return re.compile(rf"^FACTUR-mac-{suffix}(?:-unsigned)?\.dmg$")


def find_release_update(current_version, release, system=None, machine=None):
    """Return a verified-release descriptor for this machine, if one is newer."""
    if not isinstance(release, dict):
        raise ValueError("The latest release response must be an object")

    latest_version = release.get("tag_name")
    if not isinstance(latest_version, str):
        raise ValueError("The latest release has no valid tag")
    available_version = newer_version(current_version, latest_version)
    if available_version is None:
        return None

    asset_selector = _asset_name_for(
        system or platform.system(), machine or platform.machine()
    )
    if asset_selector is None:
        logging.info("No automatic updater package is available for this platform")
        return None

    assets = release.get("assets")
    if not isinstance(assets, list):
        raise ValueError("The latest release has no valid asset list")
    asset = next(
        (
            candidate
            for candidate in assets
            if isinstance(candidate, dict)
            and (
                candidate.get("name") == asset_selector
                if isinstance(asset_selector, str)
                else isinstance(candidate.get("name"), str)
                and asset_selector.fullmatch(candidate["name"])
            )
        ),
        None,
    )
    if asset is None:
        logging.warning("No compatible FACTUR update package was found")
        return None

    name = asset["name"]
    url = asset.get("browser_download_url")
    parsed_url = urlparse(url) if isinstance(url, str) else None
    if (
        parsed_url is None
        or parsed_url.scheme != "https"
        or parsed_url.hostname != "github.com"
        or not parsed_url.path.startswith("/OwenFasal/FACTUR/releases/download/")
    ):
        raise ValueError("The update package URL is not a trusted FACTUR release URL")

    digest_match = SHA256_PATTERN.fullmatch(asset.get("digest", ""))
    if digest_match is None:
        raise ValueError("The update package has no valid SHA-256 digest")
    size = asset.get("size")
    if not isinstance(size, int) or isinstance(size, bool) or not 0 < size <= MAX_DOWNLOAD_BYTES:
        raise ValueError("The update package size is invalid")

    return ReleaseUpdate(
        version=available_version,
        asset_name=name,
        download_url=url,
        sha256=digest_match.group(1).lower(),
        size=size,
    )


def _trusted_download_host(url):
    host = urlparse(url).hostname or ""
    return host == "github.com" or any(
        host.endswith(f".{allowed_host}") for allowed_host in ALLOWED_DOWNLOAD_HOSTS
    )


class UpdateChecker(QObject):
    update_available = Signal(object)
    download_progress = Signal(int, int)
    download_ready = Signal(str)
    download_failed = Signal(str)

    def __init__(self, current_version, parent=None):
        super().__init__(parent)
        self.current_version = current_version
        self.network = QNetworkAccessManager(self)
        self._download_reply = None
        self._download_timeout = None
        self._download_file = None
        self._download_path = None
        self._download_hash = None
        self._download_size = 0
        self._download_error = None

    def check(self):
        request = QNetworkRequest(QUrl(GITHUB_RELEASE_API))
        request.setRawHeader(b"Accept", b"application/vnd.github+json")
        request.setRawHeader(b"User-Agent", b"FACTUR-desktop")
        reply = self.network.get(request)

        timeout = QTimer(reply)
        timeout.setSingleShot(True)
        timeout.timeout.connect(reply.abort)
        timeout.start(5000)
        reply.finished.connect(lambda: self._handle_reply(reply, timeout))

    def _handle_reply(self, reply, timeout):
        timeout.stop()
        if reply.error() != QNetworkReply.NetworkError.NoError:
            logging.warning(
                "No se pudo comprobar si hay actualizaciones: %s", reply.errorString()
            )
            reply.deleteLater()
            return

        try:
            release = json.loads(bytes(reply.readAll()).decode("utf-8"))
            update = find_release_update(self.current_version, release)
        except (
            KeyError,
            TypeError,
            UnicodeDecodeError,
            json.JSONDecodeError,
            ValueError,
        ) as error:
            logging.warning("La respuesta de actualización de FACTUR no es válida: %s", error)
            reply.deleteLater()
            return

        reply.deleteLater()
        if update is not None:
            self.update_available.emit(update)

    def download(self, update):
        if self._download_reply is not None:
            raise RuntimeError("An update download is already in progress")

        descriptor, path = tempfile.mkstemp(
            prefix="FACTUR-update-", suffix=Path(update.asset_name).suffix
        )
        self._download_file = os.fdopen(descriptor, "wb")
        self._download_path = path
        self._download_hash = hashlib.sha256()
        self._download_size = 0
        self._download_error = None

        request = QNetworkRequest(QUrl(update.download_url))
        request.setRawHeader(b"User-Agent", b"FACTUR-desktop")
        request.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy,
        )
        reply = self.network.get(request)
        self._download_reply = reply
        reply.readyRead.connect(self._consume_download)
        reply.downloadProgress.connect(self.download_progress)

        timeout = QTimer(reply)
        timeout.setSingleShot(True)
        timeout.timeout.connect(reply.abort)
        timeout.start(10 * 60 * 1000)
        self._download_timeout = timeout
        reply.finished.connect(lambda: self._finish_download(reply, update))

    def cancel_download(self):
        if self._download_reply is not None:
            self._download_reply.abort()

    def _consume_download(self):
        reply = self._download_reply
        if reply is None or self._download_file is None:
            return

        chunk = bytes(reply.readAll())
        if not chunk:
            return
        self._download_size += len(chunk)
        if self._download_size > MAX_DOWNLOAD_BYTES:
            self._download_error = "La descarga supera el tamaño máximo permitido."
            reply.abort()
            return
        try:
            self._download_file.write(chunk)
        except OSError as error:
            self._download_error = f"No se pudo guardar la descarga: {error}"
            reply.abort()
            return
        self._download_hash.update(chunk)

    def _finish_download(self, reply, update):
        self._consume_download()
        if self._download_timeout is not None:
            self._download_timeout.stop()

        error = self._download_error
        if error is None and reply.error() != QNetworkReply.NetworkError.NoError:
            error = reply.errorString()
        if error is None and not _trusted_download_host(reply.url().toString()):
            error = "La descarga fue redirigida a un servidor no reconocido."
        if error is None and self._download_size != update.size:
            error = "El tamaño del paquete descargado no coincide con GitHub."
        if error is None and self._download_hash.hexdigest() != update.sha256:
            error = "La verificación SHA-256 del paquete ha fallado."

        path = self._download_path
        try:
            if self._download_file is not None:
                self._download_file.close()
        except OSError as close_error:
            error = error or f"No se pudo cerrar el archivo descargado: {close_error}"

        self._download_reply = None
        self._download_timeout = None
        self._download_file = None
        self._download_path = None
        self._download_hash = None
        self._download_size = 0
        reply.deleteLater()

        if error is not None:
            if path:
                try:
                    os.unlink(path)
                except FileNotFoundError:
                    pass
                except OSError as unlink_error:
                    logging.warning("No se pudo limpiar una descarga incompleta: %s", unlink_error)
            self.download_failed.emit(error)
        elif path is not None:
            self.download_ready.emit(path)
