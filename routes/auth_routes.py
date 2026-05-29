from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from extensions import db
from models.user import Usuario
import bcrypt
import re
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.student_profile import PerfilEstudiante
from models.tutor_profile import PerfilTutor

auth_bp = Blueprint("auth", __name__)

def validar_email(correo):

    patron = r'^[\w\.-]+@[\w\.-]+\.\w+$'

    return re.match(patron, correo)
# REGISTRO
@auth_bp.route("/register", methods=["POST"])
def register():

    try:

        data = request.get_json()

        nombre = data.get("nombre")
        correo = data.get("correo")
        contrasena = data.get("contrasena")
        rol = data.get("rol")

        # VALIDACIONES

        if not nombre or not correo or not contrasena or not rol:
            return jsonify({
                "error": "Todos los campos son obligatorios"
            }), 400

        if not validar_email(correo):
            return jsonify({
                "error": "Correo inválido"
            }), 400

        if len(contrasena) < 6:
            return jsonify({
                "error": "La contraseña debe tener mínimo 6 caracteres"
            }), 400

        usuario_existente = Usuario.query.filter_by(
            correo=correo
        ).first()

        if usuario_existente:
            return jsonify({
                "error": "El correo ya existe"
            }), 400

        hashed_password = bcrypt.hashpw(
            contrasena.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        nuevo_usuario = Usuario(
            nombre=nombre,
            correo=correo,
            contrasena=hashed_password,
            rol=rol
        )

        db.session.add(nuevo_usuario)
        db.session.commit()

        if rol == "estudiante":
            perfil_estudiante = PerfilEstudiante(
                usuario_id=nuevo_usuario.id
            )
            db.session.add(perfil_estudiante)
            db.session.commit()  # <-- faltaba este commit
        elif rol == "tutor":
            perfil_tutor = PerfilTutor(
                usuario_id=nuevo_usuario.id,
                formacion_academica="",
                experiencia="",
                nivel_educativo_imparte="",
                modalidad="virtual",
                precio_por_sesion=0
            )
            db.session.add(perfil_tutor)
            db.session.commit()

        return jsonify({
            "message": "Usuario registrado correctamente"
        }), 201

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# LOGIN
@auth_bp.route("/login", methods=["POST"])
def login():

    try:

        data = request.get_json()

        correo = data.get("correo")
        contrasena = data.get("contrasena")

        if not correo or not contrasena:

            return jsonify({
                "error": "Correo y contraseña requeridos"
            }), 400

        usuario = Usuario.query.filter_by(
            correo=correo
        ).first()

        if not usuario:

            return jsonify({
                "error": "Usuario no encontrado"
            }), 404

        contrasena_correcta = bcrypt.checkpw(

            contrasena.encode("utf-8"),

            usuario.contrasena.encode("utf-8")
        )

        if not contrasena_correcta:

            return jsonify({
                "error": "Contraseña incorrecta"
            }), 401

        access_token = create_access_token(
            identity=usuario.id  # int, no str
        )

        return jsonify({

            "message": "Login exitoso",

            "token": access_token,

            "rol": usuario.rol,

            "usuario": usuario.to_dict()

        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def obtener_usuario():

    try:

        usuario_id = int(get_jwt_identity())

        usuario = Usuario.query.get(
            usuario_id
        )

        if not usuario:

            return jsonify({
                "error": "Usuario no encontrado"
            }), 404

        return jsonify({

            "id": usuario.id,

            "nombre": usuario.nombre,

            "correo": usuario.correo,

            "rol": usuario.rol,

            "foto_perfil":
                usuario.foto_perfil
        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500