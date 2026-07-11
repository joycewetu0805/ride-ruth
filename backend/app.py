import os
from pathlib import Path

from flask import Flask, render_template
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

from api import api
from database import initialize_database


# Le frontend (pages HTML + assets) vit dans ../frontend.
BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"


def create_app():
    app = Flask(
        __name__,
        template_folder=str(FRONTEND_DIR / "templates"),
        static_folder=str(FRONTEND_DIR / "static"),
    )

    CORS(app)

    app.register_blueprint(api)

    # L'initialisation de la base ne doit jamais empêcher l'application
    # de démarrer : si la DB est momentanément indisponible, on journalise
    # l'erreur et on laisse le serveur répondre (les pages restent servies).
    with app.app_context():
        try:
            initialize_database()
        except Exception as error:  # noqa: BLE001
            app.logger.warning(
                "Initialisation de la base impossible au démarrage : %s",
                error,
            )

    @app.route("/", methods=["GET"])
    def home():
        return render_template("index.html")

    @app.route("/predict/view", methods=["GET"])
    def predict_view():
        return render_template("predict.html")

    @app.route("/dashboard/view", methods=["GET"])
    def dashboard_view():
        return render_template("admin.html")

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "0") == "1"

    app.run(
        host="0.0.0.0",
        port=port,
        debug=debug,
    )
