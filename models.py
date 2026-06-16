from sqlalchemy import Boolean, Column, Date, DateTime, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from database import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    email         = Column(String, primary_key=True)
    nombre        = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    rol           = Column(String, nullable=False)
    activo        = Column(Boolean, nullable=False, default=True)


class Empleado(Base):
    __tablename__ = "empleados"

    email  = Column(String, primary_key=True)
    nombre = Column(String, nullable=False)
    sector = Column(String, nullable=False, default="")


class Jerarquia(Base):
    __tablename__ = "jerarquia"

    email_empleado    = Column(String, primary_key=True)
    nombre_empleado   = Column(String, nullable=False, default="")
    email_supervisor  = Column(String, nullable=False, default="")
    nombre_supervisor = Column(String, nullable=False, default="")
    email_gerente     = Column(String, nullable=False, default="")
    nombre_gerente    = Column(String, nullable=False, default="")


class Requerimiento(Base):
    __tablename__ = "requerimientos"

    id_req       = Column(String, primary_key=True)
    fecha        = Column(DateTime(timezone=True), nullable=False)
    email        = Column(String, nullable=False)
    nombre       = Column(String, nullable=False, default="")
    sector       = Column(String, nullable=False, default="")
    producto     = Column(String, nullable=False)
    descripcion  = Column(Text, nullable=False, default="")
    cantidad     = Column(String, nullable=False)
    unidad       = Column(String, nullable=False, default="Unidades")
    urgencia     = Column(String, nullable=False)
    justificacion = Column(Text, nullable=False, default="")
    estado       = Column(String, nullable=False, default="Enviado")
    observaciones = Column(Text, nullable=False, default="")


class Solicitud(Base):
    __tablename__ = "solicitudes"

    id_sol            = Column(String, primary_key=True)
    id_req            = Column(String, nullable=False, default="")
    fecha             = Column(DateTime(timezone=True), nullable=False)
    email_solicitante = Column(String, nullable=False)
    nombre_solicitante = Column(String, nullable=False, default="")
    email_requirente  = Column(String, nullable=False, default="")
    nombre_requirente = Column(String, nullable=False, default="")
    sector            = Column(String, nullable=False, default="")
    producto          = Column(String, nullable=False, default="")
    descripcion       = Column(Text, nullable=False, default="")
    cantidad          = Column(String, nullable=False, default="")
    unidad            = Column(String, nullable=False, default="")
    urgencia          = Column(String, nullable=False, default="")
    categoria         = Column(String, nullable=False, default="")
    proveedor         = Column(String, nullable=False, default="")
    precio_estimado   = Column(Numeric(14, 2), nullable=True)
    obs_solicitante   = Column(Text, nullable=False, default="")
    items             = Column(JSONB, nullable=True)
    estado            = Column(String, nullable=False, default="Pendiente gerencia")
    obs_gerencia      = Column(Text, nullable=False, default="")
    fecha_resolucion  = Column(DateTime(timezone=True), nullable=True)
    oc_url            = Column(String, nullable=True)
    oc_num            = Column(String, nullable=True)


class Proveedor(Base):
    __tablename__ = "proveedores"

    id_proveedor    = Column(String, primary_key=True)
    razon_social    = Column(String, nullable=False)
    nombre_comercial = Column(String, nullable=False, default="")
    direccion       = Column(String, nullable=False, default="")
    localidad       = Column(String, nullable=False, default="")
    provincia       = Column(String, nullable=False, default="")
    pais            = Column(String, nullable=False, default="Argentina")
    email           = Column(String, nullable=False, default="")
    telefono        = Column(String, nullable=False, default="")
    contacto        = Column(String, nullable=False, default="")
    horario         = Column(String, nullable=False, default="")
    condicion_pago  = Column(String, nullable=False, default="")
    rubro           = Column(String, nullable=False, default="")
    moneda          = Column(String, nullable=False, default="ARS")
    cuit            = Column(String, nullable=False, default="")
    condicion_iva   = Column(String, nullable=False, default="")
    cbu_alias       = Column(String, nullable=False, default="")
    estado          = Column(String, nullable=False, default="Activo")
    fecha_alta      = Column(Date, nullable=True)


class Catalogo(Base):
    __tablename__ = "catalogo"

    codigo      = Column(String, primary_key=True)
    descripcion = Column(String, nullable=False)
    categoria   = Column(String, nullable=False, default="")
