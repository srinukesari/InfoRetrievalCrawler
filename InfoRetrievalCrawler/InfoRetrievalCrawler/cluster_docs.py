from query_index import load_index, docIds_for_terms
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from Constants import Root, Stopwords
import numpy as np
import math

def build_corpus_for_docs(doc_ids, doc_metadata):
    texts = []
    for id in doc_ids:
        meta = doc_metadata.get(id, {})
        text = meta.get("text", "")
        if not text:
            text = ""
        texts.append(text)
    return texts

def build_tfidf_for_my_collection(index, doc_ids):
    """
    Build a TF-IDF matrix using only the inverted index.
    doc_ids: list of document IDs that belong to My-collection
    """
    doc_id_set = set(doc_ids)
    n_docs = len(doc_ids)

    # 1) Build vocabulary: terms that appear in at least one of doc_ids
    vocab_terms = []
    df_values = []

    for term, entry in index.items():
        if term in Stopwords:
            continue
        postings = entry.get("postings", {})

        # keep only docs in My-collection
        docs_in_subset = [d for d in postings.keys() if d in doc_id_set]
        if not docs_in_subset:
            continue

        df_t = len(docs_in_subset)

        vocab_terms.append(term)
        df_values.append(df_t)

    n_terms = len(vocab_terms)
    print(f"Vocabulary size for My-collection: {n_terms} terms")

    # 2) map doc_id -> row index
    doc_index = {doc_id: i for i, doc_id in enumerate(doc_ids)}

    # 3) build TF-IDF matrix
    X = np.zeros((n_docs, n_terms), dtype=float)

    for term_idx, term in enumerate(vocab_terms):
        entry = index[term]
        postings = entry.get("postings", {})
        df_t = df_values[term_idx]

        # avoid division by zero
        if df_t == 0:
            continue

        # simple IDF formula
        idf_t = math.log(n_docs / df_t)

        for doc_id, tf in postings.items():
            row = doc_index.get(doc_id)
            if row is None:
                continue  # doc not in My-collection
            X[row, term_idx] = tf * idf_t

    return X, vocab_terms

def top_terms_per_cluster(kmeans,feature_names,top_n):
    # For each cluster, return the top_n terms.
    centers = kmeans.cluster_centers_
    top_terms = []

    for cluster_idx in range(centers.shape[0]):
        # sort features by weight in this cluster center
        center = centers[cluster_idx]
        indices = center.argsort()[::-1][:top_n]
        terms = [feature_names[i] for i in indices]
        top_terms.append(terms)

    return top_terms

def run_clustering_for_k(k,X,vocab_terms):
    print(f"\n================ KMeans with k = {k} ================")

    kmeans = KMeans(n_clusters=k, random_state=42, n_init="auto")
    labels = kmeans.fit_predict(X)

    # docs per cluster
    counts = {i: 0 for i in range(k)}
    for lab in labels:
        counts[lab] += 1

    print("Documents per cluster:")
    for cid, cnt in counts.items():
        print(f"  Cluster {cid}: {cnt} docs")

    # top terms
    top_terms = top_terms_per_cluster(kmeans, vocab_terms, top_n=50)
    for cid, terms in enumerate(top_terms):
        print(f"\nTop 50 terms for Cluster {cid}:")
        print(", ".join(terms))

def main():
    index_path = os.path.join(Root, "index.json")
    metadata_path = os.path.join(Root, "doc_metadata.json")

    index, doc_metadata = load_index(index_path, metadata_path)

    # Build My-collection from queries "sustainability" and "waste"
    q1 = "sustainability"
    q2 = "waste"

    q1_results = docIds_for_terms([q1], index)
    q2_results = docIds_for_terms([q2], index)
    my_collection = docIds_for_terms([q1,q2], index)

    print("=== Inverted Index statistics ===")
    print("Total documents in index:", len(doc_metadata))
    print("Total terms in index:", len(index),"\n")

    print("=== My-collection statistics ===")
    print(f"Size of Q1 results ('{q1}'): {len(q1_results)}")
    print(f"Size of Q2 results ('{q2}'): {len(q2_results)}")
    print(f"Size of My-collection (union): {len(my_collection)}")

    if not my_collection:
        print("[ERROR] My-collection is empty. Check that your index has terms for these queries.")
        return

    # Build corpus of texts for My-collection
    # corpus = build_corpus_for_docs(my_collection, doc_metadata)

    X, vocab_terms = build_tfidf_for_my_collection(
        index,
        my_collection,
    )

    n_docs = X.shape[0]

    # Run KMeans for k = 2, 10, 20
    for k in [2, 10, 20]:
        if n_docs < k:
            print(f"[WARN] Not enough documents ({n_docs}) for k = {k}. Skipping.")
            continue
        run_clustering_for_k(k,X,vocab_terms)


if __name__ == "__main__":
    main()