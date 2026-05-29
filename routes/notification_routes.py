from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models.notification import Notificacion
from models.user import Usuario

notification_bp = Blueprint("notificaciones", __name__)

@notification_bp.route("/", methods=["GET"])
@jwt_required()
def obtener_notificaciones():
    try:
        usuario_id = int(get_jwt_identity())
        
        notificaciones = Notificacion.query.filter_by(
            usuario_id=usuario_id
        ).order_by(Notificacion.fecha_creacion.desc()).all()
        
        resultado = [n.to_dict() for n in notificaciones]
        
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@notification_bp.route("/<int:id>/leer", methods=["PUT"])
@jwt_required()
def marcar_como_leida(id):
    try:
        usuario_id = int(get_jwt_identity())
        notificacion = Notificacion.query.get(id)
        
        if not notificacion:
            return jsonify({"error": "Notificación no encontrada"}), 404
            
        if str(notificacion.usuario_id) != str(usuario_id):
            return jsonify({"error": "No tienes permiso"}), 403
            
        notificacion.leida = True
        db.session.commit()
        
        return jsonify({"message": "Notificación marcada como leída"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

