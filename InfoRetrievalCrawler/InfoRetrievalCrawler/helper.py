import re
import os
from pdfminer.high_level import extract_text
import requests

class Helper:
    def __init__(self):
        self.stopwords = {
                        "the", "is", "at", "which", 
                        "on", "and", "a", "an", "in", "to", "of", "for", 
                        "with", "that", "by", "this", "it", "from", "as", 
                        "be", "are", "was", "were", "or", "not", "but", 
                        "have", "has", "had", "they", "you", "he", "she", 
                        "we", "his", "her", "its", "my", "your", "our", 
                        "all", "any", "some", "no", "so", "if", "then", 
                        "there", "when", "where", "what", "who", "how"
                        }
        
    def tokenize(self, text):
        text = text.lower()
        words = re.findall(r"[a-z0-9]+", text)
        return [w for w in words if w not in self.stopwords and len(w) > 2]
    
    @staticmethod
    def extract_pdf_text(pdf_path, spider):
        # extract text from the PDF using pdfminer.six
        try:
            text = extract_text(pdf_path)
            if not text or not text.strip():
                spider.logger.warning(f"[Pipeline] Empty text extracted from {pdf_path}")
                return None
            return text
        except Exception as e:
            spider.logger.warning(f"[Pipeline] Failed to extract text from {pdf_path}: {e}")
            return None

        