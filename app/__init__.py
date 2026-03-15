from flask import Flask
from flask_socketio import SocketIO
from pymongo import MongoClient
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

socketio = SocketIO()
limiter  = Limiter(get_remote_address, default_limits=["200 per day"])

def create_app(config="config.DevConfig"):
    app = Flask(__name__)
    app.config.from_object(config)

    CORS(app)

    client = MongoClient(app.config["MONGO_URI"])
    app.db = client[app.config["DB_NAME"]]

    socketio.init_app(app, cors_allowed_origins=app.config["CORS_ORIGINS"])
    limiter.init_app(app)

    from .routes.auth     import auth_bp
    from .routes.messages import messages_bp
    from .routes.rooms    import rooms_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(messages_bp)
    app.register_blueprint(rooms_bp)

    from .sockets import events  # noqa

    return app
# ```

# ---

# **File 3 — `Procfile`** (create a new file in your project root called exactly `Procfile` — no extension, capital P):
# ```
# web: gunicorn -w 1 --threads 4 "app:create_app()"