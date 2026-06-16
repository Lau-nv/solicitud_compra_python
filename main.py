from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
import os

load_dotenv()

import auth
from routers import docs, form_data, requerimientos, solicitudes

app = FastAPI(
    title="Sistema de Compras – Equimedica",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(requerimientos.router, prefix="/api")
app.include_router(solicitudes.router, prefix="/api")
app.include_router(docs.router)       # las rutas ya incluyen /api/
app.include_router(form_data.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"ok": True, "service": "solicitud-compra"}


# El mount de archivos estáticos va ÚLTIMO; de lo contrario captura las rutas /api/*
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
