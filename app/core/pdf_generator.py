from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.colors import HexColor
from xml.sax.saxutils import escape
from pathlib import Path

NAVY = HexColor("#172033")
BLUE = HexColor("#2563EB")
PALE = HexColor("#F1F5FB")
GREY = HexColor("#64748B")

def money(value):
    return f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")

def export_pdf(data, path):
    doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm,
                            topMargin=16*mm, bottomMargin=16*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Brand", parent=styles["Title"], fontSize=23, leading=27,
                              textColor=NAVY, alignment=0, spaceAfter=2))
    styles.add(ParagraphStyle(name="SmallMuted", parent=styles["Normal"], fontSize=8.5,
                              leading=12, textColor=GREY))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading3"], fontSize=9,
                              leading=12, textColor=BLUE, spaceAfter=5))
    styles.add(ParagraphStyle(name="Right", parent=styles["Normal"], alignment=TA_RIGHT))
    story = []
    header = [
        [Paragraph("FACTUR", styles["Brand"]),
         Paragraph(f"<b>{escape(data['type'].upper())}</b><br/>N.º {escape(data['number'])}<br/>{escape(data['date'])}", styles["Right"])]
    ]
    t = Table(header, colWidths=[95*mm, 75*mm])
    t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LINEBELOW",(0,0),(-1,-1),1.5,BLUE),("BOTTOMPADDING",(0,0),(-1,-1),12)]))
    story += [t, Spacer(1, 10*mm)]

    def party_block(title, party):
        lines = [f"<b>{escape(party.get('name','') or '—')}</b>",
                 f"NIF: {escape(party.get('nif','') or '—')}",
                 escape(party.get('address','') or '—'),
                 f"Teléfono: {escape(party.get('phone','') or '—')}"]
        return [Paragraph(title, styles["Section"]), Paragraph("<br/>".join(lines), styles["Normal"])]

    parties = Table([[party_block("EMISOR", data["issuer"]), party_block("CLIENTE", data["client"])]],
                    colWidths=[85*mm,85*mm])
    parties.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),PALE),("BOX",(0,0),(-1,-1),0.5,HexColor("#E2E8F0")),
                                 ("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),9),
                                 ("RIGHTPADDING",(0,0),(-1,-1),9),("TOPPADDING",(0,0),(-1,-1),9),
                                 ("BOTTOMPADDING",(0,0),(-1,-1),9)]))
    story += [parties, Spacer(1, 10*mm)]

    rows = [["Descripción", "Cantidad", "Precio unitario", "Importe"]]
    for item in data["items"]:
        rows.append([Paragraph(escape(item["description"]), styles["Normal"]),
                     f'{item["quantity"]:g}', money(item["price"]), money(item["quantity"]*item["price"])])
    items = Table(rows, colWidths=[83*mm, 22*mm, 32*mm, 33*mm], repeatRows=1)
    items.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),8.5),
        ("GRID",(0,0),(-1,-1),0.35,HexColor("#E2E8F0")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("ALIGN",(1,1),(-1,-1),"RIGHT"),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),
        ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),
        ("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8)
    ]))
    story += [items, Spacer(1, 7*mm)]

    totals = [
        ["Base imponible", money(data["subtotal"])],
        [f"IVA ({data['vat_rate']:g}%)", money(data["vat"])],
        [Paragraph("<b>TOTAL</b>", styles["Normal"]), Paragraph(f"<b>{money(data['total'])}</b>", styles["Right"])]
    ]
    total_table = Table(totals, colWidths=[45*mm, 35*mm], hAlign="RIGHT")
    total_table.setStyle(TableStyle([("ALIGN",(1,0),(-1,-1),"RIGHT"),("LINEABOVE",(0,2),(-1,2),1,BLUE),
                                     ("BACKGROUND",(0,2),(-1,2),PALE),("FONTSIZE",(0,0),(-1,-1),9),
                                     ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)]))
    story += [total_table, Spacer(1, 8*mm),
              Paragraph(f"<b>Método de pago:</b> {escape(data['payment'])}", styles["Normal"]),
              Spacer(1, 22*mm)]

    signatures = Table([["", ""], ["Firma del emisor", "Firma del cliente"]], colWidths=[85*mm,85*mm], rowHeights=[13*mm,8*mm])
    signatures.setStyle(TableStyle([("LINEABOVE",(0,0),(0,0),0.7,GREY),("LINEABOVE",(1,0),(1,0),0.7,GREY),
                                    ("ALIGN",(0,1),(-1,-1),"CENTER"),("TEXTCOLOR",(0,1),(-1,-1),GREY),
                                    ("FONTSIZE",(0,1),(-1,-1),8)]))
    story += [signatures, Spacer(1, 12*mm),
              Paragraph("Documento generado con FACTUR.", styles["SmallMuted"])]
    doc.build(story)
