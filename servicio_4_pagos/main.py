import uuid
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import TransaccionDispersion
from schemas import DispersionRequest, DispersionOut

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Servicio 4 - Dispersión Bancaria / Pagos", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

LIMITE_TESORERIA = 25000.0

@app.get("/pagos", response_model=list[DispersionOut])
def listar_pagos(db: Session = Depends(get_db)):
    return db.query(TransaccionDispersion).order_by(TransaccionDispersion.id.desc()).all()

@app.post("/pagos/dispersar", response_model=DispersionOut, status_code=201)
def dispersar_nomina(req: DispersionRequest, db: Session = Depends(get_db)):
    ref = f"SPEI-{uuid.uuid4().hex[:8].upper()}"

    if req.simular_fallo or req.monto > LIMITE_TESORERIA or req.monto <= 0:
        motivo = (
            "Fallo bancario simulado para prueba de Rollback"
            if req.simular_fallo
            else f"Fondos insuficientes en cuenta dispersora (límite: ${LIMITE_TESORERIA})"
        )
        tx = TransaccionDispersion(
            referencia_spei=ref,
            empleado_id=req.empleado_id,
            periodo_id=req.periodo_id,
            cuenta_clabe=req.cuenta_clabe,
            monto=req.monto,
            estado="RECHAZADO",
            motivo=motivo,
        )
        db.add(tx)
        db.commit()
        raise HTTPException(status_code=402, detail=motivo)

    tx = TransaccionDispersion(
        referencia_spei=ref,
        empleado_id=req.empleado_id,
        periodo_id=req.periodo_id,
        cuenta_clabe=req.cuenta_clabe,
        monto=req.monto,
        estado="AUTORIZADO",
        motivo="Transferencia SPEI dispersada exitosamente",
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx

@app.get("/health")
def health():
    return {"status": "ok"}