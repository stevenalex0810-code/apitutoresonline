from flask import Blueprint, request, jsonify, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models.payment import Pago
from models.tutoring import Tutoria
from models.user import Usuario
from models.tutor_profile import PerfilTutor
from models.student_profile import PerfilEstudiante
from models.notification import Notificacion
import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import tempfile

payment_bp = Blueprint("pagos", __name__)

@payment_bp.route("/pagar", methods=["POST"])
@jwt_required()
def procesar_pago():
    try:
        usuario_id = int(get_jwt_identity())
        data = request.get_json()
        
        tutoria_id = data.get("tutoria_id")
        metodo_pago = data.get("metodo_pago")
        
        usuario = Usuario.query.get(usuario_id)
        if usuario.rol != "estudiante":
            return jsonify({"error": "Solo estudiantes pueden realizar pagos"}), 403
            
        perfil_estudiante = PerfilEstudiante.query.filter_by(usuario_id=usuario.id).first()
        
        tutoria = Tutoria.query.get(tutoria_id)
        if not tutoria:
            return jsonify({"error": "Tutoría no encontrada"}), 404
            
        if tutoria.estudiante_id != perfil_estudiante.id:
            return jsonify({"error": "No tienes permiso para pagar esta tutoría"}), 403
            
        if tutoria.estado != "confirmada":
            return jsonify({"error": "La tutoría debe estar confirmada para ser pagada"}), 400
            
        perfil_tutor = PerfilTutor.query.get(tutoria.tutor_id)
        monto = perfil_tutor.precio_por_sesion
        
        nuevo_pago = Pago(
            tutoria_id=tutoria.id,
            estudiante_id=perfil_estudiante.id,
            tutor_id=perfil_tutor.id,
            monto=monto,
            metodo_pago=metodo_pago,
            estado="completado"
        )
        
        tutoria.estado = "pagada"
        db.session.add(nuevo_pago)
        db.session.commit()  # commit del pago primero

        # Notificar al tutor (bloque separado para no revertir el pago si falla)
        try:
            notificacion_tutor = Notificacion(
                usuario_id=perfil_tutor.usuario_id,
                titulo="Pago recibido",
                mensaje=f"{tutoria.materia}: has recibido un pago de ${monto} COP.",
            )
            db.session.add(notificacion_tutor)
            db.session.commit()
        except Exception:
            db.session.rollback()
        
        return jsonify({"message": "Pago procesado exitosamente", "pago": nuevo_pago.to_dict()}), 201
        
    except Exception as e:
        current_app.logger.exception(e)
        return jsonify({"error": "Error interno del servidor"}), 500

@payment_bp.route("/mis-pagos", methods=["GET"])
@jwt_required()
def mis_pagos():
    try:
        usuario_id = int(get_jwt_identity())
        usuario = Usuario.query.get(usuario_id)
        
        if usuario.rol == "estudiante":
            perfil = PerfilEstudiante.query.filter_by(usuario_id=usuario.id).first()
            pagos = Pago.query.filter_by(estudiante_id=perfil.id).order_by(Pago.fecha_pago.desc()).all()
        elif usuario.rol == "tutor":
            perfil = PerfilTutor.query.filter_by(usuario_id=usuario.id).first()
            pagos = Pago.query.filter_by(tutor_id=perfil.id).order_by(Pago.fecha_pago.desc()).all()
        else:
            return jsonify({"error": "Rol no válido"}), 403
            
        resultado = []
        for pago in pagos:
            pago_dict = pago.to_dict()
            tutoria = Tutoria.query.get(pago.tutoria_id)
            if tutoria:
                pago_dict["materia"] = tutoria.materia
            resultado.append(pago_dict)
            
        return jsonify(resultado), 200
    except Exception as e:
        current_app.logger.exception(e)
        return jsonify({"error": "Error interno del servidor"}), 500

@payment_bp.route("/<int:id>/factura", methods=["GET"])
@jwt_required(locations=["headers", "query_string"])
def descargar_factura(id):
    try:
        pago = Pago.query.get(id)
        if not pago:
            return jsonify({"error": "Pago no encontrado"}), 404

        usuario_id = int(get_jwt_identity())

        # verificar permisos: el usuario debe ser el estudiante o el tutor relacionado
        perfil_estudiante = PerfilEstudiante.query.get(pago.estudiante_id)
        perfil_tutor = PerfilTutor.query.get(pago.tutor_id)

        estudiante_usuario_id = perfil_estudiante.usuario_id if perfil_estudiante else None
        tutor_usuario_id = perfil_tutor.usuario_id if perfil_tutor else None

        if usuario_id not in (estudiante_usuario_id, tutor_usuario_id):
            return jsonify({"error": "No tienes permiso para descargar esta factura"}), 403

        tutoria = Tutoria.query.get(pago.tutoria_id)

        fd, path = tempfile.mkstemp(suffix=".pdf")

        c = canvas.Canvas(path, pagesize=letter)
        c.setFont("Helvetica-Bold", 20)
        c.drawString(50, 750, "Factura de Pago - TutoresOnline")

        c.setFont("Helvetica", 12)
        c.drawString(50, 710, f"ID Factura: {pago.id}")
        c.drawString(50, 690, f"Fecha: {pago.fecha_pago}")
        c.drawString(50, 670, f"Método de Pago: {pago.metodo_pago}")

        if perfil_estudiante and perfil_estudiante.usuario:
            c.drawString(50, 630, f"Estudiante: {perfil_estudiante.usuario.nombre} ({perfil_estudiante.usuario.correo})")
        if perfil_tutor and perfil_tutor.usuario:
            c.drawString(50, 610, f"Tutor: {perfil_tutor.usuario.nombre} ({perfil_tutor.usuario.correo})")
        if tutoria:
            c.drawString(50, 590, f"Materia: {tutoria.materia}")

        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, 540, f"Total Pagado: ${pago.monto}")

        c.save()
        os.close(fd)

        return send_file(path, as_attachment=True, download_name=f"factura_pago_{pago.id}.pdf")

    except Exception as e:
        current_app.logger.exception(e)
        return jsonify({"error": "Error al generar la factura"}), 500

