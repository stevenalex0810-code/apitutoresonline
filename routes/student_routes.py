from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models.user import Usuario
from models.student_profile import PerfilEstudiante

student_bp = Blueprint("estudiantes", __name__)

@student_bp.route("/perfil", methods=["GET"])
@jwt_required()
def obtener_perfil():
    try:
        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)

        if not usuario:
            return jsonify({"error": "Usuario no encontrado"}), 404

        perfil = PerfilEstudiante.query.filter_by(usuario_id=usuario_id).first()

        if not perfil:
            # Si por alguna razón no existe el perfil, lo creamos
            perfil = PerfilEstudiante(usuario_id=usuario_id)
            db.session.add(perfil)
            db.session.commit()

        resultado = perfil.to_dict()
        resultado["nombre"] = usuario.nombre
        resultado["correo"] = usuario.correo

        return jsonify(resultado), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@student_bp.route("/perfil", methods=["PUT"])
@jwt_required()
def actualizar_perfil():
    try:
        usuario_id = int(get_jwt_identity())
        data = request.get_json()

        perfil = PerfilEstudiante.query.filter_by(usuario_id=usuario_id).first()

        if not perfil:
            # Auto-crear si no existe
            perfil = PerfilEstudiante(usuario_id=usuario_id)
            db.session.add(perfil)

        if "nivel_educativo" in data:
            perfil.nivel_educativo = data["nivel_educativo"]
        if "areas_interes" in data:
            perfil.areas_interes = data["areas_interes"]

        db.session.commit()

        return jsonify({"message": "Perfil actualizado exitosamente"}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
