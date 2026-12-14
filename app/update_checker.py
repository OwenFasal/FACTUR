import json
import logging
import re

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

GITHUB_RELEASE_API = "https://api.github.com/repos/OwenFasal/FACTUR/releases/latest"
RELEASES_URL = "https://github.com/OwenFasal/FACTUR/releases/latest"
VERSION_PATTERN = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$", re.IGNORECASE)


def parse_version(version):
    match = VERSION_PATTERN.fullmatch(version)
    if not match:
        raise ValueError(f"Unsupported version format: {version}")
    return tuple(int(part) for part in match.groups())


def newer_version(current_version, latest_version):
    if parse_version(latest_version) > parse_version(current_version):
        return latest_version.removeprefix("v")
    return None


class UpdateChecker(QObject):
    update_available = Signal(str)

    def __init__(self, current_version, parent=None):
        super().__init__(parent)
        self.current_version = current_version
        self.network = QNetworkAccessManager(self)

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
            logging.warning("No se pudo comprobar si hay actualizaciones: %s", reply.errorString())
            reply.deleteLater()
            return

        try:
            release = json.loads(bytes(reply.readAll()).decode("utf-8"))
            latest_version = release["tag_name"]
            if not isinstance(latest_version, str):
                raise ValueError("The latest release tag is not a string")
            available_version = newer_version(self.current_version, latest_version)
        except (KeyError, TypeError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            logging.warning("La respuesta de actualización de FACTUR no es válida: %s", error)
            reply.deleteLater()
            return

        reply.deleteLater()
        if available_version is not None:
            self.update_available.emit(available_version)
