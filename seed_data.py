"""
Inserta datos de prueba en la base de datos.
Idempotente: omite registros que ya existan por su clave primaria.
"""
from datetime import date, datetime, timezone

from dotenv import load_dotenv

load_dotenv()

from database import SessionLocal
from models import Catalogo, Empleado, Jerarquia, Proveedor


def _omitir(label: str) -> None:
    print(f"  ⚠  {label} ya existe, se omite.")


def _ok(label: str) -> None:
    print(f"  ✓  {label} insertado.")


def seed_empleados(db) -> None:
    print("\n── Empleados ──")
    email = "admin@equimedica.com.ar"
    if db.query(Empleado).filter(Empleado.email == email).first():
        _omitir(f"Empleado {email}")
        return
    db.add(Empleado(
        email=email,
        nombre="Maria Laura Navarro",
        sector="Compras",
    ))
    db.commit()
    _ok(f"Empleado {email}")


def seed_jerarquia(db) -> None:
    print("\n── Jerarquía ──")
    email = "admin@equimedica.com.ar"
    if db.query(Jerarquia).filter(Jerarquia.email_empleado == email).first():
        _omitir(f"Jerarquía {email}")
        return
    db.add(Jerarquia(
        email_empleado="admin@equimedica.com.ar",
        nombre_empleado="Maria Laura Navarro",
        email_supervisor="admin@equimedica.com.ar",
        nombre_supervisor="Maria Laura Navarro",
        email_gerente="admin@equimedica.com.ar",
        nombre_gerente="Maria Laura Navarro",
    ))
    db.commit()
    _ok(f"Jerarquía para {email}")


def seed_catalogo(db) -> None:
    print("\n── Catálogo ──")
    items = [
        ("CAT-001", "Implante de cadera",     "Equipamiento"),
        ("CAT-002", "Tornillo cortical 3.5mm", "Insumos médicos"),
        ("CAT-003", "Placa de titanio",        "Insumos médicos"),
    ]
    for codigo, descripcion, categoria in items:
        if db.query(Catalogo).filter(Catalogo.codigo == codigo).first():
            _omitir(f"{codigo} — {descripcion}")
            continue
        db.add(Catalogo(codigo=codigo, descripcion=descripcion, categoria=categoria))
        _ok(f"{codigo} — {descripcion}")
    db.commit()


def seed_proveedores(db) -> None:
    print("\n── Proveedores ──")
    codigo = "PROV-0001"
    if db.query(Proveedor).filter(Proveedor.id_proveedor == codigo).first():
        _omitir(f"Proveedor {codigo}")
        return
    db.add(Proveedor(
        id_proveedor=codigo,
        razon_social="MedSupply Argentina SA",
        nombre_comercial="MedSupply Argentina",
        direccion="Av. Corrientes 1234",
        localidad="Ciudad de Buenos Aires",
        provincia="Buenos Aires",
        pais="Argentina",
        email="ventas@medsupply.com.ar",
        telefono="011-4321-5678",
        contacto="Jorge Pérez",
        horario="Lun-Vie 9 a 18hs",
        condicion_pago="30 días",
        rubro="Insumos médicos",
        moneda="ARS",
        cuit="30-71234567-8",
        condicion_iva="Responsable Inscripto",
        cbu_alias="medsupply.ventas",
        estado="Activo",
        fecha_alta=date.today(),
    ))
    db.commit()
    _ok(f"Proveedor {codigo} — MedSupply Argentina SA")


def main() -> None:
    print("═══ seed_data.py ═══")
    db = SessionLocal()
    try:
        seed_empleados(db)
        seed_jerarquia(db)
        seed_catalogo(db)
        seed_proveedores(db)
        print("\n✅ Seed completado.\n")
    finally:
        db.close()


if __name__ == "__main__":
    main()
