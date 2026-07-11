import os

from flask import Flask, render_template
from flask_cors import CORS
from dotenv import load_dotenv
load_dotenv()

from api import api
from database import initialize_database


def create_app():
    app = Flask(__name__)

    CORS(app)

    app.register_blueprint(api)

    with app.app_context():
        initialize_database () 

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

    app.run(
        host="0.0.0.0",
        port=port,
        debug=True,
    )