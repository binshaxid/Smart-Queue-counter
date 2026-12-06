import os
from flask import Flask, render_template, jsonify
from flask_login import LoginManager
from flask_socketio import SocketIO
from config import Config
from models import db, Admin, ServiceCategory, ServiceCounter

# Initialize SocketIO globally so blueprints can access it
socketio = SocketIO(cors_allowed_origins="*", async_mode="threading")
login_manager = LoginManager()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to access the QueueFlow Admin Dashboard."
    login_manager.login_message_category = "warning"

    socketio.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return Admin.query.get(int(user_id))

    # Register Blueprints
    from routes.auth import auth_bp
    from routes.customer import customer_bp
    from routes.admin import admin_bp
    from routes.queue import queue_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(queue_bp)

    # Landing Page Route
    @app.route("/")
    def index():
        categories = ServiceCategory.query.filter_by(is_active=True).all()
        counters = ServiceCounter.query.filter_by(is_active=True).all()
        return render_template("index.html", categories=categories, counters=counters)

    # Friendly Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("base.html", error_title="404 - Page Not Found", 
                               error_msg="The page you requested does not exist or may have moved."), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return jsonify({
            "success": False,
            "message": "Internal Server Error. Please verify database connectivity."
        }), 500

    # SocketIO basic connection events
    @socketio.on("connect")
    def handle_connect():
        # A client connected (Customer, TV Display, or Admin)
        pass

    @socketio.on("disconnect")
    def handle_disconnect():
        pass

    # Ensure tables exist on startup
    with app.app_context():
        try:
            db.create_all()
        except Exception as err:
            print(f"[QueueFlow Warning] Could not connect to database on startup: {err}")

    return app

app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"==================================================")
    print(f"🚀 QueueFlow – Smart Queue & Token Management")
    print(f"   Listening on: http://127.0.0.1:{port}")
    print(f"   Customer Portal: http://127.0.0.1:{port}/customer")
    print(f"   Public Display:  http://127.0.0.1:{port}/display")
    print(f"   Admin Dashboard: http://127.0.0.1:{port}/admin/login")
    print(f"==================================================")
    socketio.run(app, host="0.0.0.0", port=port, debug=True, allow_unsafe_werkzeug=True)
