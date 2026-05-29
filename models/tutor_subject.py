from extensions import db

class TutorMateria(db.Model):

    __tablename__ = "tutor_materias"

    id = db.Column(db.Integer, primary_key=True)

    tutor_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "perfil_tutor.id",
            ondelete="CASCADE"
        )
    )

    materia = db.Column(
        db.String(100),
        nullable=False
    )

    def to_dict(self):

        return {
            "id": self.id,
            "tutor_id": self.tutor_id,
            "materia": self.materia
        }