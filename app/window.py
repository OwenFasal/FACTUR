import json
import sqlite3
import sys
from datetime import date
from pathlib import Path
from reportlab.platypus.doctemplate import LayoutError
from PySide6.QtCore import Qt, QUrl, QSignalBlocker
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QComboBox, QDateEdit, QDoubleSpinBox, QTableWidget, QTableWidgetItem,
    QPushButton, QFrame, QTabWidget, QMessageBox, QFileDialog, QHeaderView,
    QAbstractItemView, QScrollArea, QInputDialog, QApplication, QProgressDialog
)
from app.styles import LIGHT_STYLE
from app.core.pdf_generator import export_pdf
from app.core.numbers import parse_localized_number
from app.core.storage import (
    delete_document, list_documents, list_presets, next_document_number,
    save_document_once, save_preset
)
from app.update_checker import RELEASES_URL, UpdateChecker
from app.update_installer import (
    UpdateInstallError, get_install_target, start_update
)
from app.version import APP_VERSION

ICON_DIRECTORY = Path(__file__).resolve().parent / "assets" / "icons"
ICON_PATH = ICON_DIRECTORY / (
    "factur-mac-icon.png" if sys.platform == "darwin" else "factur-icon.png"
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FACTUR — Gestión de documentos")
        self.resize(1240, 900)
        self.setMinimumSize(820, 650)
        icon_directory = ICON_DIRECTORY.as_posix()
        self.setStyleSheet(LIGHT_STYLE.replace("@ICON_DIR@", icon_directory))
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        self._number_is_custom = False
        self._documents = []
        self._build()
        self._update_progress = None
        self._update_target = None
        self.update_checker = None
        if getattr(sys, "frozen", False):
            self.update_checker = UpdateChecker(APP_VERSION, self)
            self.update_checker.update_available.connect(self._show_update_prompt)
            self.update_checker.download_progress.connect(self._update_download_progress)
            self.update_checker.download_ready.connect(self._apply_downloaded_update)
            self.update_checker.download_failed.connect(self._update_download_failed)
            self.update_checker.check()

    def _show_update_prompt(self, update):
        message = QMessageBox(self)
        message.setWindowTitle("Nueva versión disponible")
        message.setText(
            f"Hay una nueva versión disponible ({update.version}). "
            "¿Quieres actualizar ahora?"
        )
        update_button = message.addButton(
            "Sí, actualizar ahora", QMessageBox.ButtonRole.AcceptRole
        )
        message.addButton("Ahora no", QMessageBox.ButtonRole.RejectRole)
        message.exec()
        if message.clickedButton() == update_button:
            self._start_update_download(update)

    def _start_update_download(self, update):
        try:
            self._update_target = get_install_target()
        except UpdateInstallError as error:
            self._show_update_error(str(error), offer_release_page=True)
            return

        self._update_progress = QProgressDialog(
            "Descargando y verificando FACTUR…", "Cancelar", 0, 1000, self
        )
        self._update_progress.setWindowTitle("Actualización de FACTUR")
        self._update_progress.setWindowModality(Qt.WindowModality.WindowModal)
        self._update_progress.setMinimumDuration(0)
        self._update_progress.setAutoClose(False)
        self._update_progress.setAutoReset(False)
        self._update_progress.canceled.connect(self.update_checker.cancel_download)
        self._update_progress.show()
        try:
            self.update_checker.download(update)
        except (OSError, RuntimeError) as error:
            self._close_update_progress()
            self._show_update_error(
                f"No se pudo iniciar la descarga: {error}",
                offer_release_page=True,
            )

    def _update_download_progress(self, received, total):
        if self._update_progress is None:
            return
        if total > 0:
            self._update_progress.setValue(min(1000, int(received * 1000 / total)))
            self._update_progress.setLabelText(
                f"Descargando y verificando FACTUR… "
                f"{min(100, int(received * 100 / total))}%"
            )

    def _close_update_progress(self):
        if self._update_progress is not None:
            self._update_progress.close()
            self._update_progress.deleteLater()
            self._update_progress = None

    def _update_download_failed(self, error):
        was_canceled = (
            self._update_progress is not None and self._update_progress.wasCanceled()
        )
        self._close_update_progress()
        if not was_canceled:
            self._show_update_error(
                f"No se pudo descargar o verificar la actualización: {error}",
                offer_release_page=True,
            )

    def _apply_downloaded_update(self, path):
        self._close_update_progress()
        try:
            start_update(path, self._update_target)
        except UpdateInstallError as error:
            detail = str(error)
            try:
                Path(path).unlink(missing_ok=True)
            except OSError as cleanup_error:
                detail += f"\nNo se pudo borrar el paquete temporal: {cleanup_error}"
            self._show_update_error(detail, offer_release_page=True)
            return
        QApplication.quit()

    def _show_update_error(self, detail, offer_release_page=False):
        message = QMessageBox(self)
        message.setIcon(QMessageBox.Icon.Warning)
        message.setWindowTitle("No se pudo actualizar FACTUR")
        message.setText(detail)
        release_button = None
        if offer_release_page:
            release_button = message.addButton(
                "Abrir página de descargas", QMessageBox.ButtonRole.AcceptRole
            )
        message.addButton("Cerrar", QMessageBox.ButtonRole.RejectRole)
        message.exec()
        if message.clickedButton() == release_button:
            if not QDesktopServices.openUrl(QUrl(RELEASES_URL)):
                QMessageBox.warning(
                    self,
                    "No se pudo abrir la descarga",
                    f"Abre esta dirección en tu navegador: {RELEASES_URL}",
                )

    def panel(self, title, subtitle=None):
        frame = QFrame()
        frame.setObjectName("Panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(12)
        label = QLabel(title)
        label.setObjectName("PanelTitle")
        layout.addWidget(label)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("Muted")
            layout.addWidget(sub)
        return frame, layout

    def field(self, placeholder=""):
        w = QLineEdit()
        w.setPlaceholderText(placeholder)
        return w

    def _build(self):
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(28, 22, 28, 22)
        outer.setSpacing(12)

        top = QHBoxLayout()
        brand_widget = QWidget()
        brand_layout = QHBoxLayout(brand_widget)
        brand_layout.setContentsMargins(0, 0, 0, 0)
        brand_layout.setSpacing(9)
        brand_icon = QLabel()
        pixmap = QPixmap(str(ICON_PATH))
        brand_icon.setPixmap(
            pixmap.scaled(
                40,
                40,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        brand_layout.addWidget(brand_icon)
        brand = QLabel("FACTUR")
        brand.setObjectName("Brand")
        brand_layout.addWidget(brand)
        top.addWidget(brand_widget)
        top.addStretch()
        local = QLabel(f"●  DATOS LOCALES · v{APP_VERSION}")
        local.setObjectName("StorageStatus")
        top.addWidget(local)
        outer.addLayout(top)

        title = QLabel("Facturación clara, en menos pasos")
        title.setObjectName("PageTitle")
        outer.addWidget(title)
        subtitle = QLabel("Crea documentos profesionales, consulta tu historial y exporta a PDF A4.")
        subtitle.setObjectName("Muted")
        outer.addWidget(subtitle)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._editor(), "Nuevo documento")
        self.tabs.addTab(self._history_tab(), "Historial")
        outer.addWidget(self.tabs, 1)
        self.setCentralWidget(central)
        self.refresh_history()

    def _party_panel(self, title, category):
        frame, layout = self.panel(title)
        widgets = {}
        actions = QHBoxLayout()
        use_preset = QPushButton("Usar guardado")
        use_preset.setObjectName("Subtle")
        use_preset.clicked.connect(
            lambda _checked=False: self._load_party_preset(category, widgets)
        )
        save_preset_button = QPushButton("Guardar preset")
        save_preset_button.setObjectName("Subtle")
        save_preset_button.clicked.connect(
            lambda _checked=False: self._save_party_preset(category, widgets)
        )
        actions.addStretch()
        actions.addWidget(use_preset)
        actions.addWidget(save_preset_button)
        layout.addLayout(actions)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        fields = [
            ("Nombre / empresa", "name", "Nombre o empresa"),
            ("NIF / CIF", "nif", "NIF o CIF"),
            ("Dirección", "address", "Calle y ciudad"),
            ("Teléfono", "phone", "Teléfono de contacto"),
        ]
        for i, (label, key, placeholder) in enumerate(fields):
            lab = QLabel(label)
            lab.setObjectName("Muted")
            edit = self.field(placeholder)
            widgets[key] = edit
            row, column = divmod(i, 2)
            grid.addWidget(lab, row * 2, column)
            grid.addWidget(edit, row * 2 + 1, column)
        layout.addLayout(grid)
        return frame, widgets

    def _presets_for(self, category):
        try:
            return list_presets(category)
        except (sqlite3.Error, OSError, json.JSONDecodeError) as error:
            QMessageBox.critical(
                self, "No se pudieron cargar los presets", str(error)
            )
            return None

    def _refresh_item_preset_selector(self):
        presets = self._presets_for("concepto")
        self.item_preset_selector.clear()
        self.item_preset_selector.addItem("Conceptos guardados", None)
        if presets is None:
            self.item_preset_selector.setEnabled(False)
            return
        self.item_preset_selector.setEnabled(True)
        for preset in presets:
            self.item_preset_selector.addItem(preset["name"], preset)

    def _save_named_preset(self, category, payload):
        name, accepted = QInputDialog.getText(
            self, "Guardar preset", "Nombre para este preset:"
        )
        if not accepted:
            return
        name = name.strip()
        if not name:
            QMessageBox.warning(
                self, "Falta el nombre", "Escribe un nombre para guardar el preset."
            )
            return

        presets = self._presets_for(category)
        if presets is None:
            return
        existing = next(
            (preset for preset in presets if preset["name"].casefold() == name.casefold()),
            None,
        )
        if existing and QMessageBox.question(
            self,
            "Reemplazar preset",
            f"Ya existe «{existing['name']}». ¿Quieres reemplazarlo?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        ) != QMessageBox.StandardButton.Yes:
            return

        try:
            save_preset(category, name, payload)
        except (sqlite3.Error, OSError, ValueError) as error:
            QMessageBox.critical(
                self, "No se pudo guardar el preset", str(error)
            )
            return
        if category == "concepto":
            self._refresh_item_preset_selector()
            self.item_preset_selector.setCurrentText(name)
        QMessageBox.information(
            self, "Preset guardado", f"«{name}» está disponible en este equipo."
        )

    def _choose_preset(self, category, title):
        presets = self._presets_for(category)
        if presets is None:
            return None
        if not presets:
            QMessageBox.information(
                self, "No hay presets guardados", "Guarda un preset para poder seleccionarlo."
            )
            return None
        names = [preset["name"] for preset in presets]
        name, accepted = QInputDialog.getItem(
            self, title, "Selecciona un preset:", names, 0, False
        )
        if not accepted:
            return None
        return next((preset for preset in presets if preset["name"] == name), None)

    def _save_party_preset(self, category, fields):
        self._save_named_preset(
            category,
            {key: field.text().strip() for key, field in fields.items()},
        )

    def _load_party_preset(self, category, fields):
        title = "Seleccionar emisor" if category == "emisor" else "Seleccionar cliente"
        preset = self._choose_preset(category, title)
        if preset is None:
            return
        for key, field in fields.items():
            field.setText(str(preset["payload"].get(key, "")))

    def _save_selected_item_preset(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(
                self, "Selecciona una línea", "Selecciona el concepto que quieres guardar."
            )
            return
        description_item = self.table.item(row, 0)
        quantity_item = self.table.item(row, 1)
        price_item = self.table.item(row, 2)
        description = description_item.text().strip() if description_item else ""
        quantity = (
            parse_localized_number(quantity_item.text()) if quantity_item else None
        )
        price = parse_localized_number(price_item.text()) if price_item else None
        if not description or quantity is None or quantity <= 0 or price is None or price < 0:
            QMessageBox.warning(
                self,
                "Concepto incompleto",
                "Completa una descripción, cantidad y precio válidos antes de guardar el preset.",
            )
            return
        self._save_named_preset(
            "concepto",
            {"description": description, "quantity": quantity, "price": price},
        )

    def _apply_item_preset(self):
        preset = self.item_preset_selector.currentData()
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(
                self, "Selecciona una línea", "Selecciona la línea donde aplicar el preset."
            )
            return
        if not isinstance(preset, dict):
            QMessageBox.information(
                self, "Selecciona un preset", "Elige un concepto guardado primero."
            )
            return

        payload = preset["payload"]
        blocker = QSignalBlocker(self.table)
        self.table.item(row, 0).setText(str(payload["description"]))
        self.table.item(row, 1).setText(f"{float(payload['quantity']):g}")
        self.table.item(row, 2).setText(
            f"{float(payload['price']):.2f}".replace(".", ",")
        )
        del blocker
        self.update_totals()

    def _editor(self):
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        form_scroll = QScrollArea()
        form_scroll.setWidgetResizable(True)
        form_scroll.setFrameShape(QFrame.Shape.NoFrame)
        form = QWidget()
        root = QVBoxLayout(form)
        root.setContentsMargins(6, 14, 6, 18)
        root.setSpacing(14)

        meta, meta_layout = self.panel(
            "Datos del documento",
            "Elige el tipo, asigna un número y confirma la fecha.",
        )
        row = QHBoxLayout()
        row.setSpacing(14)
        self.doc_type = QComboBox()
        self.doc_type.addItems(["Factura", "Recibo"])
        self.doc_type.setCurrentText("Factura")
        self.number = self.field("Ej. 2026 001")
        self.number.setText(next_document_number("Factura", date.today().year))
        self.number.textEdited.connect(self._mark_number_custom)
        self.doc_date = QDateEdit()
        self.doc_date.setCalendarPopup(True)
        self.doc_date.setDate(date.today())
        self.doc_date.setDisplayFormat("dd/MM/yyyy")
        self.doc_type.currentTextChanged.connect(self._update_default_number)
        self.doc_date.dateChanged.connect(self._update_default_number)
        for label, widget in (
            ("Tipo de documento", self.doc_type),
            ("Número", self.number),
            ("Fecha", self.doc_date),
        ):
            col = QVBoxLayout()
            lab = QLabel(label)
            lab.setObjectName("FieldLabel")
            col.addWidget(lab)
            col.addWidget(widget)
            row.addLayout(col, 1)
        meta_layout.addLayout(row)
        root.addWidget(meta)

        parties_row = QHBoxLayout()
        parties_row.setSpacing(14)
        issuer, self.issuer = self._party_panel("Emisor", "emisor")
        client, self.client = self._party_panel("Cliente", "cliente")
        parties_row.addWidget(issuer, 1)
        parties_row.addWidget(client, 1)
        root.addLayout(parties_row)

        items_panel, items_layout = self.panel(
            "Conceptos y servicios",
            "Introduce cantidades y precios; los importes y el IVA se actualizan automáticamente.",
        )
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Descripción", "Cantidad", "Precio unitario (€)", "Importe (€)"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for c in (1, 2, 3):
            self.table.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(190)
        self.table.itemChanged.connect(self.update_totals)
        preset_actions = QHBoxLayout()
        self.item_preset_selector = QComboBox()
        self.item_preset_selector.setMinimumWidth(220)
        self._refresh_item_preset_selector()
        use_item_preset = QPushButton("Usar preset")
        use_item_preset.setObjectName("Subtle")
        use_item_preset.clicked.connect(self._apply_item_preset)
        save_item_preset = QPushButton("Guardar concepto")
        save_item_preset.setObjectName("Subtle")
        save_item_preset.clicked.connect(self._save_selected_item_preset)
        preset_actions.addWidget(self.item_preset_selector, 1)
        preset_actions.addWidget(use_item_preset)
        preset_actions.addWidget(save_item_preset)
        items_layout.addLayout(preset_actions)
        items_layout.addWidget(self.table)
        actions = QHBoxLayout()
        add = QPushButton("+ Añadir línea")
        add.clicked.connect(self.add_item)
        remove = QPushButton("Eliminar seleccionada")
        remove.setObjectName("Danger")
        remove.clicked.connect(self.remove_item)
        actions.addWidget(add)
        actions.addWidget(remove)
        actions.addStretch()
        items_layout.addLayout(actions)
        root.addWidget(items_panel, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(14)
        payment_panel, pl = self.panel("Pago")
        self.payment = QComboBox()
        self.payment.addItems(["Tarjeta", "Efectivo", "Transferencia bancaria"])
        payment_label = QLabel("Método de pago")
        payment_label.setObjectName("FieldLabel")
        pl.addWidget(payment_label)
        pl.addWidget(self.payment)
        bottom.addWidget(payment_panel, 1)

        totals_panel, totals_layout = self.panel("Resumen")
        self.vat_rate = QDoubleSpinBox()
        self.vat_rate.setRange(0, 100)
        self.vat_rate.setDecimals(2)
        self.vat_rate.setValue(0)
        self.vat_rate.setSuffix(" %")
        vat_label = QLabel("IVA aplicable")
        vat_label.setObjectName("FieldLabel")
        totals_layout.addWidget(vat_label)
        totals_layout.addWidget(self.vat_rate)
        self.subtotal_label = QLabel("0,00 €")
        self.vat_label = QLabel("0,00 €")
        self.total_label = QLabel("0,00 €")
        for text, widget in (
            ("Base imponible", self.subtotal_label),
            ("IVA", self.vat_label),
            ("TOTAL", self.total_label),
        ):
            line = QHBoxLayout()
            lab = QLabel(text)
            lab.setObjectName("Muted")
            if text == "TOTAL":
                widget.setObjectName("GrandTotal")
            line.addWidget(lab)
            line.addStretch()
            line.addWidget(widget)
            totals_layout.addLayout(line)
        self.vat_rate.valueChanged.connect(self.update_totals)
        bottom.addWidget(totals_panel, 1)
        root.addLayout(bottom)
        self.add_item()

        form_scroll.setWidget(form)
        page_layout.addWidget(form_scroll, 1)
        action_bar = QFrame()
        action_bar.setObjectName("ActionBar")
        buttons = QHBoxLayout(action_bar)
        buttons.setContentsMargins(8, 10, 8, 8)
        new_document = QPushButton("Nuevo documento")
        new_document.setObjectName("Subtle")
        new_document.clicked.connect(self.new_document)
        buttons.addWidget(new_document)
        buttons.addStretch()
        save = QPushButton("Guardar documento")
        save.setToolTip("Guarda el documento en el historial local.")
        save.clicked.connect(self.save_local)
        export = QPushButton("Exportar PDF")
        export.setObjectName("Primary")
        export.setToolTip("Exporta el PDF y lo guarda automáticamente en Historial.")
        export.clicked.connect(self.export)
        print_btn = QPushButton("Preparar impresión")
        print_btn.setToolTip("Prepara el PDF y lo guarda automáticamente en Historial.")
        print_btn.clicked.connect(self.print_pdf)
        buttons.addWidget(save)
        buttons.addWidget(export)
        buttons.addWidget(print_btn)
        page_layout.addWidget(action_bar)
        return page

    def _history_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(6, 14, 6, 18)
        layout.setSpacing(14)

        heading, heading_layout = self.panel(
            "Documentos guardados",
            "Consulta los documentos guardados en este equipo o vuelve a exportarlos.",
        )
        layout.addWidget(heading)
        controls = QHBoxLayout()
        self.history_search = QLineEdit()
        self.history_search.setPlaceholderText("Buscar por número, tipo o cliente")
        self.history_search.textChanged.connect(self._render_history)
        controls.addWidget(self.history_search, 1)
        refresh = QPushButton("Actualizar")
        refresh.clicked.connect(self.refresh_history)
        controls.addWidget(refresh)
        heading_layout.addLayout(controls)

        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(
            ["Fecha", "Tipo", "Número", "Cliente", "Total"]
        )
        self.history_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.history_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents
        )
        self.history_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )
        self.history_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.Stretch
        )
        self.history_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeMode.ResizeToContents
        )
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.history_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.history_table.setAlternatingRowColors(True)
        self.history_table.cellDoubleClicked.connect(
            lambda *_: self.view_selected_saved_document()
        )
        self.history_table.itemSelectionChanged.connect(self._update_history_actions)
        layout.addWidget(self.history_table, 1)

        self.history_empty = QLabel("Todavía no hay documentos guardados.")
        self.history_empty.setObjectName("EmptyState")
        self.history_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.history_empty)

        actions = QHBoxLayout()
        actions.addStretch()
        view = QPushButton("Ver documento")
        view.clicked.connect(self.view_selected_saved_document)
        export = QPushButton("Exportar seleccionado")
        export.setObjectName("Primary")
        export.clicked.connect(self.export_selected_saved_document)
        remove = QPushButton("Eliminar")
        remove.setObjectName("Danger")
        remove.clicked.connect(self.delete_selected_saved_document)
        export.setEnabled(False)
        view.setEnabled(False)
        remove.setEnabled(False)
        self.history_view_button = view
        self.history_export_button = export
        self.history_delete_button = remove
        actions.addWidget(view)
        actions.addWidget(export)
        actions.addWidget(remove)
        layout.addLayout(actions)
        return page

    def refresh_history(self):
        try:
            self._documents = list_documents()
        except (sqlite3.Error, OSError, json.JSONDecodeError) as error:
            QMessageBox.critical(
                self,
                "No se pudo cargar el historial",
                f"Comprueba el almacenamiento local de FACTUR.\n\n{error}",
            )
            return
        self._render_history()

    def _render_history(self, *_):
        if not hasattr(self, "history_table"):
            return
        query = self.history_search.text().strip().casefold()
        matching = []
        for document in self._documents:
            client_name = str(
                document["payload"].get("client", {}).get("name", "") or ""
            )
            searchable = " ".join(
                (
                    document["number"],
                    document["type"],
                    document["date"],
                    client_name,
                )
            ).casefold()
            if query in searchable:
                matching.append(document)

        self.history_table.setRowCount(0)
        for document in matching:
            row = self.history_table.rowCount()
            self.history_table.insertRow(row)
            client_name = str(
                document["payload"].get("client", {}).get("name", "") or "—"
            )
            values = (
                document["date"],
                document["type"],
                document["number"],
                client_name,
                self.eur(document["total"]),
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, document["id"])
                self.history_table.setItem(row, column, item)
        if self._documents and not matching:
            self.history_empty.setText("No hay documentos que coincidan con la búsqueda.")
        else:
            self.history_empty.setText("Todavía no hay documentos guardados.")
        self.history_empty.setVisible(not matching)
        self.history_table.setVisible(bool(matching))
        self._update_history_actions()

    def _update_history_actions(self, *_):
        selected = self._selected_saved_document() is not None
        self.history_view_button.setEnabled(selected)
        self.history_export_button.setEnabled(selected)
        self.history_delete_button.setEnabled(selected)

    def _selected_saved_document(self):
        row = self.history_table.currentRow()
        if row < 0:
            return None
        number_item = self.history_table.item(row, 2)
        date_item = self.history_table.item(row, 0)
        if number_item is None or date_item is None:
            return None
        document_id = date_item.data(Qt.ItemDataRole.UserRole)
        return next(
            (document for document in self._documents if document["id"] == document_id),
            None,
        )

    @staticmethod
    def _document_details_text(document):
        payload = document["payload"]
        issuer = payload.get("issuer", {})
        client = payload.get("client", {})
        lines = [
            f"Emisor: {issuer.get('name', '—') or '—'}",
            f"NIF/CIF emisor: {issuer.get('nif', '—') or '—'}",
            f"Dirección emisor: {issuer.get('address', '—') or '—'}",
            f"Teléfono emisor: {issuer.get('phone', '—') or '—'}",
            "",
            f"Cliente: {client.get('name', '—') or '—'}",
            f"NIF/CIF cliente: {client.get('nif', '—') or '—'}",
            f"Dirección cliente: {client.get('address', '—') or '—'}",
            f"Teléfono cliente: {client.get('phone', '—') or '—'}",
            "",
            "Conceptos:",
        ]
        for item in payload.get("items", []):
            quantity = float(item["quantity"])
            price = float(item["price"])
            lines.append(
                f"• {item['description']} — {quantity:g} × "
                f"{MainWindow.eur(price)} = "
                f"{MainWindow.eur(quantity * price)}"
            )
        lines.extend(
            [
                "",
                f"Base imponible: {MainWindow.eur(payload.get('subtotal', 0))}",
                f"IVA ({payload.get('vat_rate', 0):g}%): "
                f"{MainWindow.eur(payload.get('vat', 0))}",
                f"Total: {MainWindow.eur(payload.get('total', document['total']))}",
                f"Método de pago: {payload.get('payment', '—') or '—'}",
            ]
        )
        return "\n".join(lines)

    def view_selected_saved_document(self):
        document = self._selected_saved_document()
        if document is None:
            QMessageBox.information(
                self, "Selecciona un documento", "Elige un documento del historial."
            )
            return
        message = QMessageBox(self)
        message.setWindowTitle(
            f"{document['type']} {document['number']}"
        )
        message.setText(
            f"{document['type']} {document['number']} · "
            f"{self.eur(document['total'])}"
        )
        message.setInformativeText(
            f"Fecha: {document['date']} · "
            f"Cliente: {document['payload'].get('client', {}).get('name', '—') or '—'}"
        )
        message.setDetailedText(self._document_details_text(document))
        message.exec()

    def export_selected_saved_document(self):
        document = self._selected_saved_document()
        if document is None:
            QMessageBox.information(
                self, "Selecciona un documento", "Elige un documento del historial."
            )
            return
        self._export_document(document["payload"])

    def delete_selected_saved_document(self):
        document = self._selected_saved_document()
        if document is None:
            QMessageBox.information(
                self, "Selecciona un documento", "Elige un documento del historial."
            )
            return
        confirmation = QMessageBox.question(
            self,
            "Eliminar documento",
            f"¿Quieres eliminar {document['number']} del historial local?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmation != QMessageBox.StandardButton.Yes:
            return
        try:
            deleted = delete_document(document["id"])
        except sqlite3.Error as error:
            QMessageBox.critical(
                self, "No se pudo eliminar el documento", str(error)
            )
            return
        if not deleted:
            QMessageBox.information(
                self, "Documento no encontrado", "Actualiza el historial e inténtalo otra vez."
            )
        self.refresh_history()

    def add_item(self):
        r = self.table.rowCount()
        self.table.insertRow(r)
        desc = QTableWidgetItem("")
        desc.setToolTip("Describe el producto o servicio")
        self.table.setItem(r, 0, desc)
        qty = QTableWidgetItem("1")
        price = QTableWidgetItem("0,00")
        amount = QTableWidgetItem("0,00 €")
        amount.setFlags(amount.flags() & ~Qt.ItemFlag.ItemIsEditable)
        for item in (qty, price, amount):
            item.setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
        self.table.setItem(r, 1, qty)
        self.table.setItem(r, 2, price)
        self.table.setItem(r, 3, amount)
        self.table.selectRow(r)
        self.update_totals()

    def new_document(self):
        confirmation = QMessageBox.question(
            self,
            "Nuevo documento",
            "Se borrarán los conceptos actuales. El emisor y el cliente se conservarán. ¿Continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmation != QMessageBox.StandardButton.Yes:
            return

        type_blocker = QSignalBlocker(self.doc_type)
        date_blocker = QSignalBlocker(self.doc_date)
        self.doc_type.setCurrentText("Factura")
        self.doc_date.setDate(date.today())
        del type_blocker, date_blocker
        self._number_is_custom = False
        self._update_default_number()
        self.table.setRowCount(0)
        self.add_item()
        self.vat_rate.setValue(0)
        self.tabs.setCurrentIndex(0)
        self.number.setFocus()

    def remove_item(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
        for r in rows:
            self.table.removeRow(r)
        self.update_totals()

    def collect_items(self):
        items = []
        for r in range(self.table.rowCount()):
            desc_item = self.table.item(r, 0)
            qty_item = self.table.item(r, 1)
            price_item = self.table.item(r, 2)
            description = desc_item.text().strip() if desc_item else ""
            quantity = parse_localized_number(qty_item.text()) if qty_item else None
            price = parse_localized_number(price_item.text()) if price_item else None

            if not description:
                if quantity not in (None, 0, 1) or price not in (None, 0):
                    raise ValueError(
                        f"Concepto {r + 1}: añade una descripción o elimina la línea."
                    )
                continue
            if quantity is None or quantity <= 0:
                raise ValueError(
                    f"Concepto {r + 1}: introduce una cantidad mayor que cero."
                )
            if price is None or price < 0:
                raise ValueError(
                    f"Concepto {r + 1}: introduce un precio válido igual o mayor que cero."
                )
            items.append(
                {"description": description, "quantity": quantity, "price": price}
            )
        return items

    def update_totals(self, *_):
        subtotal = 0.0
        has_invalid_value = False
        for r in range(self.table.rowCount()):
            desc_item = self.table.item(r, 0)
            qty_item = self.table.item(r, 1)
            price_item = self.table.item(r, 2)
            amount_item = self.table.item(r, 3)
            description = desc_item.text().strip() if desc_item else ""
            quantity = parse_localized_number(qty_item.text()) if qty_item else None
            price = parse_localized_number(price_item.text()) if price_item else None

            if not description:
                if quantity not in (None, 0, 1) or price not in (None, 0):
                    has_invalid_value = True
                amount_text = self.eur(quantity * price) if quantity is not None and price is not None else "—"
            elif quantity is None or quantity <= 0 or price is None or price < 0:
                has_invalid_value = True
                amount_text = "—"
            else:
                line_total = quantity * price
                subtotal += line_total
                amount_text = self.eur(line_total)

            if amount_item is not None and amount_item.text() != amount_text:
                blocker = QSignalBlocker(self.table)
                amount_item.setText(amount_text)
                del blocker

        if has_invalid_value:
            self.subtotal_label.setText("Revisa las líneas")
            self.vat_label.setText("—")
            self.total_label.setText("—")
            return

        vat = subtotal * self.vat_rate.value() / 100
        self.subtotal_label.setText(self.eur(subtotal))
        self.vat_label.setText(self.eur(vat))
        self.total_label.setText(self.eur(subtotal + vat))

    @staticmethod
    def eur(value):
        return f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")

    def payload(self):
        items = self.collect_items()
        subtotal = sum(x["quantity"] * x["price"] for x in items)
        rate = self.vat_rate.value()
        vat = subtotal * rate / 100
        return {
            "type": self.doc_type.currentText(), "number": self.number.text().strip(),
            "date": self.doc_date.date().toString("dd/MM/yyyy"),
            "issuer": {k:v.text().strip() for k,v in self.issuer.items()},
            "client": {k:v.text().strip() for k,v in self.client.items()},
            "items": items, "payment": self.payment.currentText(),
            "subtotal": subtotal, "vat_rate": rate, "vat": vat, "total": subtotal + vat
        }

    def _validated_payload(self):
        try:
            data = self.payload()
        except ValueError as error:
            QMessageBox.warning(self, "Revisa el documento", str(error))
            return None
        if not self.validate(data):
            return None
        return data

    def validate(self, data):
        if not data["number"]:
            QMessageBox.warning(self, "Falta el número", "Introduce un número de documento.")
            self.number.setFocus()
            return False
        if not data["items"]:
            QMessageBox.warning(self, "Faltan conceptos", "Añade al menos un concepto con descripción.")
            return False
        return True

    def save_local(self):
        data = self._validated_payload()
        if data is None:
            return
        self._save_to_history(data, confirm=True)

    def _save_to_history(self, data, *, pdf_path=None, confirm=False):
        try:
            save_document_once(data)
        except ValueError as error:
            if pdf_path:
                message = (
                    f"El PDF se creó en:\n{pdf_path}\n\n"
                    f"No se guardó en Historial: {error}"
                )
                title = "PDF creado, pero no guardado en Historial"
            else:
                message = str(error)
                title = "Número de documento duplicado"
            QMessageBox.warning(self, title, message)
            return False
        except (sqlite3.Error, OSError, json.JSONDecodeError) as error:
            if pdf_path:
                message = (
                    f"El PDF se creó en:\n{pdf_path}\n\n"
                    f"No se pudo guardar en Historial:\n{error}"
                )
                title = "PDF creado, pero no guardado en Historial"
            else:
                message = str(error)
                title = "Error al guardar"
            QMessageBox.critical(self, title, message)
            return False
        self.refresh_history()
        if confirm:
            QMessageBox.information(
                self,
                "Documento guardado",
                "El documento se ha guardado en el historial local de FACTUR.",
            )
        return True

    def _choose_pdf_path(self, data, title):
        suggested = f"{data['number'].replace('/', '-')}.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, title, suggested, "Documento PDF (*.pdf)"
        )
        if path and not path.lower().endswith(".pdf"):
            path += ".pdf"
        return path

    def _export_document(self, data):
        path = self._choose_pdf_path(data, "Guardar documento como PDF")
        if not path:
            return False
        try:
            export_pdf(data, path)
        except (OSError, ValueError, KeyError, TypeError, LayoutError) as error:
            QMessageBox.critical(self, "Error al crear el PDF", str(error))
            return False
        if not self._save_to_history(data, pdf_path=path):
            return False
        QMessageBox.information(
            self,
            "PDF creado",
            f"El PDF se exportó correctamente y se guardó en Historial:\n{path}",
        )
        return True

    def _update_default_number(self, *_):
        if self._number_is_custom:
            return
        try:
            self.number.setText(
                next_document_number(
                    self.doc_type.currentText(), self.doc_date.date().year()
                )
            )
        except sqlite3.Error as error:
            QMessageBox.critical(self, "No se pudo asignar un número", str(error))

    def _mark_number_custom(self, *_):
        self._number_is_custom = True

    def export(self):
        data = self._validated_payload()
        if data is not None:
            self._export_document(data)

    def print_pdf(self):
        data = self._validated_payload()
        if data is None:
            return
        path = self._choose_pdf_path(data, "Preparar documento para imprimir")
        if not path:
            return
        try:
            export_pdf(data, path)
        except (OSError, ValueError, KeyError, TypeError, LayoutError) as error:
            QMessageBox.critical(self, "Error de impresión", str(error))
            return
        history_saved = self._save_to_history(data, pdf_path=path)
        opened = QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(Path(path).resolve()))
        )
        if not opened:
            history_status = (
                "También se guardó automáticamente en Historial."
                if history_saved
                else "No se pudo guardar automáticamente en Historial."
            )
            QMessageBox.warning(
                self,
                "No se pudo abrir el PDF",
                f"El PDF se creó, pero no se pudo abrir:\n{path}\n\n{history_status}",
            )
            return
        if history_saved:
            QMessageBox.information(
                self,
                "Documento preparado",
                "Se ha abierto el PDF y el documento se guardó automáticamente en Historial. "
                "Desde el visor, selecciona Imprimir y elige papel A4.",
            )
