from extensions import db
from sqlalchemy import Enum

class Tutoria(db.Model):

    __tablename__ = "tutorias"

    id = db.Column(db.Integer, primary_key=True)

    estudiante_id = db.Column(
        db.Integer,
        db.ForeignKey("perfil_estudiante.id")
    )

    tutor_id = db.Column(
        db.Integer,
        db.ForeignKey("perfil_tutor.id")
    )

    materia = db.Column(
        db.String(100),
        nullable=False
    )

    tema_especifico = db.Column(
        db.Text
    )

    fecha_hora_programada = db.Column(
        db.DateTime
    )

    estado = db.Column(
        Enum(
            'solicitada',
            'pagada',
            'confirmada',
            'en_curso',
            'completada',
            'cancelada',
            'reembolsada',
            name='booking_status'
        ),
        default='solicitada'
    )

    tipo = db.Column(
        Enum(
            'programada',
            'bajo_demanda',
            name='booking_type'
        ),
        nullable=False
    )

    modalidad = db.Column(
        Enum(
            'virtual',
            'presencial',
            name='modality'
        ),
        nullable=False
    )

    enlace_videoconferencia = db.Column(
        db.String(255)
    )

    coordenadas_encuentro = db.Column(
        db.String(255)
    )

    fecha_creacion = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp()
    )

    estudiante = db.relationship("PerfilEstudiante", backref="tutorias_relacion")
    tutor = db.relationship("PerfilTutor", backref="tutorias_relacion")

    def to_dict(self):

        return {
            "id": self.id,
            "estudiante_id": self.estudiante_id,
            "tutor_id": self.tutor_id,
            "materia": self.materia,
            "tema_especifico": self.tema_especifico,
            "fecha_hora_programada": self.fecha_hora_programada,
            "estado": self.estado,
            "tipo": self.tipo,
            "modalidad": self.modalidad,
            "enlace_videoconferencia": self.enlace_videoconferencia,
            "coordenadas_encuentro": self.coordenadas_encuentro,
            "fecha_creacion": self.fecha_creacion
        }