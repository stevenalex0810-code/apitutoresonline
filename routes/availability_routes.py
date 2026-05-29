from flask import Blueprint, request, jsonify

from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)

from extensions import db

from models.user import Usuario
from models.tutor_profile import PerfilTutor
from models.tutor_availability import DisponibilidadTutor

availability_bp = Blueprint(
    "availability",
    __name__
)

@availability_bp.route("/", methods=["POST"])
@jwt_required()
def agregar_disponibilidad():

    try:

        usuario_id = int(get_jwt_identity())

        usuario = Usuario.query.get(usuario_id)

        if not usuario:

            return jsonify({
                "error": "Usuario no encontrado"
            }), 404

        if usuario.rol != "tutor":

            return jsonify({
                "error": "Solo los tutores pueden agregar disponibilidad"
            }), 403

        perfil = PerfilTutor.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not perfil:

            return jsonify({
                "error": "Perfil tutor no encontrado"
            }), 404

        data = request.get_json()

        nueva_disponibilidad = DisponibilidadTutor(

            tutor_id=perfil.id,

            dia_semana=data.get("dia_semana"),

            hora_inicio=data.get("hora_inicio"),

            hora_fin=data.get("hora_fin")
        )

        db.session.add(nueva_disponibilidad)

        db.session.commit()

        return jsonify({
            "message": "Disponibilidad agregada correctamente",
            "disponibilidad": nueva_disponibilidad.to_dict()
        }), 201

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@availability_bp.route("/<int:tutor_id>", methods=["GET"])
def obtener_disponibilidad(tutor_id):

    try:

        disponibilidades = DisponibilidadTutor.query.filter_by(
            tutor_id=tutor_id
        ).all()

        resultado = [
            disponibilidad.to_dict()
            for disponibilidad in disponibilidades
        ]

        return jsonify(resultado), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@availability_bp.route("/<int:id>", methods=["DELETE"])
@jwt_required()
def eliminar_disponibilidad(id):

    try:

        disponibilidad = DisponibilidadTutor.query.get(id)

        if not disponibilidad:

            return jsonify({
                "error": "Disponibilidad no encontrada"
            }), 404

        db.session.delete(disponibilidad)

        db.session.commit()

        return jsonify({
            "message": "Disponibilidad eliminada"
        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500
