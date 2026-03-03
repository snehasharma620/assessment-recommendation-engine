from flask import Flask, request, jsonify, render_template
from model import RecommendationEngine

app = Flask(__name__)
engine = RecommendationEngine("data/assessments.csv")


# Home page (UI)
@app.route("/")
def home():
    return render_template("index.html")


# Recommendation API
@app.route("/recommend", methods=["POST"])
def recommend():
    data = request.get_json()
    query = data.get("query")

    if not query:
        return jsonify({"error": "Query is required"}), 400

    results = engine.recommend(query)
    return jsonify(results.to_dict(orient="records"))


if __name__ == "__main__":
   if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)