from extensions import db
from sqlalchemy import Enum

class Pago(db.Model):
    __tablename__ = "pagos"
    id = db.Column(db.Integer, primary_key=True)
    tutoria_id = db.Column(db.Integer, db.ForeignKey("tutorias.id"), nullable=False)
    estudiante_id = db.Column(db.Integer, db.ForeignKey("perfil_estudiante.id"), nullable=False)
    tutor_id = db.Column(db.Integer, db.ForeignKey("perfil_tutor.id"), nullable=False)
    monto = db.Column(db.Numeric(10, 2), nullable=False)
    metodo_pago = db.Column(db.String(50), nullable=False)
    estado = db.Column(Enum('pendiente', 'completado', 'fallido', 'reembolsado', name='payment_status'), default='completado')
    fecha_pago = db.Column(db.DateTime, server_default=db.func.current_timestamp())

    tutoria = db.relationship("Tutoria", backref="pagos")
    estudiante = db.relationship("PerfilEstudiante", backref="pagos")
    tutor = db.relationship("PerfilTutor", backref="pagos")

    def to_dict(self):
        return {
            "id": self.id,
            "tutoria_id": self.tutoria_id,
            "estudiante_id": self.estudiante_id,
            "tutor_id": self.tutor_id,
            "monto": float(self.monto),
            "metodo_pago": self.metodo_pago,
            "estado": self.estado,
            "fecha_pago": str(self.fecha_pago)
        }
