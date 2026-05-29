from app import create_app
from extensions import db
from models.tutor_profile import PerfilTutor

app = create_app()
with app.app_context():
    tutores = PerfilTutor.query.filter(PerfilTutor.calificacion_promedio == 0.00).all()
    for tutor in tutores:
        tutor.calificacion_promedio = 5.00
    db.session.commit()
    print(f"Updated {len(tutores)} tutors")
