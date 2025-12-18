import json
from elasticsearch import Elasticsearch
from pymorphy2 import MorphAnalyzer
import re

# Настройки
INDEX_NAME = "documents"
DATA_FILE = "data/documents.json"

# Elasticsearch
es = Elasticsearch("http://localhost:9200")

# Морфологический анализатор
morph = MorphAnalyzer()

# Стоп-слова
STOP_WORDS = set(["и", "в", "на", "с", "что", "по", "как", "для", "к", "это"])


# Предобработка текста
def preprocess(text):
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)  # удаляем пунктуацию
    tokens = [morph.parse(t)[0].normal_form for t in text.split() if t not in STOP_WORDS]
    return " ".join(tokens)


# Индексация документов
def index_documents():
    with open(DATA_FILE, encoding="utf-8") as f:
        docs = json.load(f)

    for doc in docs:
        doc_body = {
            "title": preprocess(doc["title"]),
            "content": preprocess(doc["content"]),
        }
        es.index(index=INDEX_NAME, body=doc_body)


if __name__ == "__main__":
    if es.indices.exists(index=INDEX_NAME):
        es.indices.delete(index=INDEX_NAME)
    es.indices.create(index=INDEX_NAME)
    index_documents()
    print("Индексация завершена!")
