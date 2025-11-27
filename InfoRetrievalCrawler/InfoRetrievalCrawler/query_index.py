import json
import os
import math
from helper import Helper
from Constants import Root, IndexFile, MetadataFile

# Load the inverted index and metadata from JSON files
def load_index(index_path, metadata_path):
    if not os.path.exists(index_path) or not os.path.exists(metadata_path):
        raise FileNotFoundError(
            f"index.json or doc_metadata.json not found. "
            f"Expected at:\n  {index_path}\n  {metadata_path}"
        )

    with open(index_path, "r", encoding="utf-8") as f:
        index = json.load(f)
    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    return index, metadata

def docIds_for_terms(query_terms, index):
    # return all doc_ids that contain ANY of the query terms.
    docs = set()
    for term in query_terms:
        term_entry = index.get(term)
        if not term_entry:
            continue
        postings = term_entry.get("postings", {})
        docs.update(postings.keys())
    return docs

def ranked_query(query_terms,index,metadata,top_k = 20):
        if not query_terms:
            return []

        N = len(metadata)
        scores = {}

        for term in query_terms:
            term_entry = index.get(term)
            if not term_entry:
                continue

            df = term_entry.get("df", 0)
            postings = term_entry.get("postings", {})

            # IDF calculation
            idf = math.log((N + 1) / (df + 1)) + 1

            for doc_id, tf in postings.items():
                scores[doc_id] = scores.get(doc_id, 0.0) + tf * idf

        # sort by score descending
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        return ranked[:top_k]

def print_results(name, ranked_docs, metadata, limit = 10):
    print(f"\n======== Results for query: {name} =========")
    print(f"Total retrieved: {len(ranked_docs)}")

    for i, (doc_id, score) in enumerate(ranked_docs[:limit], start=1):
        meta = metadata.get(doc_id, {})
        pdf_path = meta.get("local_path", "<unknown>")
        pdf_url = meta.get("pdf_url", "<unknown>")
        print(f"{i:2d}. doc_id={doc_id}, score={score:.4f}")
        print(f"    pdf_path: {pdf_path}")
        print(f"    pdf_url : {pdf_url}")

def main():
    print("Loading index and metadata...")
    index_path = os.path.join(Root, IndexFile)
    metadata_path = os.path.join(Root, MetadataFile)
    index, metadata = load_index(index_path, metadata_path)

    while True:
        choice = input("\n1: Test queries\n0: Exit\nEnter Choice: ").strip()
        if choice == "0":
            break
        elif choice != "1":
            print("Invalid choice. Please try again.")
            continue

        query = input("Enter query terms (space-separated): or \n"\
                    "press enter to run default queries : ").strip()
        
        if not query:
            print("Running Default Query: sustainability waste")
            query = "sustainability waste"

        print(f"Processing query: {query}")
        helper = Helper()
        tokens = helper.tokenize(query)
        ranked_docs = ranked_query(tokens, index, metadata, top_k=20)
        print_results(query, ranked_docs, metadata, limit=10)

if __name__ == "__main__":
    main()