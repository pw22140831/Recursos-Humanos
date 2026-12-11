import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import ReciboNomina
from consumer import iniciar_consumidor

Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    hilo = threading.Thread(target=iniciar_consumidor, daemon=True)
    hilo.start()
    yield

app = FastAPI(title="Servicio 5 - Worker A (Recibos CFDI + DLQ)", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

@app.get("/recibos")
def listar_recibos(db: Session = Depends(get_db)):
    return db.query(ReciboNomina).order_by(ReciboNomina.id.desc()).all()

@app.get("/health")
def health():
    return {"status": "ok"}