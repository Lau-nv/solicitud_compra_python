"""
Módulo de proveedores y generación de órdenes de compra.
Equivalente de docs.js + crearProveedor() de Apps Script.
PDF generado con reportlab en lugar de Google Docs.
"""
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from auth import require_rol, require_sesion
from database import get_db
from models import Proveedor, Solicitud
from schemas import SesionData

logger = logging.getLogger(__name__)

router = APIRouter(tags=["docs"])

# Directorio donde se guardan los PDFs de OC
OCS_DIR = Path(__file__).resolve().parent.parent / "static" / "ocs"
OCS_DIR.mkdir(parents=True, exist_ok=True)


# ─── Helpers de precio ────────────────────────────────────────────────────────

def _parse_precio(val: Any) -> float:
    """Equivalente de parsePrecioNumeric_(): acepta '1.234,56', '1234.56', etc."""
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = re.sub(r'[$\s]', '', str(val).strip())
    if not s:
        return 0.0
    last_dot = s.rfind('.')
    last_comma = s.rfind(',')
    if last_dot != -1 and last_comma != -1:
        if last_comma > last_dot:
            s = s.replace('.', '').replace(',', '.')
        else:
            s = s.replace(',', '')
    elif last_comma != -1:
        s = s.replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return 0.0


def _fmt_ars(num: float) -> str:
    """Equivalente de formatPrecioARS_(): '$ 1.234,56'"""
    if num is None:
        return ''
    sign = '-' if num < 0 else ''
    abs_n = abs(num)
    int_part, dec_part = f"{abs_n:.2f}".split('.')
    int_fmt = re.sub(r'\B(?=(\d{3})+(?!\d))', '.', int_part)
    return f"{sign}$ {int_fmt},{dec_part}"


# ─── Búsqueda de proveedor ────────────────────────────────────────────────────

def _extraer_codigo(nombre: str) -> str:
    """Si el nombre viene como 'PROV-0001 — Razón Social', extrae el código."""
    if ' — ' in nombre:
        return nombre.split(' — ')[0].strip()
    if ' - ' in nombre:
        return nombre.split(' - ')[0].strip()
    return nombre.strip()


def _buscar_proveedor_db(nombre: str, db: Session) -> Optional[Proveedor]:
    """Busca por id_proveedor o nombre_comercial, igual que obtenerDatosProveedor_()."""
    if not nombre or not nombre.strip():
        return None
    codigo = _extraer_codigo(nombre)
    prov = db.query(Proveedor).filter(
        Proveedor.id_proveedor.ilike(codigo)
    ).first()
    if not prov:
        prov = db.query(Proveedor).filter(
            Proveedor.nombre_comercial.ilike(nombre.strip())
        ).first()
    return prov


# ─── Generación de OC número ─────────────────────────────────────────────────

def _generar_num_oc(db: Session) -> str:
    """OC-NNNN basado en la cantidad de OCs ya generadas."""
    count = db.query(Solicitud).filter(Solicitud.oc_num.isnot(None)).count()
    return f"OC-{str(count + 1).zfill(4)}"


# ─── Generación PDF con reportlab ────────────────────────────────────────────

def _generar_pdf_oc(
    num_oc: str,
    fecha: str,
    prov: Dict,
    items: list,
    subtotal: float,
    monto_iva: float,
    total: float,
    dest_path: Path,
) -> None:
    """Genera el PDF de la OC con el mismo contenido que la plantilla Google Docs."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
    )

    doc = SimpleDocTemplate(
        str(dest_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    azul = colors.HexColor('#023E8A')
    gris = colors.HexColor('#F7FAFC')
    gris_borde = colors.HexColor('#CBD5E0')

    normal = ParagraphStyle('n', parent=styles['Normal'], fontSize=9, leading=13)
    bold9 = ParagraphStyle('b9', parent=normal, fontName='Helvetica-Bold')
    titulo = ParagraphStyle('tit', parent=styles['Normal'], fontSize=20,
                            fontName='Helvetica-Bold', textColor=colors.white)
    subtitulo = ParagraphStyle('sub', parent=styles['Normal'], fontSize=10,
                               fontName='Helvetica-Bold', textColor=azul)

    story = []

    # ── Encabezado ──────────────────────────────────────────────────────────
    header_data = [
        [Paragraph('<font color="white"><b>EQUIMEDICA</b></font>', titulo),
         Paragraph(f'<b>ORDEN DE COMPRA</b><br/><font size="14">{num_oc}</font>', subtitulo)],
    ]
    header_table = Table(header_data, colWidths=[10 * cm, 7 * cm])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), azul),
        ('BACKGROUND', (1, 0), (1, 0), gris),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('LEFTPADDING', (0, 0), (0, 0), 12),
        ('RIGHTPADDING', (1, 0), (1, 0), 12),
        ('BOX', (0, 0), (-1, -1), 0.5, gris_borde),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 0.4 * cm))

    # ── Datos del proveedor ─────────────────────────────────────────────────
    story.append(Paragraph('Datos del proveedor', subtitulo))
    story.append(Spacer(1, 0.2 * cm))

    prov_rows = [
        ['Razón Social',    prov.get('razon_social', ''),   'Fecha',        fecha],
        ['Dirección',       prov.get('direccion', ''),      'C.U.I.T.',     prov.get('cuit', '')],
        ['Localidad',       prov.get('localidad', ''),      'Condición IVA',prov.get('condicion_iva', '')],
        ['Provincia',       prov.get('provincia', ''),      '',             ''],
    ]
    col_w = [2.8 * cm, 6.2 * cm, 2.8 * cm, 5.2 * cm]
    prov_table = Table(
        [[Paragraph(f'<b>{r[0]}</b>', normal), Paragraph(str(r[1]), normal),
          Paragraph(f'<b>{r[2]}</b>', normal), Paragraph(str(r[3]), normal)]
         for r in prov_rows],
        colWidths=col_w,
    )
    prov_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.3, gris_borde),
        ('BACKGROUND', (0, 0), (0, -1), gris),
        ('BACKGROUND', (2, 0), (2, -1), gris),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(prov_table)
    story.append(Spacer(1, 0.4 * cm))

    # ── Tabla de ítems ──────────────────────────────────────────────────────
    story.append(Paragraph('Ítems', subtitulo))
    story.append(Spacer(1, 0.2 * cm))

    item_header = [
        Paragraph('<b>Descripción</b>', bold9),
        Paragraph('<b>Cant.</b>', bold9),
        Paragraph('<b>Precio unit.</b>', bold9),
        Paragraph('<b>Subtotal</b>', bold9),
    ]
    item_rows = [item_header]
    for it in items:
        p = _parse_precio(it.get('precio', 0))
        q = float(it.get('cantidad') or 1)
        desc = it.get('producto', '') or ''
        if it.get('descripcion'):
            desc += f" — {it['descripcion']}"
        unidad = it.get('unidad', '') or ''
        cant_txt = f"{it.get('cantidad', '')} {unidad}".strip()
        item_rows.append([
            Paragraph(desc, normal),
            Paragraph(cant_txt, normal),
            Paragraph(_fmt_ars(p), normal),
            Paragraph(_fmt_ars(p * q), normal),
        ])

    # Rellena hasta 5 filas mínimo para que se vea la tabla
    while len(item_rows) < 6:
        item_rows.append([Paragraph('', normal)] * 4)

    items_table = Table(item_rows, colWidths=[9 * cm, 2.5 * cm, 2.75 * cm, 2.75 * cm])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), azul),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.3, gris_borde),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, gris]),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 0.4 * cm))

    # ── Totales ─────────────────────────────────────────────────────────────
    totales_data = [
        ['Subtotal',     _fmt_ars(subtotal)],
        ['Descuento',    _fmt_ars(0)],
        ['IVA (21%)',    _fmt_ars(monto_iva)],
        ['TOTAL',        _fmt_ars(total)],
    ]
    totales_table = Table(
        [[Paragraph(f'<b>{r[0]}</b>' if r[0] == 'TOTAL' else r[0], normal),
          Paragraph(f'<b>{r[1]}</b>' if r[0] == 'TOTAL' else r[1], normal)]
         for r in totales_data],
        colWidths=[13.5 * cm, 3.5 * cm],
        hAlign='RIGHT',
    )
    totales_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('GRID', (0, 0), (-1, -1), 0.3, gris_borde),
        ('BACKGROUND', (0, -1), (-1, -1), azul),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(totales_table)

    doc.build(story)


# ─── Endpoints ───────────────────────────────────────────────────────────────

@router.get("/api/proveedores/verificar", response_model=dict)
def verificar_proveedor(
    nombre: str = Query(default=""),
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("admin", "solicitante")),
):
    """Equivalente de verificarProveedor()."""
    if not nombre or not nombre.strip():
        return {"ok": True, "encontrado": False}

    encontrado = _buscar_proveedor_db(nombre, db) is not None
    return {"ok": True, "encontrado": encontrado}


@router.post("/api/proveedores", response_model=dict)
def crear_proveedor(
    body: dict,
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("admin", "solicitante")),
):
    """Equivalente de crearProveedor()."""
    razon_social = (body.get("razon_social") or "").strip()
    cuit = (body.get("cuit") or "").strip()
    if not razon_social:
        return {"ok": False, "mensaje": "La razón social es obligatoria."}
    if not cuit:
        return {"ok": False, "mensaje": "El CUIT es obligatorio."}

    try:
        count = db.query(Proveedor).count()
        codigo = f"PROV-{str(count + 1).zfill(4)}"

        prov = Proveedor(
            id_proveedor=codigo,
            razon_social=razon_social,
            nombre_comercial=razon_social,
            direccion=body.get("direccion") or "",
            localidad=body.get("localidad") or "",
            provincia=body.get("provincia") or "",
            pais="Argentina",
            email="",
            telefono="",
            contacto="",
            horario="",
            condicion_pago="",
            rubro="",
            moneda="ARS",
            cuit=cuit,
            condicion_iva=body.get("condicion_iva") or "Responsable Inscripto",
            cbu_alias="",
            estado="Activo",
            fecha_alta=datetime.now(timezone.utc).date(),
        )
        db.add(prov)
        db.commit()
        return {"ok": True, "codigo": codigo}

    except Exception as e:
        logger.error("Error crearProveedor: %s", str(e))
        db.rollback()
        return {"ok": False, "mensaje": "Error al guardar el proveedor."}


@router.post("/api/solicitudes/{id_sol}/generar-oc", response_model=dict)
def generar_oc(
    id_sol: str,
    body: dict,
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("admin", "solicitante")),
):
    """Equivalente de generarOCdesdeSolicitud().
    Genera un PDF con reportlab en lugar de una copia de Google Docs.
    """
    sol = db.query(Solicitud).filter(Solicitud.id_sol == id_sol).first()
    if not sol:
        return {"ok": False, "mensaje": "Solicitud no encontrada."}
    if sol.estado != "Aprobada":
        return {"ok": False, "mensaje": "La solicitud debe estar aprobada para generar OC."}

    try:
        # ── Ítems: usar columna JSONB o caer en campos individuales ──────────
        items: list = sol.items or []
        if not items:
            items = [{
                "producto":    sol.producto or "",
                "descripcion": sol.descripcion or "",
                "cantidad":    sol.cantidad or "1",
                "unidad":      sol.unidad or "",
                "precio":      str(sol.precio_estimado or 0),
            }]

        # ── Datos del proveedor ──────────────────────────────────────────────
        datos_prov_override = body.get("datos_proveedor")
        if datos_prov_override:
            prov_dict = {
                "razon_social":  datos_prov_override.get("razon_social") or sol.proveedor,
                "direccion":     datos_prov_override.get("direccion") or "",
                "localidad":     datos_prov_override.get("localidad") or "",
                "provincia":     datos_prov_override.get("provincia") or "",
                "cuit":          datos_prov_override.get("cuit") or "",
                "condicion_iva": datos_prov_override.get("condicion_iva") or "",
            }
        else:
            prov_db = _buscar_proveedor_db(sol.proveedor or "", db)
            if prov_db:
                prov_dict = {
                    "razon_social":  prov_db.razon_social,
                    "direccion":     prov_db.direccion,
                    "localidad":     prov_db.localidad,
                    "provincia":     prov_db.provincia,
                    "cuit":          prov_db.cuit,
                    "condicion_iva": prov_db.condicion_iva,
                }
            else:
                prov_dict = {
                    "razon_social":  sol.proveedor or "",
                    "direccion": "", "localidad": "", "provincia": "",
                    "cuit": "", "condicion_iva": "",
                }

        # ── Cálculos (IVA 21%) ───────────────────────────────────────────────
        subtotales = [
            _parse_precio(it.get("precio", 0)) * float(it.get("cantidad") or 1)
            for it in items
        ]
        subtotal = sum(subtotales)
        monto_iva = subtotal * 0.21
        total = subtotal + monto_iva

        # ── Fecha ────────────────────────────────────────────────────────────
        if sol.fecha_resolucion:
            fecha_fmt = sol.fecha_resolucion.strftime("%d/%m/%Y")
        else:
            fecha_fmt = datetime.now(timezone.utc).strftime("%d/%m/%Y")

        # ── Número de OC ─────────────────────────────────────────────────────
        num_oc = _generar_num_oc(db)

        # ── Nombre de archivo (sanitizado) ───────────────────────────────────
        razon_safe = re.sub(r'[/\\:*?"<>|]', '', prov_dict["razon_social"])[:40]
        nombre_oc = f"{num_oc} — {razon_safe}"
        filename = f"{num_oc}.pdf"
        dest_path = OCS_DIR / filename

        # ── Generar PDF ───────────────────────────────────────────────────────
        _generar_pdf_oc(
            num_oc=num_oc,
            fecha=fecha_fmt,
            prov=prov_dict,
            items=items,
            subtotal=subtotal,
            monto_iva=monto_iva,
            total=total,
            dest_path=dest_path,
        )

        url_oc = f"/ocs/{filename}"

        # ── Persistir en la solicitud ─────────────────────────────────────────
        sol.oc_num = num_oc
        sol.oc_url = url_oc
        db.commit()

        return {"ok": True, "url": url_oc, "nombre": nombre_oc, "numOC": num_oc}

    except Exception as e:
        logger.error("Error generarOC: %s", str(e))
        db.rollback()
        return {"ok": False, "mensaje": f"Error al generar la OC: {e}"}
