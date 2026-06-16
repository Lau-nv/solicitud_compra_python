"""
Autenticación y gestión de usuarios.
Equivalente exacto de auth.js — misma lógica, mismas respuestas { ok, ... }.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from database import get_db
from models import Usuario
from schemas import (
    ActualizarUsuarioRequest,
    CrearUsuarioRequest,
    LoginRequest,
    LoginResponse,
    RespuestaError,
    RespuestaOk,
    SesionData,
    UsuariosResponse,
)
import os

router = APIRouter(prefix="/auth", tags=["auth"])

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-cambiar-en-produccion")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = int(os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "6"))

ROLES_DISPONIBLES = ["requirente", "solicitante", "gerencia", "admin"]

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ─── Helpers internos ────────────────────────────────────────────────────────

def crear_token_(email: str, nombre: str, rol: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    payload = {"sub": email, "nombre": nombre, "rol": rol, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def validar_sesion_(token: str) -> Optional[SesionData]:
    """Equivalente de validarSesion(token) en GAS. Retorna SesionData o None."""
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        nombre: str = payload.get("nombre")
        rol: str = payload.get("rol")
        if not email or not rol:
            return None
        return SesionData(email=email, nombre=nombre, rol=rol)
    except JWTError:
        return None


def _token_from_header(authorization: str = Header(default="")) -> str:
    """Extrae el token crudo del header 'Authorization: Bearer <token>'."""
    if authorization.startswith("Bearer "):
        return authorization[7:]
    return authorization


def require_sesion(authorization: str = Header(default="")) -> SesionData:
    sesion = validar_sesion_(_token_from_header(authorization))
    if not sesion:
        raise HTTPException(status_code=401, detail="Sesión inválida.")
    return sesion


def require_rol(*roles: str):
    def _dep(authorization: str = Header(default="")) -> SesionData:
        sesion = validar_sesion_(_token_from_header(authorization))
        if not sesion:
            raise HTTPException(status_code=401, detail="Sesión inválida.")
        if sesion.rol not in roles:
            raise HTTPException(status_code=403, detail="Sin permisos.")
        return sesion
    return _dep


def hash_contrasena_(contrasena: str) -> str:
    return pwd_context.hash(contrasena)


def verificar_contrasena_(contrasena: str, hash_: str) -> bool:
    return pwd_context.verify(contrasena, hash_)


# ─── Endpoints ───────────────────────────────────────────────────────────────

@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    email = body.email.lower().strip()
    usuario = db.query(Usuario).filter(Usuario.email == email).first()

    if not usuario:
        return LoginResponse(ok=False, mensaje="Email no encontrado.")
    if not usuario.activo:
        return LoginResponse(ok=False, mensaje="Usuario inactivo. Contacte al administrador.")
    if not verificar_contrasena_(body.contrasena, usuario.password_hash):
        return LoginResponse(ok=False, mensaje="Contraseña incorrecta.")

    token = crear_token_(usuario.email, usuario.nombre, usuario.rol)
    return LoginResponse(ok=True, token=token, nombre=usuario.nombre, rol=usuario.rol)


@router.post("/logout", response_model=RespuestaOk)
def logout():
    # JWT es stateless; el cliente descarta el token
    return RespuestaOk(ok=True)


@router.get("/usuarios", response_model=UsuariosResponse)
def listar_usuarios(
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("admin")),  # type: ignore[arg-type]
):
    usuarios = db.query(Usuario).all()
    return UsuariosResponse(
        ok=True,
        usuarios=[
            {"email": u.email, "nombre": u.nombre, "rol": u.rol, "activo": u.activo}
            for u in usuarios
        ],
    )


@router.post("/usuarios", response_model=dict)
def crear_usuario(
    body: CrearUsuarioRequest,
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("admin")),  # type: ignore[arg-type]
):
    email = body.email.lower().strip()

    if db.query(Usuario).filter(Usuario.email == email).first():
        return {"ok": False, "mensaje": "Ya existe un usuario con ese email."}

    if not body.email or not body.nombre or not body.contrasena or not body.rol:
        return {"ok": False, "mensaje": "Todos los campos son obligatorios."}

    usuario = Usuario(
        email=email,
        nombre=body.nombre.strip(),
        password_hash=hash_contrasena_(body.contrasena),
        rol=body.rol,
        activo=True,
    )
    db.add(usuario)
    db.commit()
    return {"ok": True}


@router.put("/usuarios", response_model=dict)
def actualizar_usuario(
    body: ActualizarUsuarioRequest,
    db: Session = Depends(get_db),
    sesion: SesionData = Depends(require_rol("admin")),  # type: ignore[arg-type]
):
    email = body.email.lower().strip()
    usuario = db.query(Usuario).filter(Usuario.email == email).first()

    if not usuario:
        return {"ok": False, "mensaje": "Usuario no encontrado."}

    if body.nombre is not None:
        usuario.nombre = body.nombre.strip()
    if body.rol is not None:
        usuario.rol = body.rol
    if body.activo is not None:
        usuario.activo = body.activo
    if body.nueva_contrasena:
        usuario.password_hash = hash_contrasena_(body.nueva_contrasena)

    db.commit()
    return {"ok": True}
