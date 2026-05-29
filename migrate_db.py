"""
Script de migración completo para sincronizar la BD con los modelos Python.

Problemas que resuelve:
1. Tabla 'notificaciones': le falta columna 'titulo' y 'fecha_creacion'
2. Tutores con calificacion_promedio = NULL -> se pone 0.00
3. Diagnóstico de tutores sin materias / sin disponibilidad

Ejecutar con:
    python migrate_db.py
"""

import sys
import os

# Forzar salida UTF-8 en Windows
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from app import create_app
from extensions import db
from sqlalchemy import text

app = create_app()

def columna_existe(conn, tabla, columna):
    result = conn.execute(text(
        f"SELECT column_name FROM information_schema.columns "
        f"WHERE table_name='{tabla}' AND column_name='{columna}'"
    ))
    return result.fetchone() is not None

with app.app_context():
    with db.engine.connect() as conn:
        errores = []
        exitos = []

        # -----------------------------------------------------------------
        # 1. notificaciones -> columna 'titulo'
        # -----------------------------------------------------------------
        if not columna_existe(conn, 'notificaciones', 'titulo'):
            try:
                conn.execute(text(
                    "ALTER TABLE notificaciones "
                    "ADD COLUMN titulo VARCHAR(100) NOT NULL DEFAULT 'Notificacion'"
                ))
                conn.commit()
                exitos.append("[OK] Columna 'titulo' agregada a 'notificaciones'")
            except Exception as e:
                errores.append(f"[ERR] titulo en notificaciones: {e}")
                conn.rollback()
        else:
            exitos.append("[SKIP] 'titulo' ya existe en 'notificaciones'")

        # -----------------------------------------------------------------
        # 2. notificaciones -> columna 'fecha_creacion'
        #    (la BD original tiene 'fecha_envio'; el modelo Python usa 'fecha_creacion')
        # -----------------------------------------------------------------
        if not columna_existe(conn, 'notificaciones', 'fecha_creacion'):
            try:
                conn.execute(text(
                    "ALTER TABLE notificaciones "
                    "ADD COLUMN fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
                ))
                conn.commit()
                exitos.append("[OK] Columna 'fecha_creacion' agregada a 'notificaciones'")
            except Exception as e:
                errores.append(f"[ERR] fecha_creacion en notificaciones: {e}")
                conn.rollback()
        else:
            exitos.append("[SKIP] 'fecha_creacion' ya existe en 'notificaciones'")

        # -----------------------------------------------------------------
        # 3. notificaciones -> columna 'leida' (si la BD no la tiene aún)
        # -----------------------------------------------------------------
        if not columna_existe(conn, 'notificaciones', 'leida'):
            try:
                conn.execute(text(
                    "ALTER TABLE notificaciones "
                    "ADD COLUMN leida BOOLEAN DEFAULT FALSE"
                ))
                conn.commit()
                exitos.append("[OK] Columna 'leida' agregada a 'notificaciones'")
            except Exception as e:
                errores.append(f"[ERR] leida en notificaciones: {e}")
                conn.rollback()
        else:
            exitos.append("[SKIP] 'leida' ya existe en 'notificaciones'")

        # -----------------------------------------------------------------
        # 4. perfil_tutor -> NULL en calificacion_promedio -> 0.00
        # -----------------------------------------------------------------
        try:
            result = conn.execute(text(
                "UPDATE perfil_tutor "
                "SET calificacion_promedio = 0.00 "
                "WHERE calificacion_promedio IS NULL"
            ))
            conn.commit()
            exitos.append(f"[OK] calificacion_promedio NULL corregido ({result.rowcount} filas)")
        except Exception as e:
            errores.append(f"[ERR] Update calificacion_promedio: {e}")
            conn.rollback()

        # -----------------------------------------------------------------
        # 5. Diagnóstico: tutores SIN materias
        # -----------------------------------------------------------------
        try:
            result = conn.execute(text("""
                SELECT pt.id, u.nombre, u.correo
                FROM perfil_tutor pt
                JOIN usuarios u ON u.id = pt.usuario_id
                WHERE pt.id NOT IN (
                    SELECT DISTINCT tutor_id FROM tutor_materias
                )
                ORDER BY pt.id
            """))
            tutores_sin_materias = result.fetchall()
            if tutores_sin_materias:
                print("\n[WARN] TUTORES SIN MATERIAS (deben completar perfil desde la app):")
                for row in tutores_sin_materias:
                    print(f"   -> ID: {row[0]} | {row[1]} ({row[2]})")
            else:
                print("\n[OK] Todos los tutores tienen al menos una materia.")
        except Exception as e:
            errores.append(f"[ERR] Diagnostico materias: {e}")

        # -----------------------------------------------------------------
        # 6. Diagnóstico: tutores SIN disponibilidad
        # -----------------------------------------------------------------
        try:
            result = conn.execute(text("""
                SELECT pt.id, u.nombre, u.correo
                FROM perfil_tutor pt
                JOIN usuarios u ON u.id = pt.usuario_id
                WHERE pt.id NOT IN (
                    SELECT DISTINCT tutor_id FROM disponibilidad_tutor
                )
                ORDER BY pt.id
            """))
            tutores_sin_disp = result.fetchall()
            if tutores_sin_disp:
                print("[WARN] TUTORES SIN DISPONIBILIDAD:")
                for row in tutores_sin_disp:
                    print(f"   -> ID: {row[0]} | {row[1]} ({row[2]})")
            else:
                print("[OK] Todos los tutores tienen disponibilidad registrada.")
        except Exception as e:
            errores.append(f"[ERR] Diagnostico disponibilidad: {e}")

        # -----------------------------------------------------------------
        # Resumen
        # -----------------------------------------------------------------
        print("\n" + "=" * 55)
        print("RESULTADO DE LA MIGRACION")
        print("=" * 55)
        for msg in exitos:
            print(msg)
        if errores:
            print("\nERRORES ENCONTRADOS:")
            for err in errores:
                print(err)
            sys.exit(1)
        else:
            print("\nMigracion completada sin errores.")
        print("=" * 55)
