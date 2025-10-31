#!/usr/bin/env python3

import argparse
import json
import os
import pickle
import string
from nltk.stem import PorterStemmer

class InvertedIndex:
    def __init__(self, translator):
        self.index = {}
        self.docmap = {}
        self.translator = translator

    def __add_document(self, doc_id, text):
        token_text = clean_and_tokenize(text, self.translator)
        self.index[doc_id] = token_text

    def get_documents(self, term) -> list:
        term = term.lower()
        document_ids = list()
        for doc_id, terms in self.index.items():
            if term in terms:
                document_ids.append(doc_id)
        return sorted(document_ids)

    def build(self, movies):
        for m in movies['movies']:
            text = f"{m['title']} {m['description']}"
            self.__add_document(m['id'], text)
            self.docmap[m['id']] = m

    def save(self):
        if not os.path.isdir("cache"):
            os.mkdir("cache")
        pickle.dump(self.index, open(os.path.join("cache", "index.pkl"), "wb"))
        pickle.dump(self.docmap, open(os.path.join("cache", "docmap.pkl"), "wb"))


def load_json(file_path):
    # --- Load JSON file ---
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data

def load_stop_words(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        data = f.read().splitlines()
    return data

def clean_and_tokenize(text: str, translator):
    """Remove punctuation, lowercase, split into non-empty tokens."""
    clean_text = text.translate(translator).lower()
    tokens = [t for t in clean_text.split() if t]
    return tokens

def clean_stop_words(words: list, stop_words: list):
    """Remove stop words."""
    return [word for word in words if word not in stop_words]


def main() -> None:
    parser = argparse.ArgumentParser(description="Keyword Search CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    search_parser = subparsers.add_parser("search", help="Search movies using BM25")
    search_parser.add_argument("query", type=str, help="Search query")
    subparsers.add_parser("build", help="Build index")

    args = parser.parse_args()

    translator = str.maketrans("", "", string.punctuation)
    # load json
    data = load_json(os.path.join(os.getcwd(), "data", "movies.json"))
    # load stop words
    stop_words = load_stop_words(os.path.join(os.getcwd(), "data", "stopwords.txt"))

    stemmer = PorterStemmer()

    match args.command:
        case "search":
            # print the search query here
            search_query = args.query
            print(f"Searching for: {args.query}")

            query_tokens = clean_and_tokenize(search_query, translator)
            query_tokens = clean_stop_words(query_tokens, stop_words)

            stem_words = []
            for token in query_tokens:
                stem_words.append(stemmer.stem(token))
            query_tokens = stem_words.copy()

            # --- Search and filter ---
            movies = data.get("movies", [])
            results = []
            for movie in movies:
                title = movie.get("title", "")
                title_tokens = clean_and_tokenize(title, translator)
                title_tokens = clean_stop_words(title_tokens, stop_words)

                # Match if any query token appears in any title token
                if any(q in t for q in query_tokens for t in title_tokens):
                    results.append(movie)

            # --- Sort by ID ascending ---
            results.sort(key=lambda m: m.get("id", 0))

            # --- Truncate to 5 results ---
            results = results[:5]

            # --- Print output ---
            for i, movie in enumerate(results, start=1):
                print(f"{i}. {movie.get('title', 'Unknown Title')}")
        case "build":
            inv_idx = InvertedIndex(translator)
            inv_idx.build(data)
            inv_idx.save()
        case _:
            parser.print_help()


if __name__ == "__main__":
    main()