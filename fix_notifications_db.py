from app import create_app
from extensions import db
from sqlalchemy import text

app = create_app()
with app.app_context():
    try:
        db.session.execute(text('ALTER TABLE notificaciones ADD COLUMN titulo VARCHAR(100) NOT NULL DEFAULT \'Sin título\''))
        db.session.commit()
        print("Columna 'titulo' agregada exitosamente.")
    except Exception as e:
        print(f"Error: {e}")
