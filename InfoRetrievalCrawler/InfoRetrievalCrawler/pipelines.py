# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html

import logging
logging.getLogger("pdfminer").setLevel(logging.ERROR)

# useful for handling different item types with a single interface
from itemadapter import ItemAdapter
import os
import json
import requests
from InfoRetrievalCrawler.helper import Helper
from InfoRetrievalCrawler.Constants import Root, IndexFile, MetadataFile

class InforetrievalcrawlerPipeline:
    def __init__(self):
        self.data_dir = Root
        self.pdf_dir = os.path.join(self.data_dir, "pdfs")
        self.index_path = os.path.join(self.data_dir, IndexFile)
        self.meta_path = os.path.join(self.data_dir, MetadataFile)

        self.index = {}
        self.metadata = {}
        self.next_doc_id = 1
        
        # Load existing index and metadata if they exist
        if os.path.exists(self.index_path):
            try:
                with open(self.index_path, "r", encoding="utf-8") as f:
                    self.index = json.load(f)
                print("========== Loaded existing index from {self.index_path}")
            except Exception as e:
                print("========== Could not load existing index: {e}")
        
        if os.path.exists(self.meta_path):
            try:
                with open(self.meta_path, "r", encoding="utf-8") as f:
                    self.metadata = json.load(f)
                if self.metadata:
                    self.next_doc_id = max(int(k) for k in self.metadata.keys()) + 1
                print("========== Loaded existing metadata from {self.meta_path}")
            except Exception as e:
                print("========== Could not load existing metadata: {e}")


    @classmethod
    def from_crawler(cls, crawler):
        # Scrapy uses this to create the pipeline
        return cls()
    
    def open_spider(self, spider):
        spider.logger.info("[Pipeline] Spider started. Building inverted index...")

    def close_spider(self, spider):
        # Save the index and metadata to files
        with open(self.index_path, "w", encoding="utf-8") as f:
            json.dump(self.index, f)
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f)

        spider.logger.info("[Pipeline] Spider closed. Inverted index and metadata saved Successfully!!!")

    def download_pdf(self, pdf_url, spider):
        try:
            spider.logger.info(f"[Pipeline] Downloading PDF: {pdf_url}")
            resp = requests.get(pdf_url, timeout=20)
            resp.raise_for_status()
        except Exception as e:
            spider.logger.warning(f"[Pipeline] Failed to download {pdf_url}: {e}")
            return None
        
        # choose filename from url
        filename = os.path.basename(pdf_url.split("?", 1)[0]) or "document.pdf"
        if not filename.lower().endswith(".pdf"):
            filename += ".pdf"

        path = os.path.join(self.pdf_dir, filename)

        # avoid overwriting if same file name
        base, ext = os.path.splitext(path)
        counter = 1
        while os.path.exists(path):
            path = f"{base}_{counter}{ext}"
            counter += 1

        try:
            with open(path, "wb") as f:
                f.write(resp.content)
        except Exception as e:
            spider.logger.warning(f"[Pipeline] Error saving PDF {path}: {e}")
            return None
        
        spider.logger.info(f"[Pipeline] PDF saved to: {path}")
        return path 
    
    # process each pdf and insert into inverted index
    def process_item(self, item, spider):
        # print("Processed item in pipeline:", item)
        pdf_url = item.get("pdf_url")
        if not pdf_url:
            return item
        
        # 1. Download PDF
        pdf_path = self.download_pdf(pdf_url, spider)
        if not pdf_path:
            return item  # skip if download failed
        
        # 2. Extract text from PDF (simple approach)
        text = Helper.extract_pdf_text(pdf_path, spider)
        if not text:
            return item # skip if text extraction failed
        
        # 3. Assign document ID
        self.metadata[self.next_doc_id] = {
            "pdf_url": pdf_url,
            "local_path": pdf_path,
            "source_page": item.get("source_page", ""),
            # "text": text
        }

        # 4. Tokenize
        helper = Helper()
        tokens = helper.tokenize(text)

        # 5. Update inverted index
        self.update_index(self.next_doc_id, tokens)

        # 6. Increment document ID counter for next document
        self.next_doc_id += 1

        # 7. Delete downloaded temporary PDF 
        try:
            os.remove(pdf_path)
            spider.logger.info(f"[Pipeline] Deleted temporary PDF: {pdf_path}")
        except OSError as e:
            spider.logger.warning(f"[Pipeline] Could not delete {pdf_path}: {e}")

        spider.logger.info(f"[Pipeline] No of Documents Completed Indexing: {self.next_doc_id - 1}")

        return item

    
        
    def update_index(self, doc_id, tokens):
        seen_in_doc = set()

        for term in tokens:
            entry = self.index.get(term)
            if entry is None:
                entry = {"df": 0, "postings": {}}
                self.index[term] = entry

            postings = entry["postings"]
            postings[doc_id] = postings.get(doc_id, 0) + 1

            if term not in seen_in_doc:
                entry["df"] += 1
                seen_in_doc.add(term)