from extensions import db
from sqlalchemy import Enum

class PerfilTutor(db.Model):

    __tablename__ = "perfil_tutor"

    id = db.Column(db.Integer, primary_key=True)

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id", ondelete="CASCADE")
    )

    formacion_academica = db.Column(db.Text)

    experiencia = db.Column(db.Text)

    nivel_educativo_imparte = db.Column(
        db.String(100)
    )

    modalidad = db.Column(
        Enum(
            'virtual',
            'presencial',
            name='modality'
        )
    )

    precio_por_sesion = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    calificacion_promedio = db.Column(
        db.Numeric(3, 2),
        default=5.00
    )

    disponible_ahora = db.Column(
        db.Boolean,
        default=False
    )

    estado_revision = db.Column(
        db.String(50),
        default='pendiente'
    )

    usuario = db.relationship(
        "Usuario",
        backref="perfil_tutor"
    )

    def to_dict(self):

        return {
            "id": self.id,
            "usuario_id": self.usuario_id,
            "nombre": self.usuario.nombre,
            "correo": self.usuario.correo,
            "formacion_academica": self.formacion_academica,
            "experiencia": self.experiencia,
            "nivel_educativo_imparte": self.nivel_educativo_imparte,
            "modalidad": self.modalidad,
            "precio_por_sesion": float(self.precio_por_sesion),
            "calificacion_promedio": float(self.calificacion_promedio) if self.calificacion_promedio is not None else 0.0,
            "disponible_ahora": self.disponible_ahora,
            "foto_perfil": self.usuario.foto_perfil
        }