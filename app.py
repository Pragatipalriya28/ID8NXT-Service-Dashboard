from flask import Flask, jsonify, render_template, request

from data import load_usage, summarize

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/usage")
def usage():
    try:
        data = load_usage()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 500
    service = request.args.get("service")
    if service and service.casefold() not in {name.casefold() for name in data["services"]}:
        return jsonify({"error": f"Unknown service: {service}"}), 400
    result = summarize(data, service)
    result["services"] = data["services"]
    result["source_rows"] = data["source_rows"]
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
