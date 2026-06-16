from __future__ import annotations
from datetime import date, datetime
from decimal import Decimal
from typing import Any, List, Optional
from pydantic import BaseModel, EmailStr, field_validator


# ─── Respuestas genéricas ────────────────────────────────────────────────────

class RespuestaOk(BaseModel):
    ok: bool = True


class RespuestaError(BaseModel):
    ok: bool = False
    mensaje: str


# ─── Auth ───────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    email: str
    contrasena: str


class LoginResponse(BaseModel):
    ok: bool
    token: Optional[str] = None
    nombre: Optional[str] = None
    rol: Optional[str] = None
    mensaje: Optional[str] = None


class SesionData(BaseModel):
    email: str
    nombre: str
    rol: str


# ─── Usuarios ───────────────────────────────────────────────────────────────

class UsuarioOut(BaseModel):
    email: str
    nombre: str
    rol: str
    activo: bool

    model_config = {"from_attributes": True}


class UsuariosResponse(BaseModel):
    ok: bool
    usuarios: Optional[List[UsuarioOut]] = None
    mensaje: Optional[str] = None


class CrearUsuarioRequest(BaseModel):
    email: str
    nombre: str
    contrasena: str
    rol: str

    @field_validator("email")
    @classmethod
    def email_lower(cls, v: str) -> str:
        return v.lower().strip()

    @field_validator("rol")
    @classmethod
    def rol_valido(cls, v: str) -> str:
        roles = ["requirente", "solicitante", "gerencia", "admin"]
        if v not in roles:
            raise ValueError(f"Rol inválido. Opciones: {roles}")
        return v


class ActualizarUsuarioRequest(BaseModel):
    email: str
    nombre: Optional[str] = None
    rol: Optional[str] = None
    activo: Optional[bool] = None
    nueva_contrasena: Optional[str] = None

    @field_validator("email")
    @classmethod
    def email_lower(cls, v: str) -> str:
        return v.lower().strip()

    @field_validator("rol")
    @classmethod
    def rol_valido(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        roles = ["requirente", "solicitante", "gerencia", "admin"]
        if v not in roles:
            raise ValueError(f"Rol inválido. Opciones: {roles}")
        return v


# ─── Requerimientos ─────────────────────────────────────────────────────────

class RequerimientoOut(BaseModel):
    id: str
    fecha: str
    email: str
    nombre: str
    sector: str
    producto: str
    descripcion: str
    cantidad: str
    unidad: str
    urgencia: str
    justificacion: str
    estado: str
    obs: str


class RequerimientosResponse(BaseModel):
    ok: bool
    requerimientos: Optional[List[RequerimientoOut]] = None
    mensaje: Optional[str] = None


class EnviarRequerimientoRequest(BaseModel):
    producto: str
    descripcion: str
    cantidad: str
    unidad: Optional[str] = "Unidades"
    urgencia: str
    justificacion: Optional[str] = ""


class ActualizarEstadoReqRequest(BaseModel):
    id_req: str
    nuevo_estado: str
    obs: Optional[str] = None


class PatchEstadoReqBody(BaseModel):
    nuevo_estado: str
    obs: Optional[str] = None


# ─── Solicitudes ─────────────────────────────────────────────────────────────

class ItemSolicitud(BaseModel):
    producto: Optional[str] = ""
    descripcion: Optional[str] = ""
    codigo: Optional[str] = ""
    cantidad: Optional[Any] = ""
    unidad: Optional[str] = ""
    precio: Optional[Any] = None


class SolicitudOut(BaseModel):
    id: str
    id_req: str
    fecha: str
    solicitante: str
    requirente: str
    sector: str
    producto: str
    descripcion: str
    cantidad: str
    unidad: str
    urgencia: str
    categoria: str
    proveedor: str
    precio: str
    obs_sol: str
    estado: str
    obs_gerencia: str
    fecha_resolucion: str
    oc_url: str
    oc_num: str


class SolicitudesResponse(BaseModel):
    ok: bool
    solicitudes: Optional[List[SolicitudOut]] = None
    mensaje: Optional[str] = None


class CrearSolicitudRequest(BaseModel):
    id_req: Optional[str] = ""
    email_requirente: Optional[str] = ""
    nombre_requirente: Optional[str] = ""
    sector: Optional[str] = ""
    urgencia: Optional[str] = ""
    categoria: str
    proveedor: Optional[str] = ""
    observaciones: Optional[str] = ""
    items: List[ItemSolicitud]


class ResolverSolicitudRequest(BaseModel):
    id_sol: str
    decision: str
    obs_gerencia: Optional[str] = ""

    @field_validator("decision")
    @classmethod
    def decision_valida(cls, v: str) -> str:
        if v not in ["Aprobada", "Rechazada"]:
            raise ValueError("Decisión inválida. Use 'Aprobada' o 'Rechazada'.")
        return v


class ResolverSolicitudBody(BaseModel):
    """Body para PATCH /api/solicitudes/{id_sol}/resolver — sin id_sol (viene del path)."""
    decision: str
    obs_gerencia: Optional[str] = ""

    @field_validator("decision")
    @classmethod
    def decision_valida(cls, v: str) -> str:
        if v not in ["Aprobada", "Rechazada"]:
            raise ValueError("Decisión inválida. Use 'Aprobada' o 'Rechazada'.")
        return v


# ─── Proveedores ─────────────────────────────────────────────────────────────

class ProveedorOut(BaseModel):
    id_proveedor: str
    razon_social: str
    nombre_comercial: str
    direccion: str
    localidad: str
    provincia: str
    pais: str
    email: str
    telefono: str
    contacto: str
    horario: str
    condicion_pago: str
    rubro: str
    moneda: str
    cuit: str
    condicion_iva: str
    cbu_alias: str
    estado: str
    fecha_alta: Optional[date] = None

    model_config = {"from_attributes": True}


class CrearProveedorRequest(BaseModel):
    razon_social: str
    nombre_comercial: Optional[str] = ""
    direccion: Optional[str] = ""
    localidad: Optional[str] = ""
    provincia: Optional[str] = ""
    pais: Optional[str] = "Argentina"
    email: Optional[str] = ""
    telefono: Optional[str] = ""
    contacto: Optional[str] = ""
    horario: Optional[str] = ""
    condicion_pago: Optional[str] = ""
    rubro: Optional[str] = ""
    moneda: Optional[str] = "ARS"
    cuit: Optional[str] = ""
    condicion_iva: Optional[str] = ""
    cbu_alias: Optional[str] = ""


class ProveedorResponse(BaseModel):
    ok: bool
    proveedor: Optional[ProveedorOut] = None
    mensaje: Optional[str] = None


class ProveedoresResponse(BaseModel):
    ok: bool
    proveedores: Optional[List[ProveedorOut]] = None
    mensaje: Optional[str] = None


# ─── Catálogo / form data ────────────────────────────────────────────────────

class CatalogoItemOut(BaseModel):
    codigo: str
    descripcion: str
    categoria: str

    model_config = {"from_attributes": True}


class DatosFormRequerimientoResponse(BaseModel):
    ok: bool
    catalogo: Optional[List[CatalogoItemOut]] = None
    urgencias: Optional[List[str]] = None
    unidades: Optional[List[str]] = None
    sector: Optional[str] = None
    mensaje: Optional[str] = None
