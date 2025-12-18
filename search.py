from elasticsearch import Elasticsearch
import pandas as pd
import math
import json

with open("data/synonyms.json", "r", encoding="utf-8") as f:
    SYNONYMS = json.load(f)

INDEX_NAME = "pikabu"

def expand_with_synonyms(query):
    words = query.lower().split()
    expanded = []

    for w in words:
        expanded.append(w)
        if w in SYNONYMS:
            expanded.extend(SYNONYMS[w])

    return " ".join(expanded)

def search(es, query, size=10):
    expanded_query = expand_with_synonyms(query)

    body = {
        "min_score": 2.0,
        "query": {
            "multi_match": {
                "query": expanded_query,
                "fields": ["title^3", "content"],
                "fuzziness": "AUTO"
            }
        }
    }

    res = es.search(index=INDEX_NAME, body=body, size=size)

    results = []
    for i, hit in enumerate(res["hits"]["hits"], start=1):
        src = hit["_source"]
        print("-" * 50)
        print(f"Rank: {i}")
        print("Title:", src["title"])
        print("URL:", src["url"])
        print("SCORE:", hit["_score"])

        results.append({
            "query": query,
            "rank": i,
            "title": src["title"],
            "url": src["url"]
        })

    return results


def evaluate_serp(all_results, k=10):
    print("\n--- Режим оценки качества ---")
    for res in all_results:
        rel = input(f"Оцените релевантность для [{res['query']}] - {res['title']} (0=нерелевантно,1=слабо,2=релевантно): ")
        try:
            rel = int(rel)
        except:
            rel = 0
        res['relevance'] = rel

    df = pd.DataFrame(all_results)
    df.to_csv("serp_results.csv", index=False, encoding="utf-8")
    print("Результаты сохранены в serp_results.csv")

    # Метрики
    queries = df['query'].unique()
    precision_list, recall_list, ndcg_list = [], [], []

    for q in queries:
        qdf = df[df['query'] == q].sort_values('rank').head(k)
        relevances = qdf['relevance'].tolist()
        total_relevant = df[df['query']==q]['relevance'].sum()
        relevant_in_top_k = sum([1 for r in relevances if r>0])

        precision = relevant_in_top_k / k
        recall = relevant_in_top_k / total_relevant if total_relevant else 0
        precision_list.append(precision)
        recall_list.append(recall)

        dcg = sum([(2**r - 1) / math.log2(idx+2) for idx, r in enumerate(relevances)])
        ideal_relevances = sorted(df[df['query']==q]['relevance'], reverse=True)[:k]
        idcg = sum([(2**r - 1) / math.log2(idx+2) for idx, r in enumerate(ideal_relevances)])
        ndcg = dcg / idcg if idcg > 0 else 0
        ndcg_list.append(ndcg)

    print("\n--- Средние метрики ---")
    print(f"Precision@{k}: {sum(precision_list)/len(precision_list):.3f}")
    print(f"Recall@{k}: {sum(recall_list)/len(recall_list):.3f}")
    print(f"NDCG@{k}: {sum(ndcg_list)/len(ndcg_list):.3f}")


if __name__ == "__main__":
    es = Elasticsearch("http://localhost:9200")
    all_results = []

    print("Введите запрос (exit для выхода):")
    while True:
        q = input("Запрос: ")
        if q.lower() == "exit":
            break
        results = search(es, q, size=10)
        all_results.extend(results)

    if all_results:
        evaluate_serp(all_results, k=10)
    else:
        print("Поиск завершён. Нет результатов для оценки качества.")
