from routes.auth import auth_bp
from routes.citizen import citizen_bp
from routes.admin import admin_bp
from routes.worker import worker_bp


def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(citizen_bp, url_prefix="/citizen")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(worker_bp, url_prefix="/worker")
