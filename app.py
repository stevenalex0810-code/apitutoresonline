from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from config import Config
from extensions import db, jwt

def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    db.init_app(app)
    jwt.init_app(app)

    from models.user import Usuario
    from models.student_profile import PerfilEstudiante
    from models.tutor_profile import PerfilTutor
    from models.tutor_subject import TutorMateria
    from models.tutoring import Tutoria
    from models.tutor_availability import DisponibilidadTutor
    from models.rating import Calificacion

    CORS(app)

    from routes.auth_routes import auth_bp

    app.register_blueprint(
        auth_bp,
        url_prefix="/api/auth"
    )


    from routes.tutor_routes import tutor_bp
    app.register_blueprint(
    tutor_bp,
    url_prefix="/api/tutores"
)

    from routes.tutorias_routes import tutoria_bp
    app.register_blueprint(
        tutoria_bp,
        url_prefix="/api/tutorias"
    )

    from routes.availability_routes import availability_bp
    app.register_blueprint(
    availability_bp,
    url_prefix="/api/disponibilidad"
)

    from routes.rating_routes import rating_bp
    app.register_blueprint(
    rating_bp,
    url_prefix="/api/calificaciones"
)

    from routes.notification_routes import notification_bp
    app.register_blueprint(
        notification_bp,
        url_prefix="/api/notificaciones"
    )

    from routes.payment_routes import payment_bp
    app.register_blueprint(
        payment_bp,
        url_prefix="/api/pagos"
    )

    from routes.student_routes import student_bp
    app.register_blueprint(
        student_bp,
        url_prefix="/api/estudiantes"
    )

    @app.route("/")
    def home():
        return {
            "message": "API funcionando"
        }

    return app

app = create_app()

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000
    )