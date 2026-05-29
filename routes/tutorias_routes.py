from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from extensions import db

from models.tutoring import Tutoria
from models.user import Usuario
from models.student_profile import PerfilEstudiante

tutoria_bp = Blueprint(
    "tutorias",
    __name__
)

@tutoria_bp.route("/crear", methods=["POST"])
@jwt_required()
def crear_tutoria():

    try:

        usuario_id = get_jwt_identity()

        data = request.get_json()

        usuario = Usuario.query.get(
            usuario_id
        )

        perfil_estudiante = \
            PerfilEstudiante.query.filter_by(
                usuario_id=usuario.id
            ).first()

        if not perfil_estudiante:

            return jsonify({
                "error":
                    "Perfil estudiante no encontrado"
            }), 404

        nueva_tutoria = Tutoria(

            estudiante_id=
                perfil_estudiante.id,

            tutor_id=
                data.get("tutor_id"),

            materia=
                data.get("materia"),

            tema_especifico=
                data.get(
                    "tema_especifico"
                ),

            fecha_hora_programada=
                data.get(
                    "fecha_hora_programada"
                ),

            estado="solicitada",

            tipo=
                data.get("tipo"),

            modalidad=
                data.get("modalidad")
        )

        db.session.add(
            nueva_tutoria
        )

        from models.notification import Notificacion
        from models.tutor_profile import PerfilTutor
        from datetime import datetime
        perfil_tutor = PerfilTutor.query.get(data.get("tutor_id"))
        if perfil_tutor and perfil_tutor.usuario_id:
            notificacion = Notificacion(
                usuario_id=perfil_tutor.usuario_id,
                titulo="Nueva solicitud de tutoría",
                mensaje=f"Has recibido una solicitud para la materia {data.get('materia')}.",
                fecha_creacion=datetime.utcnow()
            )
            db.session.add(notificacion)

        db.session.commit()

        return jsonify({

            "message":
                "Tutoría solicitada correctamente"

        }), 201

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@tutoria_bp.route("/mis-tutorias", methods=["GET"])
@jwt_required()
def obtener_tutorias():
    try:
        usuario_id = int(get_jwt_identity())
        from models.user import Usuario
        usuario = Usuario.query.get(usuario_id)
        
        if not usuario:
            return jsonify({"error": "Usuario no encontrado"}), 404
            
        tutorias = []
        if usuario.rol == "estudiante":
            from models.student_profile import PerfilEstudiante
            perfil = PerfilEstudiante.query.filter_by(usuario_id=usuario.id).first()
            if perfil:
                tutorias = Tutoria.query.filter_by(estudiante_id=perfil.id).all()
        elif usuario.rol == "tutor":
            from models.tutor_profile import PerfilTutor
            perfil = PerfilTutor.query.filter_by(usuario_id=usuario.id).first()
            if perfil:
                tutorias = Tutoria.query.filter_by(tutor_id=perfil.id).all()
                
        resultado = []
        from models.tutor_profile import PerfilTutor
        from models.student_profile import PerfilEstudiante
        
        for tutoria in tutorias:
            # Buscar tutor
            tutor = PerfilTutor.query.get(tutoria.tutor_id)
            nombre_tutor = tutor.usuario.nombre if tutor and tutor.usuario else "Desconocido"
            
            # Buscar estudiante
            estudiante = PerfilEstudiante.query.get(tutoria.estudiante_id)
            nombre_estudiante = estudiante.usuario.nombre if estudiante and estudiante.usuario else "Estudiante Desconocido"
            
            tutoria_dict = tutoria.to_dict()
            tutoria_dict["tutor_nombre"] = nombre_tutor
            tutoria_dict["estudiante_nombre"] = nombre_estudiante
            tutoria_dict["fecha_hora_programada"] = str(tutoria.fecha_hora_programada)
            resultado.append(tutoria_dict)
            
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@tutoria_bp.route("/<int:id>/estado", methods=["PUT"])
@jwt_required()
def actualizar_estado(id):

    try:

        data = request.get_json()

        nuevo_estado = data.get("estado")

        tutoria = Tutoria.query.get(id)

        if not tutoria:

            return jsonify({
                "error": "Tutoría no encontrada"
            }), 404

        tutoria.estado = nuevo_estado

        from models.notification import Notificacion
        from models.student_profile import PerfilEstudiante
        from datetime import datetime
        perfil_estudiante = PerfilEstudiante.query.get(tutoria.estudiante_id)
        if perfil_estudiante:
            estado_str = "aceptada" if nuevo_estado == "confirmada" else nuevo_estado
            notificacion = Notificacion(
                usuario_id=perfil_estudiante.usuario_id,
                titulo=f"Tutoría {estado_str}",
                mensaje=f"Tu tutoría de {tutoria.materia} ha sido {estado_str}.",
                fecha_creacion=datetime.utcnow()
            )
            db.session.add(notificacion)

        db.session.commit()

        return jsonify({
            "message": "Estado actualizado"
        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@tutoria_bp.route("/<int:id>", methods=["DELETE"])
@jwt_required()
def cancelar_tutoria(id):

    try:

        tutoria = Tutoria.query.get(id)

        if not tutoria:

            return jsonify({
                "error": "Tutoría no encontrada"
            }), 404

        tutoria.estado = "cancelada"

        db.session.commit()

        return jsonify({
            "message": "Tutoría cancelada"
        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@tutoria_bp.route("/solicitudes", methods=["GET"])
@jwt_required()
def obtener_solicitudes():

    try:
        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)
        if not usuario:
            return jsonify({"error": "Usuario no encontrado"}), 404

        from models.tutor_profile import PerfilTutor
        perfil_tutor = PerfilTutor.query.filter_by(usuario_id=usuario.id).first()
        if not perfil_tutor:
            return jsonify({"error": "Perfil tutor no encontrado"}), 404

        tutorias = Tutoria.query.filter_by(tutor_id=perfil_tutor.id).all()

        resultado = []
        from models.student_profile import PerfilEstudiante
        
        for tutoria in tutorias:
            estudiante = PerfilEstudiante.query.get(tutoria.estudiante_id)
            nombre_estudiante = estudiante.usuario.nombre if estudiante and estudiante.usuario else "Estudiante Desconocido"

            resultado.append({
                "id": tutoria.id,
                "materia": tutoria.materia,
                "tema_especifico": tutoria.tema_especifico,
                "fecha_hora_programada": str(tutoria.fecha_hora_programada),
                "modalidad": tutoria.modalidad,
                "estado": tutoria.estado,
                "estudiante_nombre": nombre_estudiante
            })

        return jsonify(resultado), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@tutoria_bp.route(
    "/actualizar_estado/<int:id>",
    methods=["PUT"]
)
@jwt_required()
def actualizar_estado_v2(id):

    try:

        data = request.get_json()

        nuevo_estado = data.get(
            "estado"
        )

        tutoria = Tutoria.query.get(id)

        if not tutoria:

            return jsonify({
                "error":
                    "Tutoría no encontrada"
            }), 404

        tutoria.estado = nuevo_estado

        from models.notification import Notificacion
        from models.student_profile import PerfilEstudiante
        from datetime import datetime
        perfil_estudiante = PerfilEstudiante.query.get(tutoria.estudiante_id)
        if perfil_estudiante:
            estado_str = "aceptada" if nuevo_estado == "confirmada" else nuevo_estado
            notificacion = Notificacion(
                usuario_id=perfil_estudiante.usuario_id,
                titulo=f"Tutoría {estado_str}",
                mensaje=f"Tu tutoría de {tutoria.materia} ha sido {estado_str}.",
                fecha_creacion=datetime.utcnow()
            )
            db.session.add(notificacion)

        db.session.commit()

        return jsonify({

            "message":
                "Estado actualizado"

        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500