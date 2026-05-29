from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from extensions import db

from models.tutoring import Tutoria
from models.user import Usuario
from models.student_profile import PerfilEstudiante
from models.tutor_profile import PerfilTutor

tutoria_bp = Blueprint(
    "tutorias",
    __name__
)

# ─── Helper para crear notificaciones sin bloquear el flujo principal ────────
def _notificar(usuario_id: int, titulo: str, mensaje: str):
    """Crea una notificación. Si falla no lanza excepción hacia el llamador."""
    try:
        from models.notification import Notificacion
        notif = Notificacion(
            usuario_id=usuario_id,
            titulo=titulo,
            mensaje=mensaje,
        )
        db.session.add(notif)
        db.session.commit()
    except Exception:
        db.session.rollback()


# ─── POST /api/tutorias/crear ─────────────────────────────────────────────────
@tutoria_bp.route("/crear", methods=["POST"])
@jwt_required()
def crear_tutoria():

    try:

        usuario_id = int(get_jwt_identity())

        data = request.get_json()

        usuario = Usuario.query.get(usuario_id)

        perfil_estudiante = PerfilEstudiante.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not perfil_estudiante:
            return jsonify({
                "error": "Perfil estudiante no encontrado"
            }), 404

        nueva_tutoria = Tutoria(
            estudiante_id=perfil_estudiante.id,
            tutor_id=data.get("tutor_id"),
            materia=data.get("materia"),
            tema_especifico=data.get("tema_especifico"),
            fecha_hora_programada=data.get("fecha_hora_programada"),
            estado="solicitada",
            tipo=data.get("tipo"),
            modalidad=data.get("modalidad")
        )

        db.session.add(nueva_tutoria)
        db.session.commit()  # commit de la tutoría primero

        # Notificar al tutor (no bloquea si falla)
        perfil_tutor = PerfilTutor.query.get(data.get("tutor_id"))
        if perfil_tutor and perfil_tutor.usuario_id:
            _notificar(
                usuario_id=perfil_tutor.usuario_id,
                titulo="Nueva solicitud de tutoría",
                mensaje=f"Has recibido una solicitud para la materia {data.get('materia')}."
            )

        return jsonify({
            "message": "Tutoría solicitada correctamente"
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# ─── GET /api/tutorias/mis-tutorias ──────────────────────────────────────────
@tutoria_bp.route("/mis-tutorias", methods=["GET"])
@jwt_required()
def obtener_tutorias():
    try:
        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)

        tutorias = []
        if usuario.rol == "estudiante":
            perfil = PerfilEstudiante.query.filter_by(usuario_id=usuario.id).first()
            if perfil:
                tutorias = Tutoria.query.filter_by(estudiante_id=perfil.id).all()
        elif usuario.rol == "tutor":
            perfil = PerfilTutor.query.filter_by(usuario_id=usuario.id).first()
            if perfil:
                tutorias = Tutoria.query.filter_by(tutor_id=perfil.id).all()

        resultado = []
        for tutoria in tutorias:
            tutor = PerfilTutor.query.get(tutoria.tutor_id)
            nombre_tutor = tutor.usuario.nombre if tutor and tutor.usuario else "Desconocido"

            tutoria_dict = tutoria.to_dict()
            tutoria_dict["tutor_nombre"] = nombre_tutor
            tutoria_dict["fecha_hora_programada"] = str(tutoria.fecha_hora_programada)
            # Serializar datetimes
            if tutoria_dict.get("fecha_creacion"):
                tutoria_dict["fecha_creacion"] = str(tutoria_dict["fecha_creacion"])
            resultado.append(tutoria_dict)

        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── PUT /api/tutorias/<id>/estado ───────────────────────────────────────────
@tutoria_bp.route("/<int:id>/estado", methods=["PUT"])
@jwt_required()
def actualizar_estado(id):

    try:

        data = request.get_json()
        nuevo_estado = data.get("estado")

        tutoria = Tutoria.query.get(id)

        if not tutoria:
            return jsonify({"error": "Tutoría no encontrada"}), 404

        tutoria.estado = nuevo_estado
        db.session.commit()  # commit del estado primero

        # Notificar al estudiante (no bloquea si falla)
        perfil_estudiante = PerfilEstudiante.query.get(tutoria.estudiante_id)
        if perfil_estudiante:
            estado_str = "aceptada" if nuevo_estado == "confirmada" else nuevo_estado
            _notificar(
                usuario_id=perfil_estudiante.usuario_id,
                titulo=f"Tutoría {estado_str}",
                mensaje=f"Tu tutoría de {tutoria.materia} ha sido {estado_str}."
            )

        return jsonify({"message": "Estado actualizado"}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# ─── DELETE /api/tutorias/<id> ────────────────────────────────────────────────
@tutoria_bp.route("/<int:id>", methods=["DELETE"])
@jwt_required()
def cancelar_tutoria(id):

    try:

        tutoria = Tutoria.query.get(id)

        if not tutoria:
            return jsonify({"error": "Tutoría no encontrada"}), 404

        tutoria.estado = "cancelada"
        db.session.commit()

        return jsonify({"message": "Tutoría cancelada"}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# ─── GET /api/tutorias/solicitudes ───────────────────────────────────────────
@tutoria_bp.route("/solicitudes", methods=["GET"])
@jwt_required()
def obtener_solicitudes():

    try:

        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)

        perfil_tutor = PerfilTutor.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not perfil_tutor:
            return jsonify({
                "error": "Perfil tutor no encontrado"
            }), 404

        tutorias = Tutoria.query.filter_by(
            tutor_id=perfil_tutor.id,
            estado="solicitada"
        ).all()

        resultado = []
        for tutoria in tutorias:

            # Obtener nombre del estudiante
            perfil_est = PerfilEstudiante.query.get(tutoria.estudiante_id)
            nombre_estudiante = (
                perfil_est.usuario.nombre
                if perfil_est and perfil_est.usuario
                else "Estudiante"
            )

            resultado.append({
                "id": tutoria.id,
                "materia": tutoria.materia,
                "tema_especifico": tutoria.tema_especifico,
                "fecha_hora_programada": str(tutoria.fecha_hora_programada),
                "modalidad": tutoria.modalidad,
                "estado": tutoria.estado,
                "estudiante_nombre": nombre_estudiante,
            })

        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── PUT /api/tutorias/actualizar_estado/<id> ────────────────────────────────
@tutoria_bp.route("/actualizar_estado/<int:id>", methods=["PUT"])
@jwt_required()
def actualizar_estado_v2(id):

    try:

        data = request.get_json()
        nuevo_estado = data.get("estado")

        tutoria = Tutoria.query.get(id)

        if not tutoria:
            return jsonify({"error": "Tutoría no encontrada"}), 404

        tutoria.estado = nuevo_estado
        db.session.commit()  # commit del estado primero

        # Notificar al estudiante (no bloquea si falla)
        perfil_estudiante = PerfilEstudiante.query.get(tutoria.estudiante_id)
        if perfil_estudiante:
            estado_str = "aceptada" if nuevo_estado == "confirmada" else nuevo_estado
            _notificar(
                usuario_id=perfil_estudiante.usuario_id,
                titulo=f"Tutoría {estado_str}",
                mensaje=f"Tu tutoría de {tutoria.materia} ha sido {estado_str}."
            )

        return jsonify({"message": "Estado actualizado"}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


# ─── GET /api/tutorias/mis-activas ───────────────────────────────────────────
# Tutorías del tutor en estados activos (confirmada, pagada, en_curso)
@tutoria_bp.route("/mis-activas", methods=["GET"])
@jwt_required()
def tutorias_activas_tutor():
    try:
        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)

        perfil_tutor = PerfilTutor.query.filter_by(usuario_id=usuario.id).first()
        if not perfil_tutor:
            return jsonify({"error": "Perfil tutor no encontrado"}), 404

        estados_activos = ["confirmada", "pagada", "en_curso"]
        tutorias = Tutoria.query.filter(
            Tutoria.tutor_id == perfil_tutor.id,
            Tutoria.estado.in_(estados_activos)
        ).order_by(Tutoria.fecha_hora_programada.asc()).all()

        resultado = []
        for tutoria in tutorias:
            perfil_est = PerfilEstudiante.query.get(tutoria.estudiante_id)
            nombre_est = "Estudiante"
            correo_est = ""
            if perfil_est and perfil_est.usuario:
                nombre_est = perfil_est.usuario.nombre
                correo_est = perfil_est.usuario.correo

            resultado.append({
                "id": tutoria.id,
                "materia": tutoria.materia,
                "tema_especifico": tutoria.tema_especifico or "",
                "fecha_hora_programada": str(tutoria.fecha_hora_programada) if tutoria.fecha_hora_programada else None,
                "modalidad": tutoria.modalidad,
                "tipo": tutoria.tipo,
                "estado": tutoria.estado,
                "estudiante_nombre": nombre_est,
                "estudiante_correo": correo_est,
            })

        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── PUT /api/tutorias/<id>/cancelar-confirmada ──────────────────────────────
# Permite al tutor cancelar una tutoría ya confirmada
@tutoria_bp.route("/<int:id>/cancelar-confirmada", methods=["PUT"])
@jwt_required()
def cancelar_confirmada(id):
    try:
        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)

        perfil_tutor = PerfilTutor.query.filter_by(usuario_id=usuario.id).first()
        if not perfil_tutor:
            return jsonify({"error": "Perfil tutor no encontrado"}), 404

        tutoria = Tutoria.query.get(id)
        if not tutoria:
            return jsonify({"error": "Tutoría no encontrada"}), 404

        if tutoria.tutor_id != perfil_tutor.id:
            return jsonify({"error": "No tienes permiso sobre esta tutoría"}), 403

        if tutoria.estado not in ["confirmada", "pagada", "en_curso"]:
            return jsonify({"error": f"No puedes cancelar una tutoría en estado '{tutoria.estado}'"}), 400

        tutoria.estado = "cancelada"
        db.session.commit()

        # Notificar al estudiante
        perfil_est = PerfilEstudiante.query.get(tutoria.estudiante_id)
        if perfil_est:
            _notificar(
                usuario_id=perfil_est.usuario_id,
                titulo="Tutoría cancelada",
                mensaje=f"El tutor ha cancelado la tutoría de {tutoria.materia}. Lamentamos los inconvenientes."
            )

        return jsonify({"message": "Tutoría cancelada correctamente"}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
