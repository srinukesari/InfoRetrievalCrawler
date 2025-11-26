# Project 2: Spectrum Crawler, Indexing, and Clustering

This project crawls Concordia’s Spectrum (Open Access) portal, extracts text from PDF documents, builds an inverted index, and performs TF–IDF + KMeans clustering on a subset of documents related to **"sustainability"** and **"waste"**.

## 1. Environment Setup

### Python Version
Tested with Python 3

### Install Dependencies

```bash
pip install -r requirements.txt
```

## 2. Running the Crawler

From project root (directory containing scrapy.cfg):

```bash
scrapy crawl crawl_concordia_spectrum -a max_pdfs=40
```

This will:
- Crawl inside `library.concordia.ca`
- Respect robots.txt
- Download up to 40 PDFs temporarily
- Extract text for each PDF
- Build `data/index.json` (inverted index)
- Build `data/doc_metadata.json` (metadata + full extracted text)
- Delete PDF files after processing

## 3. Running the Query Script

```bash
python query_index.py
```

This:
- Loads index + metadata
- Runs assignment queries `"sustainability"` and `"waste"`
- Prints:
  - Number of documents for each
  - Size of **My-collection** = union of both query results

Custom query example:
run the cmd and there is interactive user interface to run custom queries


## 4. Running the Clustering Script

```bash
python cluster_documents.py
```

This script:
1. Recomputes My-collection  
2. Builds TF–IDF vectors from stored text  
3. Runs KMeans for k = 2, 10, 20  
4. Prints:
   - Document counts per cluster  
   - Top 50 terms per cluster  

## 5. Reproducibility Steps

```bash
pip install -r requirements.txt
scrapy crawl crawl_concordia_spectrum -a max_pdfs=40
python query_index.py
python cluster_documents.py
```

All steps reproduce the results shown in the report and demo.
