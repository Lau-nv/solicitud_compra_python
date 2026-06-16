"""
Módulo de requerimientos de necesidad.
Equivalente exacto de requerimientos.js de Apps Script.
"""
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth import require_rol, require_sesion
from database import get_db
from models import Catalogo, Empleado, Jerarquia, Requerimiento
from schemas import (
    CatalogoItemOut,
    DatosFormRequerimientoResponse,
    EnviarRequerimientoRequest,
    PatchEstadoReqBody,
    RequerimientoOut,
    RequerimientosResponse,
    SesionData,
)

URGENCIAS = ["Alta", "Media", "Baja"]
UNIDADES = ["Unidades", "Kg", "Litros", "Metros", "Cajas", "Pares", "Juegos", "Otro"]

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/requerimientos", tags=["requerimientos"])

ESTADOS_PENDIENTES = ["Enviado", "En revisión"]


def _generar_id_req(db: Session) -> str:
    count = db.query(Requerimiento).count()
    num = str(count + 1).zfill(4)
    fecha = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"REQ-{fecha}-{num}"


def _get_sector_empleado(email: str, db: Session) -> str:
    emp = db.query(Empleado).filter(Empleado.email == email.lower().strip()).first()
    return (emp.sector or "") if emp else ""


def _notificar_nuevo_requerimiento(
    email_supervisor: str,
    nombre_requirente: str,
    id_req: str,
    producto: str,
    descripcion: str,
    urgencia: str,
) -> None:
    # Placeholder: log solamente; envío real de email se implementa después
    logger.info(
        "NOTIFICACIÓN PENDIENTE → supervisor=%s | requirente=%s | id=%s | producto=%s | urgencia=%s",
        email_supervisor,
        nombre_requirente,
        id_req,
        producto,
        urgencia,
    )


def _to_out(r: Requerimiento) -> RequerimientoOut:
    return RequerimientoOut(
        id=r.id_req,
        fecha=r.fecha.strftime("%d/%m/%Y %H:%M") if r.fecha else "",
        email=r.email,
        nombre=r.nombre,
        sector=r.sector,
        producto=r.producto,
        descripcion=r.descripcion,
        cantidad=r.cantidad,
        unidad=r.unidad,
        urgencia=r.urgencia,
        justificacion=r.justificacion,
        estado=r.estado,
        obs=r.observaciones,
    )


@router.get("/form-data", response_model=DatosFormRequerimientoResponse)
def get_datos_form(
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


@router.post("", response_model=dict)
def enviar_requerimiento(
    body: EnviarRequerimientoRequest,
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_sesion),
):
    """Equivalente de enviarRequerimiento()."""
    if not body.producto:
        return {"ok": False, "mensaje": "El producto es obligatorio."}
    if not body.descripcion:
        return {"ok": False, "mensaje": "La descripción es obligatoria."}
    if not body.cantidad:
        return {"ok": False, "mensaje": "La cantidad es obligatoria."}
    if not body.urgencia:
        return {"ok": False, "mensaje": "La urgencia es obligatoria."}

    try:
        id_req = _generar_id_req(db)
        sector = _get_sector_empleado(sesion.email, db)

        req = Requerimiento(
            id_req=id_req,
            fecha=datetime.now(timezone.utc),
            email=sesion.email,
            nombre=sesion.nombre,
            sector=sector,
            producto=body.producto,
            descripcion=body.descripcion,
            cantidad=body.cantidad,
            unidad=body.unidad or "Unidades",
            urgencia=body.urgencia,
            justificacion=body.justificacion or "",
            estado="Enviado",
            observaciones="",
        )
        db.add(req)
        db.commit()

        jerarquia = db.query(Jerarquia).filter(
            Jerarquia.email_empleado == sesion.email.lower().strip()
        ).first()
        if jerarquia and jerarquia.email_supervisor:
            _notificar_nuevo_requerimiento(
                jerarquia.email_supervisor,
                sesion.nombre,
                id_req,
                body.producto,
                body.descripcion,
                body.urgencia,
            )

        return {"ok": True, "idReq": id_req}

    except Exception as e:
        logger.error("Error enviarRequerimiento: %s", str(e))
        db.rollback()
        return {"ok": False, "mensaje": "Error al guardar. Intente nuevamente."}


@router.get("/mis-requerimientos", response_model=RequerimientosResponse)
def get_mis_requerimientos(
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_sesion),
):
    """Equivalente de getMisRequerimientos()."""
    reqs = (
        db.query(Requerimiento)
        .filter(Requerimiento.email == sesion.email.lower().strip())
        .order_by(Requerimiento.fecha.desc())
        .all()
    )
    return RequerimientosResponse(ok=True, requerimientos=[_to_out(r) for r in reqs])


@router.get("/pendientes", response_model=RequerimientosResponse)
def get_pendientes(
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("solicitante", "admin")),
):
    """Equivalente de getRequerimientosPendientesSolicitante()."""
    query = db.query(Requerimiento).filter(
        Requerimiento.estado.in_(ESTADOS_PENDIENTES)
    )

    if sesion.rol != "admin":
        # Solicitante solo ve los requerimientos de su equipo (subordinados directos)
        jerarquias = db.query(Jerarquia).filter(
            Jerarquia.email_supervisor == sesion.email.lower().strip()
        ).all()
        emails_equipo = {j.email_empleado.lower().strip() for j in jerarquias}
        query = query.filter(Requerimiento.email.in_(emails_equipo))

    reqs = query.order_by(Requerimiento.fecha.desc()).all()
    return RequerimientosResponse(ok=True, requerimientos=[_to_out(r) for r in reqs])


@router.patch("/{id_req}", response_model=dict)
def actualizar_estado_req(
    id_req: str,
    body: PatchEstadoReqBody,
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_sesion),
):
    """Equivalente de actualizarEstadoReq()."""
    req = db.query(Requerimiento).filter(Requerimiento.id_req == id_req).first()
    if not req:
        return {"ok": False, "mensaje": "Requerimiento no encontrado."}

    req.estado = body.nuevo_estado
    if body.obs is not None:
        req.observaciones = body.obs

    db.commit()
    return {"ok": True}
