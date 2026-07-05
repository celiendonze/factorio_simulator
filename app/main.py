from __future__ import annotations

from flask import Flask, jsonify, render_template

app = Flask(
    __name__,
    static_folder="static",
    static_url_path="/static",
)


@app.get("/")
def root():
    return render_template("index.html")


@app.get("/api/ping")
def ping():
    return jsonify({"pong": True})


@app.errorhandler(404)
def not_found(_):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(500)
def server_error(e):
    app.logger.exception("Unhandled error: %s", e)
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
