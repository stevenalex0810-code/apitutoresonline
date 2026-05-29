from extensions import db

class Calificacion(db.Model):

    __tablename__ = "calificaciones"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    tutoria_id = db.Column(
        db.Integer,
        db.ForeignKey("tutorias.id")
    )

    estudiante_id = db.Column(
        db.Integer,
        db.ForeignKey("perfil_estudiante.id")
    )

    tutor_id = db.Column(
        db.Integer,
        db.ForeignKey("perfil_tutor.id")
    )

    puntuacion = db.Column(
        db.Integer,
        nullable=False
    )

    comentario = db.Column(
        db.Text
    )

    estado_comentario = db.Column(
        db.String(50),
        default="publicado"
    )

    fecha_calificacion = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    def to_dict(self):

        return {
            "id": self.id,
            "tutoria_id": self.tutoria_id,
            "estudiante_id": self.estudiante_id,
            "tutor_id": self.tutor_id,
            "puntuacion": self.puntuacion,
            "comentario": self.comentario,
            "estado_comentario": self.estado_comentario,
            "fecha_calificacion": self.fecha_calificacion
        }