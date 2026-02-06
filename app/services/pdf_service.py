from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib import colors
from datetime import datetime

PAGE_W, PAGE_H = A4

def _header(c: canvas.Canvas, paciente: dict):
    # Encabezado
    c.setFont("Helvetica-Bold", 14)
    c.drawString(2*cm, PAGE_H - 2*cm, "TARJETA / REPORTE DE ATENCIÓN")
    c.setFont("Helvetica", 10)
    c.setFillColor(colors.grey)
    c.drawString(2*cm, PAGE_H - 2.6*cm, "Vacunas, controles y otros registros (generado automáticamente)")
    c.setFillColor(colors.black)

    # Línea
    c.setStrokeColor(colors.lightgrey)
    c.line(2*cm, PAGE_H - 2.85*cm, PAGE_W - 2*cm, PAGE_H - 2.85*cm)
    c.setStrokeColor(colors.black)

    # Caja datos paciente
    box_top = PAGE_H - 3.2*cm
    box_h = 2.2*cm
    box_w = PAGE_W - 4*cm

    c.setFillColor(colors.whitesmoke)
    c.rect(2*cm, box_top - box_h, box_w, box_h, fill=1, stroke=0)
    c.setFillColor(colors.black)

    c.setFont("Helvetica-Bold", 10)
    c.drawString(2.3*cm, box_top - 0.6*cm, "Datos del paciente")
    c.setFont("Helvetica", 10)
    c.drawString(2.3*cm, box_top - 1.2*cm, f"DNI: {paciente.get('numero_DNI','')}")
    c.drawString(7.5*cm, box_top - 1.2*cm, f"Edad: {paciente.get('Edad','')}")
    c.drawString(2.3*cm, box_top - 1.8*cm, f"ID Paciente: {paciente.get('Id_Paciente','')}")

    # Devuelve y inicial
    return box_top - box_h - 0.7*cm


def _footer(c: canvas.Canvas):
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.grey)
    c.drawString(2*cm, 1.4*cm, f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    c.drawRightString(PAGE_W - 2*cm, 1.4*cm, "Sistema Bot Vacunación")
    c.setFillColor(colors.black)


def _draw_table(c: canvas.Canvas, y: float, rows: list):
    """
    Dibuja tabla con columnas: Fecha | Código | Descripción
    Retorna el nuevo y.
    """
    col_x = [2*cm, 5.2*cm, 8.2*cm]  # inicio columnas
    table_w = PAGE_W - 4*cm

    # Cabecera tabla
    c.setFillColor(colors.lightgrey)
    c.rect(2*cm, y - 0.55*cm, table_w, 0.55*cm, fill=1, stroke=0)
    c.setFillColor(colors.black)

    c.setFont("Helvetica-Bold", 9)
    c.drawString(col_x[0] + 0.2*cm, y - 0.40*cm, "Fecha")
    c.drawString(col_x[1] + 0.2*cm, y - 0.40*cm, "Código")
    c.drawString(col_x[2] + 0.2*cm, y - 0.40*cm, "Descripción")

    y -= 0.75*cm

    c.setFont("Helvetica", 9)

    for r in rows:
        if y < 2.5*cm:
            _footer(c)
            c.showPage()
            y = _header(c, {"numero_DNI": "", "Edad": "", "Id_Paciente": ""})  # header simple
            y -= 0.2*cm
            # repetir cabecera de tabla
            c.setFillColor(colors.lightgrey)
            c.rect(2*cm, y - 0.55*cm, table_w, 0.55*cm, fill=1, stroke=0)
            c.setFillColor(colors.black)
            c.setFont("Helvetica-Bold", 9)
            c.drawString(col_x[0] + 0.2*cm, y - 0.40*cm, "Fecha")
            c.drawString(col_x[1] + 0.2*cm, y - 0.40*cm, "Código")
            c.drawString(col_x[2] + 0.2*cm, y - 0.40*cm, "Descripción")
            y -= 0.75*cm
            c.setFont("Helvetica", 9)

        fecha = str(r.get("Fecha_Atencion", ""))
        codigo = str(r.get("Codigo_Item", ""))
        desc = (r.get("Descripcion", "") or "")

        # Recorta descripción (simple)
        if len(desc) > 95:
            desc = desc[:95] + "..."

        c.drawString(col_x[0] + 0.2*cm, y, fecha)
        c.drawString(col_x[1] + 0.2*cm, y, codigo)
        c.drawString(col_x[2] + 0.2*cm, y, desc)
        y -= 0.45*cm

    return y


def render_pdf(paciente: dict, vacunas: list, controles: list, otros: list, output_path: str):
    c = canvas.Canvas(output_path, pagesize=A4)

    y = _header(c, paciente)

    def section(title: str, items: list, y: float):
        c.setFont("Helvetica-Bold", 12)
        c.drawString(2*cm, y, title)
        y -= 0.5*cm
        c.setStrokeColor(colors.lightgrey)
        c.line(2*cm, y, PAGE_W - 2*cm, y)
        c.setStrokeColor(colors.black)
        y -= 0.4*cm

        if not items:
            c.setFont("Helvetica-Oblique", 9)
            c.setFillColor(colors.grey)
            c.drawString(2*cm, y, "No hay registros.")
            c.setFillColor(colors.black)
            y -= 0.8*cm
            return y

        return _draw_table(c, y, items)

    y = section("1) Vacunas", vacunas, y)
    y -= 0.5*cm
    y = section("2) Controles", controles, y)
    y -= 0.5*cm
    y = section("3) Otros", otros, y)

    _footer(c)
    c.save()
    return output_path
