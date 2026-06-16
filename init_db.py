"""
Equivalente de prepararEstructura() en GAS.
Crea todas las tablas si no existen y opcionalmente crea el primer usuario admin.
"""
import sys
from datetime import date
from getpass import getpass

from dotenv import load_dotenv

load_dotenv()

from database import engine, SessionLocal
from models import Base, Catalogo, Jerarquia, Usuario
from auth import hash_contrasena_

CATEGORIAS = [
    "Insumos médicos", "Medicamentos", "Equipamiento",
    "Mantenimiento", "Servicios", "Administrativo",
    "Informática", "Otros",
]


def crear_tablas():
    Base.metadata.create_all(bind=engine)
    print("✓ Tablas creadas (o ya existían).")


def crear_admin_inicial(email: str, nombre: str, contrasena: str):
    db = SessionLocal()
    try:
        email = email.lower().strip()
        if db.query(Usuario).filter(Usuario.email == email).first():
            print(f"⚠  Ya existe un usuario con el email {email}. Se omite.")
            return
        admin = Usuario(
            email=email,
            nombre=nombre.strip(),
            password_hash=hash_contrasena_(contrasena),
            rol="admin",
            activo=True,
        )
        db.add(admin)
        db.commit()
        print(f"✓ Usuario admin creado: {email}")
    finally:
        db.close()


def main():
    crear_tablas()

    db = SessionLocal()
    try:
        total = db.query(Usuario).count()
    finally:
        db.close()

    if total > 0:
        print(f"ℹ  Ya existen {total} usuario(s) en la base de datos. No se crea admin.")
        return

    print("\n─── Crear primer usuario administrador ───")
    email = input("Email: ").strip()
    if not email:
        print("Email vacío, se omite la creación del admin.")
        return

    nombre = input("Nombre completo: ").strip()
    if not nombre:
        print("Nombre vacío, se omite.")
        return

    contrasena = getpass("Contraseña (mínimo 4 caracteres): ")
    if len(contrasena) < 4:
        print("Contraseña muy corta, se omite.")
        return

    crear_admin_inicial(email, nombre, contrasena)


if __name__ == "__main__":
    main()
