from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3

app = FastAPI(title="Servicio 1 - Catálogo de Periodos")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "servicio_1.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS periodos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            fecha_inicio TEXT NOT NULL,
            fecha_fin TEXT NOT NULL,
            bono_base REAL NOT NULL DEFAULT 0.0,
            estado TEXT NOT NULL DEFAULT 'DISPONIBLE'
        )
    """)
    count = conn.execute("SELECT COUNT(*) FROM periodos").fetchone()[0]
    if count == 0:
        periodos_iniciales = [
            ("1ra Quincena Diciembre 2026", "2026-12-01", "2026-12-15", 0.0, "DISPONIBLE"),
            ("2da Quincena Diciembre 2026", "2026-12-16", "2026-12-31", 500.0, "DISPONIBLE"),
            ("1ra Quincena Enero 2027", "2027-01-01", "2027-01-15", 0.0, "DISPONIBLE"),
            ("2da Quincena Enero 2027", "2027-01-16", "2027-01-31", 0.0, "DISPONIBLE"),
        ]
        conn.executemany(
            "INSERT INTO periodos (nombre, fecha_inicio, fecha_fin, bono_base, estado) VALUES (?, ?, ?, ?, ?)",
            periodos_iniciales,
        )
    conn.commit()
    conn.close()

init_db()

class EstadoUpdate(BaseModel):
    estado: str

def formato_periodo(row):
    d = dict(row)
    d.setdefault("bono_base", 0.0)
    d.setdefault("codigo", f"PER-2026-{str(d['id']).zfill(2)}")
    return d

def cambiar_estado_periodo(periodo_id: int, nuevo_estado: str):
    conn = get_db()
    cur = conn.execute("UPDATE periodos SET estado = ? WHERE id = ?", (nuevo_estado, periodo_id))
    conn.commit()
    if cur.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Periodo no encontrado")
    row = conn.execute("SELECT * FROM periodos WHERE id = ?", (periodo_id,)).fetchone()
    conn.close()
    return formato_periodo(row)

@app.get("/health")
def health():
    return {"status": "ok", "service": "catalogo_periodos"}

@app.get("/periodos")
def listar_periodos():
    conn = get_db()
    rows = conn.execute("SELECT * FROM periodos ORDER BY id ASC").fetchall()
    conn.close()
    return [formato_periodo(r) for r in rows]

@app.get("/periodos/{periodo_id}")
def obtener_periodo(periodo_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM periodos WHERE id = ?", (periodo_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Periodo no encontrado")
    return formato_periodo(row)

@app.put("/periodos/{periodo_id}/estado")
def actualizar_estado(periodo_id: int, data: EstadoUpdate):
    return cambiar_estado_periodo(periodo_id, data.estado)

@app.patch("/periodos/{periodo_id}/bloquear")
def bloquear_periodo(periodo_id: int):
    return cambiar_estado_periodo(periodo_id, "PROCESANDO")

@app.patch("/periodos/{periodo_id}/pagar")
def pagar_periodo(periodo_id: int):
    return cambiar_estado_periodo(periodo_id, "PAGADO")

@app.patch("/periodos/{periodo_id}/liberar")
def liberar_periodo(periodo_id: int):
    return cambiar_estado_periodo(periodo_id, "DISPONIBLE")