import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class RecommendationEngine:
    def __init__(self, data_path):
        self.data = pd.read_csv(data_path)

        self.data["combined"] = (
            self.data["description"] + " " +
            self.data["skills"] + " " +
            self.data["level"]
        )

        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.tfidf_matrix = self.vectorizer.fit_transform(self.data["combined"])

    def recommend(self, query, top_n=3):
        query_vec = self.vectorizer.transform([query])
        similarity = cosine_similarity(query_vec, self.tfidf_matrix)

        top_indices = similarity.argsort()[0][-top_n:][::-1]

        return self.data.iloc[top_indices][
            ["assessment_name", "skills", "level"]
        ]