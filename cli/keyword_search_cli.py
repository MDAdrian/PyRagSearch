#!/usr/bin/env python3

import argparse
import json
import os
import pickle
import string
import sys
from collections import Counter, defaultdict

from nltk.stem import PorterStemmer

class InvertedIndex:
    def __init__(self, translator, stopwords, stemmer):
        self.index = {}
        self.docmap = {}
        self.term_frequencies = defaultdict(Counter)
        self.translator = translator
        self.stopwords = stopwords
        self.stemmer = stemmer
        self.index_path = os.path.join("cache", "index.pkl")
        self.docmap_path = os.path.join("cache", "docmap.pkl")
        self.term_frequencies_path = os.path.join("cache", "term_frequencies.pkl")

    def __add_document(self, doc_id, text):
        token_text = clean_and_tokenize(text, self.translator)
        self.index[doc_id] = token_text
        for token in token_text:
            self.term_frequencies[doc_id][token] += 1

    def get_documents(self, term) -> list:
        term = term.lower()
        document_ids = [
            doc_id
            for doc_id, tokens in self.index.items()
            if any(token.startswith(term) for token in tokens)
        ]
        return sorted(document_ids)

    def get_tf(self, doc_id: str, term: str) -> int:
        tokenized_term = clean_and_tokenize(term, self.translator)
        if len(tokenized_term) > 1:
            raise Exception(f"Multiple tokens for term '{tokenized_term}'")
        doc_id = int(doc_id)
        keys = self.term_frequencies[doc_id].keys()
        if not tokenized_term[0] in self.term_frequencies[doc_id].keys():
            return 0
        return self.term_frequencies[doc_id][tokenized_term[0]]

    def build(self, movies):
        for m in movies:
            text = f"{m['title']} {m['description']}"
            self.__add_document(m['id'], text)
            self.docmap[m['id']] = m

    def save(self):
        if not os.path.isdir("cache"):
            os.mkdir("cache")
        pickle.dump(self.index, open(self.index_path, "wb"))
        pickle.dump(self.docmap, open(self.docmap_path, "wb"))
        pickle.dump(self.term_frequencies, open(self.term_frequencies_path, "wb"))

    def load(self):
        if not os.path.exists(self.index_path):
            raise FileNotFoundError("Index does not exist")
        if not os.path.exists(self.docmap_path):
            raise FileNotFoundError("Docmap does not exist")
        if not os.path.exists(self.term_frequencies_path):
            raise FileNotFoundError("Term Frequencies does not exist")
        with open(self.index_path, "rb") as f:
            self.index = pickle.load(f)
        with open(self.docmap_path, "rb") as f:
            self.docmap = pickle.load(f)
        with open(self.term_frequencies_path, "rb") as f:
            self.term_frequencies = pickle.load(f)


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

def clean_to_stem(tokens: list, stemmer):
    stem_words = []
    for token in tokens:
        stem_words.append(stemmer.stem(token))
    stem_tokens = stem_words.copy()
    return stem_tokens


def main() -> None:
    parser = argparse.ArgumentParser(description="Keyword Search CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    search_parser = subparsers.add_parser("search", help="Search movies using BM25")
    search_parser.add_argument("query", type=str, help="Search query")

    subparsers.add_parser("build", help="Build index")

    tf_parser = subparsers.add_parser("tf", help="Term Frequency")
    tf_parser.add_argument("doc_id", type=str, help="Document Id")
    tf_parser.add_argument("term", type=str, help="Term")

    args = parser.parse_args()

    translator = str.maketrans("", "", string.punctuation)
    # load json
    movies = load_json(os.path.join(os.getcwd(), "data", "movies.json"))
    movies = movies["movies"]
    # load stop words
    stop_words = load_stop_words(os.path.join(os.getcwd(), "data", "stopwords.txt"))

    stemmer = PorterStemmer()
    inv_idx = InvertedIndex(translator, stop_words, stemmer)
    inv_idx.load()

    match args.command:
        case "search":
            # print the search query here
            search_query = args.query
            print(f"Searching for: {args.query}")

            query_tokens = clean_and_tokenize(search_query, translator)
            query_tokens = clean_stop_words(query_tokens, stop_words)

            query_tokens = clean_to_stem(query_tokens, stemmer)

            # --- Search and filter ---
            inv_idx.load()

            results = []
            for query_token in query_tokens:
                found_items = inv_idx.get_documents(query_token)
                results.extend(found_items)

            # movies = data.get("movies", [])
            # for movie in movies:
            #     title = movie.get("title", "")
            #     title_tokens = clean_and_tokenize(title, translator)
            #     title_tokens = clean_stop_words(title_tokens, stop_words)
            #
            #     # Match if any query token appears in any title token
            #     if any(q in t for q in query_tokens for t in title_tokens):
            #         results.append(movie)
            #
            # --- Sort by ID ascending ---
            # results.sort(key=lambda m: m.get("id", 0))

            # --- Truncate to 5 results ---
            results = results[:5]
            #
            # --- Print output ---
            for movie_id in results:
                print(f"{movies[movie_id-1].get('id')}. {movies[movie_id-1].get('title', 'Unknown Title')}")
        case "build":
            print("Building inverted index...")
            inv_idx = InvertedIndex(translator, stop_words, stemmer)
            inv_idx.build(movies)
            inv_idx.save()
            print("Inverted index built successfully.")
        case "tf":
            frequency = inv_idx.get_tf(args.doc_id, args.term)
            print(f" Frequency of {args.term} for {args.doc_id}: {frequency}")


if __name__ == "__main__":
    main()