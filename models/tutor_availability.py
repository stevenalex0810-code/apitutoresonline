from extensions import db
class DisponibilidadTutor(db.Model):

    __tablename__ = "disponibilidad_tutor"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    tutor_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "perfil_tutor.id",
            ondelete="CASCADE"
        )
    )

    dia_semana = db.Column(
        db.Integer,
        nullable=False
    )

    hora_inicio = db.Column(
        db.Time,
        nullable=False
    )

    hora_fin = db.Column(
        db.Time,
        nullable=False
    )

    def to_dict(self):

        return {
            "id": self.id,
            "tutor_id": self.tutor_id,
            "dia_semana": self.dia_semana,
            "hora_inicio": str(self.hora_inicio),
            "hora_fin": str(self.hora_fin)
        }