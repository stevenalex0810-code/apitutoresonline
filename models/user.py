from extensions import db
from sqlalchemy import Enum

class Usuario(db.Model):

    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)

    nombre = db.Column(db.String(100), nullable=False)

    correo = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    contrasena = db.Column(
        db.String(255),
        nullable=False
    )

    rol = db.Column(
        Enum(
            'estudiante',
            'tutor',
            'admin',
            name='user_role'
        ),
        nullable=False
    )

    estado = db.Column(
        Enum(
            'pendiente',
            'activo',
            'bloqueado',
            name='user_status'
        ),
        default='activo'
    )

    fecha_registro = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    foto_perfil = db.Column(db.String(255))

    def to_dict(self):

        return {
            "id": self.id,
            "nombre": self.nombre,
            "correo": self.correo,
            "rol": self.rol,
            "estado": self.estado,
            "foto_perfil": self.foto_perfil
        }