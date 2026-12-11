from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import sqlite3

app = FastAPI(title="Servicio 2 - Empleados y Asistencias")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "servicio_2.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS empleados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            puesto TEXT NOT NULL,
            departamento TEXT NOT NULL DEFAULT 'Operaciones',
            salario_diario REAL NOT NULL,
            salario_base REAL NOT NULL,
            dias_trabajados INTEGER NOT NULL DEFAULT 15,
            clabe TEXT NOT NULL DEFAULT '012180001234567890',
            activo INTEGER NOT NULL DEFAULT 1
        )
    """)
    count = conn.execute("SELECT COUNT(*) FROM empleados").fetchone()[0]
    if count == 0:
        empleados_seed = [
            ("Ana García López", "Analista Financiero", "Finanzas", 850.0, 12750.0, 15, "012180001122334455", 1),
            ("Carlos Mendoza Ruiz", "Coordinador de Logística", "Operaciones", 950.0, 14250.0, 15, "012180005566778899", 1),
            ("Sofía Hernández Cruz", "Especialista de Reclutamiento", "Recursos Humanos", 780.0, 11700.0, 15, "012180009988776655", 1),
        ]
        conn.executemany(
            """INSERT INTO empleados
               (nombre, puesto, departamento, salario_diario, salario_base, dias_trabajados, clabe, activo)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            empleados_seed,
        )
    conn.commit()
    conn.close()

init_db()

def formato_empleado(row):
    d = dict(row)
    dias = d.get("dias_trabajados", 15)
    clabe_val = d.get("clabe", "012180001234567890")
    d["dias_trabajados"] = dias
    d["dias_asistidos"] = dias
    d["clabe"] = clabe_val
    d["cuenta_clabe"] = clabe_val
    d.setdefault("rfc", "XAXX010101000")
    d.setdefault("email", "empleado@empresa.com")
    return d

class EmpleadoIn(BaseModel):
    nombre: str
    puesto: str
    departamento: str = "Operaciones"
    salario_diario: float
    dias_trabajados: int = 15
    clabe: str = "012180001234567890"
    activo: bool = True

class EmpleadoUpdate(BaseModel):
    nombre: Optional[str] = None
    puesto: Optional[str] = None
    departamento: Optional[str] = None
    salario_diario: Optional[float] = None
    dias_trabajados: Optional[int] = None
    clabe: Optional[str] = None
    activo: Optional[bool] = None

@app.get("/health")
def health():
    return {"status": "ok", "service": "usuarios_empleados"}

@app.get("/empleados")
def listar_empleados():
    conn = get_db()
    rows = conn.execute("SELECT * FROM empleados ORDER BY id ASC").fetchall()
    conn.close()
    return [formato_empleado(r) for r in rows]

@app.get("/empleados/{empleado_id}")
def obtener_empleado(empleado_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM empleados WHERE id = ?", (empleado_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Empleado no encontrado")
    return formato_empleado(row)

@app.post("/empleados", status_code=201)
def crear_empleado(emp: EmpleadoIn):
    salario_quincenal = round(emp.salario_diario * emp.dias_trabajados, 2)
    conn = get_db()
    cur = conn.execute(
        """INSERT INTO empleados
           (nombre, puesto, departamento, salario_diario, salario_base, dias_trabajados, clabe, activo)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            emp.nombre.strip(),
            emp.puesto.strip(),
            emp.departamento.strip(),
            emp.salario_diario,
            salario_quincenal,
            emp.dias_trabajados,
            emp.clabe.strip(),
            1 if emp.activo else 0,
        ),
    )
    conn.commit()
    nuevo = conn.execute("SELECT * FROM empleados WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return formato_empleado(nuevo)

@app.put("/empleados/{empleado_id}")
def actualizar_empleado(empleado_id: int, emp: EmpleadoUpdate):
    conn = get_db()
    actual = conn.execute("SELECT * FROM empleados WHERE id = ?", (empleado_id,)).fetchone()
    if not actual:
        conn.close()
        raise HTTPException(status_code=404, detail="Empleado no encontrado")

    nombre = emp.nombre.strip() if emp.nombre is not None else actual["nombre"]
    puesto = emp.puesto.strip() if emp.puesto is not None else actual["puesto"]
    departamento = emp.departamento.strip() if emp.departamento is not None else actual["departamento"]
    salario_diario = emp.salario_diario if emp.salario_diario is not None else actual["salario_diario"]
    dias_trabajados = emp.dias_trabajados if emp.dias_trabajados is not None else actual["dias_trabajados"]
    clabe = emp.clabe.strip() if emp.clabe is not None else actual["clabe"]
    activo = (1 if emp.activo else 0) if emp.activo is not None else actual["activo"]
    salario_base = round(salario_diario * dias_trabajados, 2)

    conn.execute(
        """UPDATE empleados
           SET nombre = ?, puesto = ?, departamento = ?, salario_diario = ?,
               salario_base = ?, dias_trabajados = ?, clabe = ?, activo = ?
           WHERE id = ?""",
        (nombre, puesto, departamento, salario_diario, salario_base, dias_trabajados, clabe, activo, empleado_id),
    )
    conn.commit()
    actualizado = conn.execute("SELECT * FROM empleados WHERE id = ?", (empleado_id,)).fetchone()
    conn.close()
    return formato_empleado(actualizado)

@app.delete("/empleados/{empleado_id}")
def eliminar_empleado(empleado_id: int):
    conn = get_db()
    cur = conn.execute("DELETE FROM empleados WHERE id = ?", (empleado_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Empleado no encontrado")
    return {"mensaje": "Empleado eliminado correctamente"}