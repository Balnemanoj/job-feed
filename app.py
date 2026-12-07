"""GET /jobs?city=Pune&q=analyst  ->  JSON list of fresher jobs, newest first."""
from flask import Flask, jsonify, request
from jobfeed.feed import load, search

app = Flask(__name__)
JOBS = load()


@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"  # lets a web page on another domain call the API
    return resp


@app.get("/")
def index():
    return jsonify(service="job-feed", try_it="/jobs?city=Pune&q=analyst", params=["city", "q", "fresher_only=true|false"])


@app.get("/healthz")
def health():
    return jsonify(ok=True)


@app.get("/jobs")
def jobs():
    flag = request.args.get("fresher_only", "true").strip().lower()
    if flag not in ("true", "1", "yes", "false", "0", "no"):
        return jsonify(error="fresher_only must be true or false"), 400
    result = search(JOBS, city=request.args.get("city"), role_contains=request.args.get("q"),
                    fresher_only=flag in ("true", "1", "yes"))
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True)
