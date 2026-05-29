from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from sqlalchemy import func

from extensions import db

from models.rating import Calificacion
from models.user import Usuario
from models.student_profile import PerfilEstudiante
from models.tutor_profile import PerfilTutor

rating_bp = Blueprint(
    "ratings",
    __name__
)

@rating_bp.route("/", methods=["POST"])
@jwt_required()
def crear_calificacion():

    try:

        usuario_id = get_jwt_identity()

        usuario = Usuario.query.get(usuario_id)

        if not usuario:

            return jsonify({
                "error": "Usuario no encontrado"
            }), 404

        if usuario.rol != "estudiante":

            return jsonify({
                "error": "Solo estudiantes pueden calificar"
            }), 403

        perfil_estudiante = PerfilEstudiante.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not perfil_estudiante:

            return jsonify({
                "error": "Perfil estudiante no encontrado"
            }), 404

        data = request.get_json()

        nueva_calificacion = Calificacion(

            tutoria_id=data.get("tutoria_id"),

            estudiante_id=perfil_estudiante.id,

            tutor_id=data.get("tutor_id"),

            puntuacion=data.get("puntuacion"),

            comentario=data.get("comentario")
        )

        db.session.add(nueva_calificacion)

        db.session.commit()

        # ACTUALIZAR PROMEDIO

        promedio = db.session.query(
            func.avg(Calificacion.puntuacion)
        ).filter_by(
            tutor_id=data.get("tutor_id")
        ).scalar()

        tutor = PerfilTutor.query.get(
            data.get("tutor_id")
        )

        tutor.calificacion_promedio = round(
            float(promedio),
            2
        )

        db.session.commit()

        return jsonify({
            "message": "Calificación agregada correctamente",
            "promedio_actual": tutor.calificacion_promedio
        }), 201

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@rating_bp.route("/tutor/<int:tutor_id>", methods=["GET"])
def obtener_calificaciones(tutor_id):

    try:

        calificaciones = Calificacion.query.filter_by(
            tutor_id=tutor_id
        ).all()

        resultado = []
        for calificacion in calificaciones:
            cal_dict = calificacion.to_dict()
            try:
                estudiante = PerfilEstudiante.query.get(calificacion.estudiante_id)
                cal_dict["estudiante_nombre"] = estudiante.usuario.nombre if estudiante and estudiante.usuario else "Anónimo"
            except Exception:
                cal_dict["estudiante_nombre"] = "Anónimo"
            resultado.append(cal_dict)

        return jsonify(resultado), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500