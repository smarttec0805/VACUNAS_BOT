from fastapi import FastAPI

from sqlalchemy import text
from app.db import get_engine

import os
from fastapi.responses import FileResponse
from app.services.pdf_service import render_pdf


app = FastAPI(title="Bot de Vacunación")

@app.get("/")
def inicio():
    return {"mensaje": "FastAPI funciona correctamente 🚀"}

@app.get("/health")
def health():
    return {"status": "ok"}


engine = get_engine()

@app.get("/health/db")
def health_db():
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1 AS ok")).mappings().first()
    return {"db": result["ok"]}


@app.get("/db/tables")
def db_tables():
    query = """
    SELECT TABLE_SCHEMA, TABLE_NAME
    FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_TYPE = 'BASE TABLE'
    ORDER BY TABLE_SCHEMA, TABLE_NAME
    """
    with engine.connect() as conn:
        rows = conn.execute(text(query)).mappings().all()
    return {"tables": rows}


from sqlalchemy import text

@app.get("/paciente/{dni}/vacunas")
def paciente_vacunas(dni: str):
    query = text("""
        SELECT
            p.Numero_Documento_Paciente AS numero_DNI,
            n.Id_Paciente,
            n.Edad_Reg AS Edad,
            n.Fecha_Atencion,
            m.Codigo_Item,
            m.Descripcion_Item AS Descripcion
        FROM dbo.NOMINAL_TRAMA_NUEVO n
        INNER JOIN dbo.MAESTRO_HIS_CIE_CPMS m
            ON n.Codigo_Item = m.Codigo_Item
        INNER JOIN dbo.MAESTRO_PACIENTE p
            ON p.Id_Paciente = n.Id_Paciente
        WHERE p.Numero_Documento_Paciente = :dni
          AND (
              UPPER(m.Descripcion_Item) LIKE '%VACUNA%'
              OR UPPER(m.Descripcion_Item) LIKE '%CONTROL%'
              )
        ORDER BY
            n.Fecha_Atencion DESC,
            n.Id_Paciente
    """)

    with engine.connect() as conn:
        rows = conn.execute(query, {"dni": dni}).mappings().all()

    if not rows:
        return {"dni": dni, "vacunas": [], "mensaje": "No se encontraron vacunas"}

    paciente = {
        "numero_DNI": rows[0]["numero_DNI"],
        "Id_Paciente": rows[0]["Id_Paciente"],
        "Edad": rows[0]["Edad"],
    }

    vacunas = []
    controles = []
    otros = []

    for r in rows:
        desc = (r["Descripcion"] or "").upper()  # tu campo actual se llama "Vacuna" pero es descripción
        
        item = {
            "Fecha_Atencion": str(r["Fecha_Atencion"]),
            "Codigo_Item": str(r["Codigo_Item"]),
            "Descripcion": r["Descripcion"],
        }

        if "VACUNA" in desc:
            vacunas.append(item)
        elif "CONTROL" in desc:
            controles.append(item)
        else:
            otros.append(item)

    return {
        "paciente": paciente,
        "vacunas": vacunas,
        "controles": controles,
        "otros": otros
}


@app.get("/paciente/{dni}/pdf")
def paciente_pdf(dni: str):
    # reutiliza tu misma consulta (la que trae rows)
    query = text("""
        SELECT
            p.Numero_Documento_Paciente AS numero_DNI,
            n.Id_Paciente,
            n.Edad_Reg AS Edad,
            n.Fecha_Atencion,
            m.Codigo_Item,
            m.Descripcion_Item AS Descripcion
        FROM dbo.NOMINAL_TRAMA_NUEVO n
        INNER JOIN dbo.MAESTRO_HIS_CIE_CPMS m
            ON n.Codigo_Item = m.Codigo_Item
        INNER JOIN dbo.MAESTRO_PACIENTE p
            ON p.Id_Paciente = n.Id_Paciente
        WHERE p.Numero_Documento_Paciente = :dni
        ORDER BY n.Fecha_Atencion DESC, n.Id_Paciente
    """)

    with engine.connect() as conn:
        rows = conn.execute(query, {"dni": dni}).mappings().all()

    if not rows:
        return {"dni": dni, "mensaje": "No se encontraron registros"}

    paciente = {
        "numero_DNI": rows[0]["numero_DNI"],
        "Id_Paciente": rows[0]["Id_Paciente"],
        "Edad": rows[0]["Edad"],
    }

    vacunas, controles, otros = [], [], []

    for r in rows:
        desc_txt = (r["Descripcion"] or "").upper()
        item = {
            "Fecha_Atencion": str(r["Fecha_Atencion"]),
            "Codigo_Item": str(r["Codigo_Item"]),
            "Descripcion": r["Descripcion"],
        }
        if "VACUNA" in desc_txt:
            vacunas.append(item)
        elif "CONTROL" in desc_txt:
            controles.append(item)
        else:
            otros.append(item)

    output_path = os.path.abspath(f"tarjeta_{dni}.pdf")
    render_pdf(paciente, vacunas, controles, otros, output_path)

    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=f"tarjeta_{dni}.pdf"
    )

from fastapi import Body

sessions = {}

@app.post("/chat")
def chat(from_number: str = Body(...), message: str = Body(...)):
    msg = message.strip().lower()

    # 1) Comando global: reiniciar conversación
    if msg in ["hola", "inicio", "start", "reiniciar", "reset"]:
        sessions[from_number] = {"step": "WAIT_DNI"}
        return {
            "reply": "Hola 👋 Bienvenido.\nPor favor envíame tu DNI (8 dígitos) para generar tu tarjeta."
        }

    # Obtener estado actual
    state = sessions.get(from_number)

    # 2) Si aún no hay sesión, pedir hola
    if not state:
        return {
            "reply": "Escribe *hola* para comenzar 👋"
        }

    # 3) Esperando DNI
    if state["step"] == "WAIT_DNI":
        dni = "".join(c for c in msg if c.isdigit())

        if len(dni) != 8:
            return {
                "reply": "❌ El DNI debe tener 8 dígitos.\nEnvíalo nuevamente o escribe *hola* para reiniciar."
            }

        sessions[from_number] = {"step": "DONE", "dni": dni}

        return {
            "reply": (
                f"✅ DNI recibido: {dni}\n"
                f"📄 Tu tarjeta ya está lista.\n"
                f"👉 Descárgala aquí:\n"
                f"http://127.0.0.1:8000/paciente/{dni}/pdf"
            )
        }

    # 4) Conversación finalizada
    return {
        "reply": "Si deseas otra consulta, escribe *hola* para comenzar de nuevo 👋"
    }
