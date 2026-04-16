import requests
import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import LabelEncoder
from PIL import Image, ImageTk
import io
import threading

# 🔑 API KEY
API_KEY = "dd6d9827a75ba27f4f0c9e9a83f3e59f"

GENRES = {
    "Action": 28,
    "Drama": 18,
    "Comedy": 35,
    "Horror": 27,
    "Crime": 80
}

# ---------------------------
# FETCH FUNCTIONS
# ---------------------------
def fetch_movies(genre_name):
    url = "https://api.themoviedb.org/3/discover/movie"
    params = {"api_key": API_KEY, "with_genres": GENRES.get(genre_name)}

    try:
        res = requests.get(url, params=params, timeout=5)
        res.raise_for_status()
        data = res.json()
    except Exception as e:
        print("API Error:", e)
        return []

    return [{
        "title": m["title"],
        "rating": m["vote_average"],
        "poster": m.get("poster_path"),
        "popularity": m.get("popularity", 0),
        "votes": m.get("vote_count", 0)
    } for m in data.get("results", [])][:10]


def fetch_trending():
    url = "https://api.themoviedb.org/3/trending/movie/day"
    params = {"api_key": API_KEY}

    try:
        res = requests.get(url, params=params, timeout=5)
        res.raise_for_status()
        data = res.json()
    except Exception as e:
        print("API Error:", e)
        return []

    return [{
        "title": m["title"],
        "rating": m["vote_average"],
        "poster": m.get("poster_path"),
        "popularity": m.get("popularity", 0),
        "votes": m.get("vote_count", 0)
    } for m in data.get("results", [])][:10]


def search_movie(query):
    url = "https://api.themoviedb.org/3/search/movie"
    params = {"api_key": API_KEY, "query": query}

    try:
        res = requests.get(url, params=params, timeout=5)
        res.raise_for_status()
        data = res.json()
    except Exception as e:
        print("Search Error:", e)
        return []

    return [{
        "title": m["title"],
        "rating": m["vote_average"],
        "poster": m.get("poster_path"),
        "popularity": m.get("popularity", 0),
        "votes": m.get("vote_count", 0)
    } for m in data.get("results", [])][:10]


# ---------------------------
# ML MODEL
# ---------------------------
def create_dataset(movies, genre):
    return pd.DataFrame({
        "Genre": [genre]*len(movies),
        "Rating": [m["rating"] for m in movies],
        "Popularity": [m["popularity"] for m in movies],
        "Votes": [m["votes"] for m in movies]
    })


def train_model(df):
    le = LabelEncoder()
    df["Genre_encoded"] = le.fit_transform(df["Genre"])

    X = df[["Genre_encoded", "Rating", "Popularity", "Votes"]]
    y = df["Popularity"]

    model = LinearRegression()
    model.fit(X, y)

    return model, le


# ---------------------------
# UI COMPONENT
# ---------------------------
def create_horizontal_row(title_text, movies):
    tk.Label(content_frame, text=title_text,
             font=("Arial", 14, "bold"),
             bg="#111", fg="white").pack(anchor="w", padx=10)

    container = tk.Frame(content_frame, bg="#111")
    container.pack(fill="x")

    canvas = tk.Canvas(container, bg="#111", height=250)
    canvas.pack(side="left", fill="both", expand=True)

    scrollbar = tk.Scrollbar(container, orient="horizontal", command=canvas.xview)
    scrollbar.pack(side="bottom", fill="x")

    canvas.configure(xscrollcommand=scrollbar.set)

    inner = tk.Frame(canvas, bg="#111")
    canvas.create_window((0, 0), window=inner, anchor="nw")

    def on_configure(event):
        canvas.configure(scrollregion=canvas.bbox("all"))

    inner.bind("<Configure>", on_configure)

    for m in movies:
        card = tk.Frame(inner, bg="#222", width=140)
        card.pack(side="left", padx=10, pady=10)

        # Poster
        if m["poster"]:
            try:
                img_url = "https://image.tmdb.org/t/p/w200" + m["poster"]
                img_data = requests.get(img_url, timeout=5).content
                img = Image.open(io.BytesIO(img_data)).resize((120, 160))
                photo = ImageTk.PhotoImage(img)

                lbl = tk.Label(card, image=photo, bg="#222")
                lbl.image = photo
                lbl.pack()
            except:
                tk.Label(card, text="No Image", bg="#222", fg="white").pack()
        else:
            tk.Label(card, text="No Image", bg="#222", fg="white").pack()

        # Title
        tk.Label(card,
                 text=m["title"][:15],
                 wraplength=120,
                 bg="#222",
                 fg="white").pack()

        # Rating
        tk.Label(card,
                 text=f"⭐ {m['rating']}",
                 bg="#222",
                 fg="yellow").pack()


# ---------------------------
# MAIN FUNCTIONS
# ---------------------------
def load_home():
    status_label.config(text="⏳ Loading...")

    for widget in content_frame.winfo_children():
        widget.destroy()

    trending = fetch_trending()
    create_horizontal_row("🔥 Trending Now", trending)

    for genre in ["Action", "Drama"]:
        movies = fetch_movies(genre)
        create_horizontal_row(f"🎬 {genre}", movies)

    status_label.config(text="✅ Ready")


def show_genre_movies():
    threading.Thread(target=load_genre_movies, daemon=True).start()


def load_genre_movies():
    genre = combo.get()

    if not genre:
        messagebox.showwarning("Warning", "Select genre")
        return

    status_label.config(text="⏳ Loading...")

    for widget in content_frame.winfo_children():
        widget.destroy()

    movies = fetch_movies(genre)
    create_horizontal_row(f"🎬 {genre} Movies", movies)

    # Top Movie
    if movies:
        top = max(movies, key=lambda x: x["rating"])
        top_label.config(text=f"🔥 Top: {top['title']} ⭐ {top['rating']}")

        # ML Prediction
        df = create_dataset(movies, genre)
        model, le = train_model(df)

        sample = np.array([[le.transform([genre])[0],
                            movies[0]["rating"],
                            movies[0]["popularity"],
                            movies[0]["votes"]]])

        pred = model.predict(sample)
        result_label.config(text=f"📊 Predicted Popularity: {pred[0]:.2f}")

    status_label.config(text="✅ Done")


def handle_search():
    query = search_entry.get()

    if not query:
        messagebox.showwarning("Warning", "Enter movie name")
        return

    status_label.config(text="⏳ Searching...")

    for widget in content_frame.winfo_children():
        widget.destroy()

    movies = search_movie(query)
    create_horizontal_row(f"🔍 Results for '{query}'", movies)

    status_label.config(text="✅ Done")


# ---------------------------
# UI SETUP
# ---------------------------
root = tk.Tk()
root.title("🎬 MOVIE RECOMMENDER")
root.geometry("900x650")
root.configure(bg="#111")

tk.Label(root, text="🎬 MOVIE RECOMMENDER",
         font=("Arial", 22, "bold"),
         bg="#111", fg="red").pack(pady=10)

# 🔍 Search
search_entry = tk.Entry(root, width=40)
search_entry.pack(pady=5)

tk.Button(root, text="🔍 Search Movie",
          command=handle_search,
          bg="blue", fg="white").pack()

# 🎯 Genre
combo = ttk.Combobox(root, values=list(GENRES.keys()), state="readonly")
combo.pack(pady=5)

tk.Button(root, text="🎯 Search Genre",
          command=show_genre_movies,
          bg="red", fg="white").pack(pady=5)

# Status
status_label = tk.Label(root, text="", bg="#111", fg="white",
                        font=("Arial", 10, "italic"))
status_label.pack()

top_label = tk.Label(root, text="", bg="#111", fg="yellow")
top_label.pack()

# Content
content_frame = tk.Frame(root, bg="#111")
content_frame.pack(fill="both", expand=True, padx=10, pady=10)

# ML Result
result_label = tk.Label(root, text="", bg="#111", fg="lightgreen")
result_label.pack(pady=5)

# Load home
load_home()

root.mainloop()