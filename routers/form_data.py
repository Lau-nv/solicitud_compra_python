"""
Endpoints de datos de formulario de uso general.
GET /api/form-data          — alias de /api/requerimientos/form-data (catálogo + urgencias + unidades + sector)
GET /api/form-data/categorias — lista de categorías para el modal de solicitud
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth import require_sesion
from database import get_db
from models import Catalogo, Empleado
from schemas import CatalogoItemOut, DatosFormRequerimientoResponse, SesionData
from routers.requerimientos import URGENCIAS, UNIDADES, _get_sector_empleado

CATEGORIAS = [
    "Insumos médicos", "Medicamentos", "Equipamiento",
    "Mantenimiento", "Servicios", "Administrativo",
    "Informática", "Otros",
]

router = APIRouter(prefix="/form-data", tags=["form-data"])


@router.get("", response_model=DatosFormRequerimientoResponse)
def get_form_data(
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_sesion),
):
    catalogo = db.query(Catalogo).all()
    sector = _get_sector_empleado(sesion.email, db)
    return DatosFormRequerimientoResponse(
        ok=True,
        catalogo=[CatalogoItemOut.model_validate(c) for c in catalogo],
        urgencias=URGENCIAS,
        unidades=UNIDADES,
        sector=sector,
    )


@router.get("/categorias", response_model=dict)
def get_categorias(
    sesion: SesionData = Depends(require_sesion),
):
    return {"ok": True, "categorias": CATEGORIAS}
