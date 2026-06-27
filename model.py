import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class RecommendationEngine:

    def __init__(self, csv_path):

        self.df = pd.read_csv(csv_path)

        self.df["combined_features"] = (
            self.df["assessment_name"].fillna("") + " " +
            self.df["description"].fillna("")
        )

        self.vectorizer = TfidfVectorizer()

        self.feature_matrix = self.vectorizer.fit_transform(
            self.df["combined_features"]
        )

    def recommend(self, query, top_n=5):

        query_vec = self.vectorizer.transform([query])

        similarity = cosine_similarity(
            query_vec,
            self.feature_matrix
        ).flatten()

        valid_indices = []

        for i in similarity.argsort()[::-1]:

            if similarity[i] > 0:
                valid_indices.append(i)

        top_indices = valid_indices[:top_n]

        if len(top_indices) == 0:
            return pd.DataFrame()

        recommendations = self.df.iloc[top_indices].copy()

        recommendations["match_score"] = [
            round(similarity[i] * 100, 2)
            for i in top_indices
        ]

        return recommendations