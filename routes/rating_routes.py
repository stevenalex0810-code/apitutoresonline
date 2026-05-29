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
from models.tutoring import Tutoria

rating_bp = Blueprint(
    "ratings",
    __name__
)

# ─────────────────────────────────────────────────────────
# POST /api/calificaciones/  → Crear calificación
# ─────────────────────────────────────────────────────────
@rating_bp.route("/", methods=["POST"])
@jwt_required()
def crear_calificacion():

    try:

        usuario_id = int(get_jwt_identity())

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

        tutor_id   = data.get("tutor_id")
        tutoria_id = data.get("tutoria_id")
        puntuacion = data.get("puntuacion")

        # Validar rango de puntuación
        if puntuacion is None or not (1 <= int(puntuacion) <= 5):
            return jsonify({
                "error": "La puntuación debe estar entre 1 y 5"
            }), 400

        # Verificar que no haya calificado esta tutoría antes
        ya_calificada = Calificacion.query.filter_by(
            tutoria_id=tutoria_id,
            estudiante_id=perfil_estudiante.id
        ).first()

        if ya_calificada:
            return jsonify({
                "error": "Ya has calificado esta tutoría"
            }), 409

        nueva_calificacion = Calificacion(

            tutoria_id=tutoria_id,

            estudiante_id=perfil_estudiante.id,

            tutor_id=tutor_id,

            puntuacion=int(puntuacion),

            comentario=data.get("comentario")
        )

        db.session.add(nueva_calificacion)

        db.session.commit()

        # ACTUALIZAR PROMEDIO DEL TUTOR

        promedio = db.session.query(
            func.avg(Calificacion.puntuacion)
        ).filter_by(
            tutor_id=tutor_id
        ).scalar()

        tutor = PerfilTutor.query.get(tutor_id)

        if tutor and promedio is not None:
            tutor.calificacion_promedio = round(float(promedio), 2)
            db.session.commit()

        return jsonify({
            "message": "Calificación agregada correctamente",
            "promedio_actual": float(tutor.calificacion_promedio) if tutor and tutor.calificacion_promedio else 0.0
        }), 201

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# ─────────────────────────────────────────────────────────
# GET /api/calificaciones/tutor/<tutor_id>
# → Calificaciones de un tutor + estadísticas
# ─────────────────────────────────────────────────────────
@rating_bp.route("/tutor/<int:tutor_id>", methods=["GET"])
def obtener_calificaciones(tutor_id):

    try:

        calificaciones = Calificacion.query.filter_by(
            tutor_id=tutor_id
        ).order_by(Calificacion.fecha_calificacion.desc()).all()

        resultado = []
        for calificacion in calificaciones:
            cal_dict = calificacion.to_dict()
            # Convertir datetime a string
            if cal_dict.get("fecha_calificacion"):
                cal_dict["fecha_calificacion"] = str(cal_dict["fecha_calificacion"])
            try:
                estudiante = PerfilEstudiante.query.get(calificacion.estudiante_id)
                cal_dict["estudiante_nombre"] = (
                    estudiante.usuario.nombre
                    if estudiante and estudiante.usuario
                    else "Anónimo"
                )
                cal_dict["estudiante_foto"] = (
                    estudiante.usuario.foto_perfil
                    if estudiante and estudiante.usuario
                    else None
                )
            except Exception:
                cal_dict["estudiante_nombre"] = "Anónimo"
                cal_dict["estudiante_foto"] = None
            resultado.append(cal_dict)

        # Estadísticas
        total = len(resultado)
        promedio = round(
            sum(c["puntuacion"] for c in resultado) / total, 2
        ) if total > 0 else 0.0

        # Histograma: cuántas calificaciones de cada estrella (1-5)
        histograma = {str(i): 0 for i in range(1, 6)}
        for c in resultado:
            estrellas = str(c["puntuacion"])
            if estrellas in histograma:
                histograma[estrellas] += 1

        return jsonify({
            "calificaciones": resultado,
            "estadisticas": {
                "total": total,
                "promedio": promedio,
                "histograma": histograma
            }
        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# ─────────────────────────────────────────────────────────
# GET /api/calificaciones/mis-calificaciones
# → Calificaciones recibidas (para un tutor autenticado)
# ─────────────────────────────────────────────────────────
@rating_bp.route("/mis-calificaciones", methods=["GET"])
@jwt_required()
def mis_calificaciones():

    try:

        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)

        if not usuario or usuario.rol != "tutor":
            return jsonify({
                "error": "Solo tutores pueden ver sus propias calificaciones"
            }), 403

        perfil_tutor = PerfilTutor.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not perfil_tutor:
            return jsonify({
                "error": "Perfil de tutor no encontrado"
            }), 404

        calificaciones = Calificacion.query.filter_by(
            tutor_id=perfil_tutor.id
        ).order_by(Calificacion.fecha_calificacion.desc()).all()

        resultado = []
        for cal in calificaciones:
            cal_dict = cal.to_dict()
            if cal_dict.get("fecha_calificacion"):
                cal_dict["fecha_calificacion"] = str(cal_dict["fecha_calificacion"])
            try:
                estudiante = PerfilEstudiante.query.get(cal.estudiante_id)
                cal_dict["estudiante_nombre"] = (
                    estudiante.usuario.nombre
                    if estudiante and estudiante.usuario
                    else "Anónimo"
                )
            except Exception:
                cal_dict["estudiante_nombre"] = "Anónimo"
            resultado.append(cal_dict)

        total = len(resultado)
        promedio = round(
            sum(c["puntuacion"] for c in resultado) / total, 2
        ) if total > 0 else 0.0

        histograma = {str(i): 0 for i in range(1, 6)}
        for c in resultado:
            estrellas = str(c["puntuacion"])
            if estrellas in histograma:
                histograma[estrellas] += 1

        return jsonify({
            "calificaciones": resultado,
            "estadisticas": {
                "total": total,
                "promedio": promedio,
                "histograma": histograma
            }
        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# ─────────────────────────────────────────────────────────
# GET /api/calificaciones/verificar/<tutoria_id>
# → Verifica si el estudiante ya calificó esa tutoría
# ─────────────────────────────────────────────────────────
@rating_bp.route("/verificar/<int:tutoria_id>", methods=["GET"])
@jwt_required()
def verificar_calificacion(tutoria_id):

    try:

        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)

        perfil_estudiante = PerfilEstudiante.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not perfil_estudiante:
            return jsonify({"calificado": False}), 200

        calificacion = Calificacion.query.filter_by(
            tutoria_id=tutoria_id,
            estudiante_id=perfil_estudiante.id
        ).first()

        return jsonify({
            "calificado": calificacion is not None,
            "calificacion": calificacion.to_dict() if calificacion else None
        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# ─────────────────────────────────────────────────────────
# DELETE /api/calificaciones/<id>
# → El estudiante elimina su propia calificación
# ─────────────────────────────────────────────────────────
@rating_bp.route("/<int:calificacion_id>", methods=["DELETE"])
@jwt_required()
def eliminar_calificacion(calificacion_id):

    try:

        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)

        perfil_estudiante = PerfilEstudiante.query.filter_by(
            usuario_id=usuario.id
        ).first()

        calificacion = Calificacion.query.get(calificacion_id)

        if not calificacion:
            return jsonify({"error": "Calificación no encontrada"}), 404

        # Solo el estudiante que la creó puede eliminarla (o un admin)
        if usuario.rol != "admin" and (
            not perfil_estudiante or calificacion.estudiante_id != perfil_estudiante.id
        ):
            return jsonify({
                "error": "No tienes permiso para eliminar esta calificación"
            }), 403

        tutor_id = calificacion.tutor_id
        db.session.delete(calificacion)
        db.session.commit()

        # Recalcular promedio del tutor
        promedio = db.session.query(
            func.avg(Calificacion.puntuacion)
        ).filter_by(tutor_id=tutor_id).scalar()

        tutor = PerfilTutor.query.get(tutor_id)
        if tutor:
            tutor.calificacion_promedio = round(float(promedio), 2) if promedio else 0.0
            db.session.commit()

        return jsonify({"message": "Calificación eliminada correctamente"}), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500
