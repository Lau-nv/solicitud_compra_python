"""
Módulo de solicitudes de compra formales.
Equivalente exacto de solicitudes.js de Apps Script.
"""
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from auth import require_rol, require_sesion
from database import get_db
from models import Requerimiento, Solicitud, Usuario
from schemas import (
    CrearSolicitudRequest,
    ResolverSolicitudBody,
    SolicitudOut,
    SolicitudesResponse,
    SesionData,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/solicitudes", tags=["solicitudes"])


def _generar_id_sol(db: Session) -> str:
    count = db.query(Solicitud).count()
    num = str(count + 1).zfill(4)
    fecha = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"SOL-{fecha}-{num}"


def _notificar_nueva_solicitud(
    db: Session,
    nombre_solicitante: str,
    id_sol: str,
    id_req: str,
    producto: str,
    urgencia: str,
) -> None:
    # Placeholder: busca emails de gerencia activos y loguea
    emails = [
        u.email for u in db.query(Usuario).filter(
            Usuario.rol == "gerencia", Usuario.activo.is_(True)
        ).all()
    ]
    logger.info(
        "NOTIFICACIÓN PENDIENTE → gerencia=%s | sol=%s | req=%s | solicitante=%s | producto=%s | urgencia=%s",
        emails, id_sol, id_req, nombre_solicitante, producto, urgencia,
    )


def _notificar_resolucion(
    email_sol: str,
    id_sol: str,
    producto: str,
    decision: str,
    obs: str,
    nombre_gerente: str,
) -> None:
    # Placeholder: notifica al solicitante
    logger.info(
        "NOTIFICACIÓN PENDIENTE → solicitante=%s | sol=%s | decision=%s | gerente=%s | obs=%s",
        email_sol, id_sol, decision, nombre_gerente, obs,
    )


def _to_out(s: Solicitud) -> SolicitudOut:
    return SolicitudOut(
        id=s.id_sol,
        id_req=s.id_req or "",
        fecha=s.fecha.strftime("%d/%m/%Y %H:%M") if s.fecha else "",
        solicitante=s.nombre_solicitante,
        requirente=s.nombre_requirente,
        sector=s.sector,
        producto=s.producto,
        descripcion=s.descripcion,
        cantidad=s.cantidad,
        unidad=s.unidad,
        urgencia=s.urgencia,
        categoria=s.categoria,
        proveedor=s.proveedor,
        precio=str(s.precio_estimado) if s.precio_estimado is not None else "",
        obs_sol=s.obs_solicitante,
        estado=s.estado,
        obs_gerencia=s.obs_gerencia,
        fecha_resolucion=s.fecha_resolucion.strftime("%d/%m/%Y %H:%M") if s.fecha_resolucion else "",
        oc_url=s.oc_url or "",
        oc_num=s.oc_num or "",
    )


@router.post("", response_model=dict)
def crear_solicitud(
    body: CrearSolicitudRequest,
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("solicitante", "admin")),
):
    """Equivalente de crearSolicitudDesdeReq()."""
    if not body.items:
        return {"ok": False, "mensaje": "Debe agregar al menos un ítem."}
    if not body.categoria:
        return {"ok": False, "mensaje": "La categoría es obligatoria."}

    items_validos = [it for it in body.items if it.producto and it.cantidad]
    if not items_validos:
        return {"ok": False, "mensaje": "Debe agregar al menos un ítem con producto y cantidad."}

    try:
        primer_item = items_validos[0]
        producto_res = (
            f"{primer_item.producto} y otros ({len(items_validos)} ítems)"
            if len(items_validos) > 1
            else primer_item.producto
        )
        total_estimado = sum(
            (float(it.precio or 0)) * (float(it.cantidad or 1))
            for it in items_validos
        )

        id_sol = _generar_id_sol(db)

        sol = Solicitud(
            id_sol=id_sol,
            id_req=body.id_req or "",
            fecha=datetime.now(timezone.utc),
            email_solicitante=sesion.email,
            nombre_solicitante=sesion.nombre,
            email_requirente=body.email_requirente or "",
            nombre_requirente=body.nombre_requirente or "",
            sector=body.sector or "",
            producto=producto_res,
            descripcion=primer_item.descripcion or "",
            cantidad=str(primer_item.cantidad or ""),
            unidad=primer_item.unidad or "",
            urgencia=body.urgencia or "",
            categoria=body.categoria,
            proveedor=body.proveedor or "",
            precio_estimado=total_estimado if total_estimado else None,
            obs_solicitante=body.observaciones or "",
            items=[it.model_dump() for it in items_validos],
            estado="Pendiente gerencia",
        )
        db.add(sol)

        # Si viene de un requerimiento, marcarlo como "Convertido a solicitud"
        if body.id_req:
            req = db.query(Requerimiento).filter(
                Requerimiento.id_req == body.id_req
            ).first()
            if req:
                req.estado = "Convertido a solicitud"
                req.observaciones = f"SOL: {id_sol}"

        db.commit()

        _notificar_nueva_solicitud(
            db, sesion.nombre, id_sol, body.id_req or "",
            producto_res, body.urgencia or "",
        )

        return {"ok": True, "idSol": id_sol}

    except Exception as e:
        logger.error("Error crearSolicitud: %s", str(e))
        db.rollback()
        return {"ok": False, "mensaje": "Error al crear la solicitud. Intente nuevamente."}


@router.get("/pendientes-gerencia", response_model=SolicitudesResponse)
def get_pendientes_gerencia(
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("gerencia", "admin")),
):
    """Equivalente de getSolicitudesPendientesGerencia()."""
    sols = (
        db.query(Solicitud)
        .filter(Solicitud.estado == "Pendiente gerencia")
        .order_by(Solicitud.fecha.desc())
        .all()
    )
    return SolicitudesResponse(ok=True, solicitudes=[_to_out(s) for s in sols])


@router.patch("/{id_sol}/resolver", response_model=dict)
def resolver_solicitud(
    id_sol: str,
    body: ResolverSolicitudBody,
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("gerencia", "admin")),
):
    """Equivalente de resolverSolicitud()."""
    sol = db.query(Solicitud).filter(Solicitud.id_sol == id_sol).first()
    if not sol:
        return {"ok": False, "mensaje": "Solicitud no encontrada."}

    try:
        sol.estado = body.decision
        sol.obs_gerencia = body.obs_gerencia or ""
        sol.fecha_resolucion = datetime.now(timezone.utc)
        db.commit()

        _notificar_resolucion(
            sol.email_solicitante, id_sol, sol.producto,
            body.decision, body.obs_gerencia or "", sesion.nombre,
        )
        return {"ok": True}

    except Exception as e:
        logger.error("Error resolverSolicitud: %s", str(e))
        db.rollback()
        return {"ok": False, "mensaje": "Error al procesar. Intente nuevamente."}


@router.get("/aprobadas", response_model=SolicitudesResponse)
def get_aprobadas(
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("admin", "solicitante")),
):
    """Equivalente de getSolicitudesAprobadas()."""
    sols = (
        db.query(Solicitud)
        .filter(Solicitud.estado == "Aprobada")
        .order_by(Solicitud.fecha.desc())
        .all()
    )
    return SolicitudesResponse(ok=True, solicitudes=[_to_out(s) for s in sols])


@router.get("/mis-solicitudes", response_model=SolicitudesResponse)
def get_mis_solicitudes(
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_sesion),
):
    """Equivalente de getMisSolicitudes()."""
    sols = (
        db.query(Solicitud)
        .filter(Solicitud.email_solicitante == sesion.email.lower().strip())
        .order_by(Solicitud.fecha.desc())
        .all()
    )
    return SolicitudesResponse(ok=True, solicitudes=[_to_out(s) for s in sols])
