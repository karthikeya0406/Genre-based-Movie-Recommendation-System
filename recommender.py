import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

movies = pd.read_csv("movies.csv")
movies["genres"] = movies["genres"].str.replace("|", " ")

def assign_cert(genres):
    g = genres.lower()
    if any(x in g for x in ["horror", "crime", "thriller"]):
        return "A"
    elif any(x in g for x in ["animation", "family"]):
        return "U"
    return "UA"

movies["certificate"] = movies["genres"].apply(assign_cert)

tfidf = TfidfVectorizer()
genre_matrix = tfidf.fit_transform(movies["genres"])

def recommend_by_genre(genres, age):
    query = " ".join(genres)
    vec = tfidf.transform([query])
    sims = cosine_similarity(vec, genre_matrix).flatten()

    idxs = sims.argsort()[::-1]
    results = []

    for i in idxs:
        m = movies.iloc[i]
        if age < 18 and m["certificate"] == "A":
            continue
        results.append(m["title"])
        if len(results) == 5:
            break

    return results