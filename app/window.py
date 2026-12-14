from datetime import date
from pathlib import Path
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QComboBox, QDateEdit, QDoubleSpinBox, QSpinBox, QTableWidget, QTableWidgetItem,
    QPushButton, QFrame, QTabWidget, QMessageBox, QFileDialog, QHeaderView, QAbstractItemView
)
from app.styles import LIGHT_STYLE
from app.core.pdf_generator import export_pdf
from app.core.storage import save_document
from app.update_checker import RELEASES_URL, UpdateChecker
from app.version import APP_VERSION

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FACTUR — Gestión de documentos")
        self.resize(1180, 820)
        self.setMinimumSize(980, 700)
        self.setStyleSheet(LIGHT_STYLE)
        self._build()
        self.update_checker = UpdateChecker(APP_VERSION, self)
        self.update_checker.update_available.connect(self._show_update_prompt)
        self.update_checker.check()

    def _show_update_prompt(self, version):
        message = QMessageBox(self)
        message.setWindowTitle("Nueva versión disponible")
        message.setText(
            f"Hay una nueva versión disponible ({version}). ¿Quieres actualizar?"
        )
        update_button = message.addButton("Sí, ver descarga", QMessageBox.ButtonRole.AcceptRole)
        message.addButton("Ahora no", QMessageBox.ButtonRole.RejectRole)
        message.exec()
        if message.clickedButton() == update_button:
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
        layout.setContentsMargins(18, 16, 18, 18)
        layout.setSpacing(10)
        label = QLabel(title)
        label.setStyleSheet("font-size: 12pt; font-weight: 700;")
        layout.addWidget(label)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("Muted")
            layout.addWidget(sub)
        return frame, layout

    def field(self, placeholder="", parent=None):
        w = QLineEdit()
        w.setPlaceholderText(placeholder)
        return w

    def _build(self):
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(28, 22, 28, 24)
        outer.setSpacing(16)

        top = QHBoxLayout()
        brand = QLabel("FACTUR")
        brand.setStyleSheet("font-size: 13pt; font-weight: 800; color: #2563eb; letter-spacing: 1px;")
        top.addWidget(brand)
        top.addStretch()
        local = QLabel("●  ALMACENAMIENTO LOCAL")
        local.setStyleSheet("color:#64748b; font-size:8pt; font-weight:600;")
        top.addWidget(local)
        outer.addLayout(top)

        title = QLabel("Crear documento")
        title.setObjectName("PageTitle")
        outer.addWidget(title)
        subtitle = QLabel("Prepara facturas y recibos profesionales listos para exportar e imprimir en A4.")
        subtitle.setObjectName("Muted")
        outer.addWidget(subtitle)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._editor(), "  Editor  ")
        outer.addWidget(self.tabs, 1)
        self.setCentralWidget(central)

    def _party_panel(self, title):
        frame, layout = self.panel(title)
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(7)
        widgets = {}
        fields = [("Nombre / Empresa", "name"), ("NIF", "nif"), ("Dirección", "address"), ("Teléfono", "phone")]
        for i, (label, key) in enumerate(fields):
            lab = QLabel(label)
            lab.setObjectName("Muted")
            edit = self.field(f"Introduce {label.lower()}")
            widgets[key] = edit
            grid.addWidget(lab, i, 0)
            grid.addWidget(edit, i, 1)
        layout.addLayout(grid)
        return frame, widgets

    def _editor(self):
        page = QWidget()
        root = QVBoxLayout(page)
        root.setContentsMargins(4, 12, 4, 4)
        root.setSpacing(14)

        meta, ml = self.panel("Datos del documento")
        row = QHBoxLayout()
        self.doc_type = QComboBox()
        self.doc_type.addItems(["Factura", "Recibo"])
        self.number = self.field("Ej. F-2026-001")
        self.number.setText(f"F-{date.today().year}-001")
        self.doc_date = QDateEdit()
        self.doc_date.setCalendarPopup(True)
        self.doc_date.setDate(date.today())
        for label, widget in [("Tipo", self.doc_type), ("Número", self.number), ("Fecha", self.doc_date)]:
            col = QVBoxLayout()
            lab = QLabel(label); lab.setObjectName("Muted")
            col.addWidget(lab); col.addWidget(widget)
            row.addLayout(col)
        ml.addLayout(row)
        root.addWidget(meta)

        parties_row = QHBoxLayout()
        issuer, self.issuer = self._party_panel("Emisor")
        client, self.client = self._party_panel("Cliente")
        parties_row.addWidget(issuer); parties_row.addWidget(client)
        root.addLayout(parties_row)

        items_panel, il = self.panel("Conceptos y servicios", "Añade una o varias líneas. Los importes se calculan automáticamente.")
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Descripción", "Cantidad", "Precio unitario (€)", "Importe (€)"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for c in (1,2,3):
            self.table.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setMinimumHeight(155)
        il.addWidget(self.table)
        actions = QHBoxLayout()
        add = QPushButton("+ Añadir concepto"); add.clicked.connect(self.add_item)
        remove = QPushButton("Eliminar seleccionado"); remove.setObjectName("Danger"); remove.clicked.connect(self.remove_item)
        actions.addWidget(add); actions.addWidget(remove); actions.addStretch()
        il.addLayout(actions)
        root.addWidget(items_panel, 1)

        bottom = QHBoxLayout()
        payment_panel, pl = self.panel("Pago")
        self.payment = QComboBox()
        self.payment.addItems(["Tarjeta", "Efectivo", "Transferencia bancaria"])
        pl.addWidget(QLabel("Método de pago")); pl.addWidget(self.payment)
        bottom.addWidget(payment_panel, 1)

        totals_panel, tl = self.panel("Resumen")
        self.vat_rate = QDoubleSpinBox()
        self.vat_rate.setRange(0, 100); self.vat_rate.setDecimals(2); self.vat_rate.setValue(21); self.vat_rate.setSuffix(" %")
        tl.addWidget(QLabel("IVA aplicable")); tl.addWidget(self.vat_rate)
        self.subtotal_label = QLabel("0,00 €")
        self.vat_label = QLabel("0,00 €")
        self.total_label = QLabel("0,00 €")
        for text, widget in [("Base imponible", self.subtotal_label), ("IVA", self.vat_label), ("TOTAL", self.total_label)]:
            line = QHBoxLayout()
            lab = QLabel(text); lab.setObjectName("Muted")
            if text == "TOTAL":
                widget.setStyleSheet("font-size:18pt; font-weight:800; color:#2563eb;")
            line.addWidget(lab); line.addStretch(); line.addWidget(widget)
            tl.addLayout(line)
        self.vat_rate.valueChanged.connect(self.update_totals)
        bottom.addWidget(totals_panel, 1)
        root.addLayout(bottom)
        self.add_item()

        buttons = QHBoxLayout()
        buttons.addStretch()
        save = QPushButton("Guardar en este equipo"); save.clicked.connect(self.save_local)
        export = QPushButton("Descargar PDF"); export.setObjectName("Primary"); export.clicked.connect(self.export)
        print_btn = QPushButton("Imprimir"); print_btn.clicked.connect(self.print_pdf)
        buttons.addWidget(save); buttons.addWidget(export); buttons.addWidget(print_btn)
        root.addLayout(buttons)
        return page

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
        self.table.setItem(r, 1, qty)
        self.table.setItem(r, 2, price)
        self.table.setItem(r, 3, amount)
        self.table.itemChanged.connect(self.update_totals)
        self.update_totals()

    def remove_item(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
        for r in rows:
            self.table.removeRow(r)
        self.update_totals()

    @staticmethod
    def parse_number(text, default=0.0):
        try:
            return float(text.replace("€", "").replace(" ", "").replace(",", "."))
        except (ValueError, AttributeError):
            return default

    def collect_items(self):
        items = []
        for r in range(self.table.rowCount()):
            desc = self.table.item(r, 0).text().strip() if self.table.item(r,0) else ""
            qty = self.parse_number(self.table.item(r,1).text() if self.table.item(r,1) else "1", 1)
            price = self.parse_number(self.table.item(r,2).text() if self.table.item(r,2) else "0")
            if desc:
                items.append({"description": desc, "quantity": max(qty, 0), "price": max(price, 0)})
        return items

    def update_totals(self, *_):
        subtotal = sum(x["quantity"] * x["price"] for x in self.collect_items())
        vat = subtotal * self.vat_rate.value() / 100 if hasattr(self, "vat_rate") else 0
        self.subtotal_label.setText(self.eur(subtotal))
        self.vat_label.setText(self.eur(vat))
        self.total_label.setText(self.eur(subtotal + vat))
        for r in range(self.table.rowCount()):
            qty = self.parse_number(self.table.item(r,1).text() if self.table.item(r,1) else "1", 1)
            price = self.parse_number(self.table.item(r,2).text() if self.table.item(r,2) else "0")
            amount = max(qty,0) * max(price,0)
            cell = self.table.item(r,3)
            if cell:
                cell.setText(self.eur(amount))

    @staticmethod
    def eur(value):
        return f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")

    def payload(self):
        items = self.collect_items()
        subtotal = sum(x["quantity"] * x["price"] for x in items)
        rate = self.vat_rate.value()
        vat = subtotal * rate / 100
        return {
            "type": self.doc_type.currentText(), "number": self.number.text().strip() or "SIN-NUMERO",
            "date": self.doc_date.date().toString("dd/MM/yyyy"),
            "issuer": {k:v.text().strip() for k,v in self.issuer.items()},
            "client": {k:v.text().strip() for k,v in self.client.items()},
            "items": items, "payment": self.payment.currentText(),
            "subtotal": subtotal, "vat_rate": rate, "vat": vat, "total": subtotal + vat
        }

    def validate(self, data):
        if not data["items"]:
            QMessageBox.warning(self, "Faltan conceptos", "Añade al menos un concepto con descripción.")
            return False
        if not data["number"]:
            QMessageBox.warning(self, "Falta el número", "Introduce un número de documento.")
            return False
        return True

    def save_local(self):
        data = self.payload()
        if not self.validate(data): return
        try:
            save_document(data)
            QMessageBox.information(self, "Guardado", "El documento se ha guardado en la base de datos local de FACTUR.")
        except Exception as e:
            QMessageBox.critical(self, "Error al guardar", str(e))

    def export(self):
        data = self.payload()
        if not self.validate(data): return
        suggested = f"{data['number'].replace('/', '-')}.pdf"
        path, _ = QFileDialog.getSaveFileName(self, "Guardar factura como PDF", suggested, "Documento PDF (*.pdf)")
        if not path: return
        if not path.lower().endswith(".pdf"): path += ".pdf"
        try:
            export_pdf(data, path)
            QMessageBox.information(self, "PDF creado", f"El documento se ha exportado correctamente:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Error al crear PDF", str(e))

    def print_pdf(self):
        data = self.payload()
        if not self.validate(data): return
        path, _ = QFileDialog.getSaveFileName(self, "Preparar documento para imprimir", f"{data['number']}.pdf", "Documento PDF (*.pdf)")
        if not path: return
        if not path.lower().endswith(".pdf"): path += ".pdf"
        try:
            export_pdf(data, path)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).resolve())))
            QMessageBox.information(self, "Documento preparado", "Se ha abierto el PDF. Desde el visor, selecciona Imprimir y elige papel A4.")
        except Exception as e:
            QMessageBox.critical(self, "Error de impresión", str(e))
