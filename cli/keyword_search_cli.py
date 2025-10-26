#!/usr/bin/env python3

import argparse
import json
import os
import string


def load_json(file_path):
    # --- Load JSON file ---
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data

def main() -> None:
    parser = argparse.ArgumentParser(description="Keyword Search CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    search_parser = subparsers.add_parser("search", help="Search movies using BM25")
    search_parser.add_argument("query", type=str, help="Search query")

    args = parser.parse_args()

    match args.command:
        case "search":
            # print the search query here
            search_query = args.query
            print(f"Searching for: {args.query}")

            # --- Remove punctuation and lowercase ---
            translator = str.maketrans("", "", string.punctuation)
            clean_query = search_query.translate(translator).lower()

            # load json
            data = load_json(os.path.join(os.getcwd(), "data", "movies.json"))

            # --- Search and filter ---
            movies = data.get("movies", [])
            results = []
            for movie in movies:
                title = movie.get("title", "")
                clean_title = title.translate(translator).lower()

                if clean_query in clean_title:
                    results.append(movie)

            # --- Sort by ID ascending ---
            results.sort(key=lambda m: m.get("id", 0))

            # --- Truncate to 5 results ---
            results = results[:5]

            # --- Print output ---
            for i, movie in enumerate(results, start=1):
                print(f"{i}. {movie.get('title', 'Unknown Title')}")
        case _:
            parser.print_help()


if __name__ == "__main__":
    main()