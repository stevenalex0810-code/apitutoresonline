from extensions import db

class PerfilEstudiante(db.Model):

    __tablename__ = "perfil_estudiante"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "usuarios.id",
            ondelete="CASCADE"
        )
    )

    nivel_educativo = db.Column(
        db.String(100)
    )

    areas_interes = db.Column(
        db.Text
    )

    usuario = db.relationship(
        "Usuario",
        backref="perfil_estudiante"
    )

    def to_dict(self):

        return {
            "id": self.id,
            "usuario_id": self.usuario_id,
            "nivel_educativo": self.nivel_educativo,
            "areas_interes": self.areas_interes
        }