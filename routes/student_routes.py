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
        usuario_id = get_jwt_identity()
        perfil = PerfilEstudiante.query.filter_by(usuario_id=usuario_id).first()
        
        if not perfil:
            return jsonify({"error": "Perfil de estudiante no encontrado"}), 404
            
        usuario = Usuario.query.get(usuario_id)
        
        resultado = perfil.to_dict()
        resultado["nombre"] = usuario.nombre if usuario else "Desconocido"
        resultado["correo"] = usuario.correo if usuario else ""
        
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@student_bp.route("/perfil", methods=["PUT"])
@jwt_required()
def actualizar_perfil():
    try:
        usuario_id = get_jwt_identity()
        data = request.get_json()
        
        perfil = PerfilEstudiante.query.filter_by(usuario_id=usuario_id).first()
        
        if not perfil:
            perfil = PerfilEstudiante(usuario_id=usuario_id)
            db.session.add(perfil)
            
        if "nivel_educativo" in data:
            perfil.nivel_educativo = data["nivel_educativo"]
        if "areas_interes" in data:
            perfil.areas_interes = data["areas_interes"]
            
        db.session.commit()
        
        return jsonify({"message": "Perfil actualizado exitosamente"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
