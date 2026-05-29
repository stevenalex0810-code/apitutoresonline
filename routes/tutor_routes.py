from flask import Blueprint, jsonify, request
from extensions import db
from models.tutor_profile import PerfilTutor
from models.tutor_subject import TutorMateria
from models.tutor_availability import DisponibilidadTutor
from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity
)
from models.user import Usuario

tutor_bp = Blueprint("tutores", __name__)

@tutor_bp.route("/", methods=["GET"])
def listar_tutores():

    tutores = PerfilTutor.query.all()

    resultado = []

    for tutor in tutores:

        materias = TutorMateria.query.filter_by(
            tutor_id=tutor.id
        ).all()

        tutor_data = tutor.to_dict()

        tutor_data["materias"] = [
            materia.materia
            for materia in materias
        ]

        resultado.append(tutor_data)

    return jsonify(resultado), 200

@tutor_bp.route("/<int:id>", methods=["GET"])
def obtener_tutor(id):
        tutor = PerfilTutor.query.get(id)
        if not tutor:
            return jsonify({
                "error": "Tutor no encontrado"
            }), 404
        materias = TutorMateria.query.filter_by(
            tutor_id=tutor.id
        ).all()
        tutor_data = tutor.to_dict()
        tutor_data["materias"] = [
            materia.materia
            for materia in materias
        ]
        return jsonify(tutor_data), 200

@tutor_bp.route("/materias", methods=["GET"])
def obtener_materias():
    try:
        from models.tutor_subject import TutorMateria
        materias = db.session.query(TutorMateria.materia).distinct().all()
        resultado = [m[0] for m in materias]
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
@tutor_bp.route("/busqueda", methods=["GET"])
def buscar_tutores():
    try:
        query = request.args.get("q")
        if not query:
            return jsonify({"error": "Debes enviar un parámetro de búsqueda"}), 400
            
        from models.user import Usuario
        
        materias = TutorMateria.query.filter(TutorMateria.materia.ilike(f"%{query}%")).all()
        tutores_por_materia = [item.tutor_id for item in materias]
        
        usuarios = Usuario.query.filter(Usuario.rol == 'tutor', Usuario.nombre.ilike(f"%{query}%")).all()
        perfiles_por_nombre = [PerfilTutor.query.filter_by(usuario_id=u.id).first() for u in usuarios]
        tutores_por_nombre = [p.id for p in perfiles_por_nombre if p]
        
        tutor_ids = list(set(tutores_por_materia + tutores_por_nombre))
        
        resultado = []
        for tutor_id in tutor_ids:
            tutor = PerfilTutor.query.get(tutor_id)
            if tutor:
                tutor_data = tutor.to_dict()
                materias_tutor = TutorMateria.query.filter_by(tutor_id=tutor.id).all()
                tutor_data["materias"] = [m.materia for m in materias_tutor]
                resultado.append(tutor_data)
                
        return jsonify(resultado), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@tutor_bp.route("/mi-perfil", methods=["GET"])
@jwt_required()
def obtener_mi_perfil():
    try:
        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)
        if not usuario:
            return jsonify({"error": "Usuario no encontrado"}), 404

        perfil = PerfilTutor.query.filter_by(usuario_id=usuario.id).first()
        if not perfil:
            return jsonify({"error": "Perfil tutor no encontrado"}), 404

        materias = TutorMateria.query.filter_by(tutor_id=perfil.id).all()
        tutor_data = perfil.to_dict()
        tutor_data["materias"] = [m.materia for m in materias]
        return jsonify(tutor_data), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@tutor_bp.route("/estado-perfil", methods=["GET"])
@jwt_required()
def estado_perfil_tutor():
    """
    Devuelve qué campos del perfil faltan completar.
    Útil para mostrar un banner de "completa tu perfil" en la app.
    """
    try:
        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)
        if not usuario:
            return jsonify({"error": "Usuario no encontrado"}), 404

        perfil = PerfilTutor.query.filter_by(usuario_id=usuario.id).first()
        if not perfil:
            return jsonify({"error": "Perfil tutor no encontrado"}), 404

        materias = TutorMateria.query.filter_by(tutor_id=perfil.id).all()
        disponibilidad = DisponibilidadTutor.query.filter_by(tutor_id=perfil.id).all()

        faltantes = []
        if not perfil.formacion_academica or perfil.formacion_academica.strip() == "":
            faltantes.append("formacion_academica")
        if not perfil.experiencia or perfil.experiencia.strip() == "":
            faltantes.append("experiencia")
        if not perfil.nivel_educativo_imparte or perfil.nivel_educativo_imparte.strip() == "":
            faltantes.append("nivel_educativo_imparte")
        if not perfil.precio_por_sesion or float(perfil.precio_por_sesion) == 0:
            faltantes.append("precio_por_sesion")
        if len(materias) == 0:
            faltantes.append("materias")
        if len(disponibilidad) == 0:
            faltantes.append("disponibilidad")

        perfil_completo = len(faltantes) == 0

        return jsonify({
            "perfil_completo": perfil_completo,
            "faltantes": faltantes,
            "tiene_materias": len(materias) > 0,
            "tiene_disponibilidad": len(disponibilidad) > 0,
            "materias_count": len(materias),
            "disponibilidad_count": len(disponibilidad),
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@tutor_bp.route("/perfil", methods=["POST"])
@jwt_required()
def crear_o_actualizar_perfil_tutor():

    try:

        usuario_id = int(get_jwt_identity())

        data = request.get_json()

        usuario = Usuario.query.get(
            usuario_id
        )

        if not usuario:

            return jsonify({
                "error": "Usuario no encontrado"
            }), 404

        perfil = PerfilTutor.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not perfil:

            perfil = PerfilTutor(

                usuario_id=usuario.id,

                formacion_academica=
                    data.get(
                        "formacion_academica"
                    ),

                experiencia=
                    data.get(
                        "experiencia"
                    ),

                nivel_educativo_imparte=
                    data.get(
                        "nivel_educativo_imparte"
                    ),

                modalidad=
                    data.get(
                        "modalidad"
                    ),

                precio_por_sesion=
                    data.get(
                        "precio_por_sesion"
                    ),

                disponible_ahora=False,

                estado_revision=
                    "pendiente"
            )

            db.session.add(perfil)

            db.session.commit()

        else:

            perfil.formacion_academica = \
                data.get(
                    "formacion_academica"
                )

            perfil.experiencia = \
                data.get(
                    "experiencia"
                )

            perfil.nivel_educativo_imparte = \
                data.get(
                    "nivel_educativo_imparte"
                )

            perfil.modalidad = \
                data.get(
                    "modalidad"
                )

            perfil.precio_por_sesion = \
                data.get(
                    "precio_por_sesion"
                )

            db.session.commit()

        return jsonify({

            "message":
                "Perfil tutor actualizado"

        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@tutor_bp.route("/materias", methods=["POST"])
@jwt_required()
def agregar_materias():

    try:

        usuario_id = int(get_jwt_identity())

        data = request.get_json()

        materias = data.get("materias")

        usuario = Usuario.query.get(
            usuario_id
        )

        perfil = PerfilTutor.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not perfil:

            return jsonify({
                "error":
                    "Perfil tutor no encontrado"
            }), 404

        TutorMateria.query.filter_by(
            tutor_id=perfil.id
        ).delete()

        for materia in materias:

            nueva = TutorMateria(

                tutor_id=perfil.id,

                materia=materia
            )

            db.session.add(nueva)

        db.session.commit()

        return jsonify({

            "message":
                "Materias actualizadas"

        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500

@tutor_bp.route("/disponibilidad", methods=["POST"])
@jwt_required()
def guardar_disponibilidad():

    try:

        usuario_id = int(get_jwt_identity())

        data = request.get_json()

        disponibilidad = data.get(
            "disponibilidad"
        )

        usuario = Usuario.query.get(
            usuario_id
        )

        perfil = PerfilTutor.query.filter_by(
            usuario_id=usuario.id
        ).first()

        if not perfil:

            return jsonify({
                "error":
                    "Perfil tutor no encontrado"
            }), 404

        DisponibilidadTutor.query.filter_by(
            tutor_id=perfil.id
        ).delete()

        for item in disponibilidad:

            nueva = DisponibilidadTutor(

                tutor_id=perfil.id,

                dia_semana=item["dia_semana"],

                hora_inicio=item["hora_inicio"],

                hora_fin=item["hora_fin"]
            )

            db.session.add(nueva)

        db.session.commit()

        return jsonify({

            "message":
                "Disponibilidad actualizada"

        }), 200

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500
