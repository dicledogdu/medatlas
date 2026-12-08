"""Toplanan korpusu parça parça kalıcı ChromaDB'ye aktar ve temaları üret."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

BASE = Path(__file__).resolve().parent
MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
MODEL_REVISION = '1110a243fdf4706b3f48f1d95db1a4f5529b4d41'


def document(paper):
    return paper['title'] + '\n\n' + paper['abstract']


def content_hash(paper):
    # Metadata değişirse de belge güncellensin.
    return hashlib.sha256(json.dumps(paper, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def prune_managed_index(collection, valid_ids):
    obsolete = []
    for offset in range(0, collection.count(), 1000):
        page = collection.get(offset=offset, limit=1000, include=['metadatas'])
        for pid, metadata in zip(page['ids'], page['metadatas']):
            if (metadata or {}).get('corpus_managed') and pid not in valid_ids:
                obsolete.append(pid)
    for offset in range(0, len(obsolete), 1000):
        collection.delete(ids=obsolete[offset:offset + 1000])
    return len(obsolete)


def index_corpus(db_path, chroma_path, device='cpu', batch_size=32):
    import torch
    torch.set_num_threads(4)
    import chromadb
    from chromadb.config import Settings
    from sentence_transformers import SentenceTransformer
    db = sqlite3.connect(db_path)
    client = chromadb.PersistentClient(path=str(chroma_path), settings=Settings(anonymized_telemetry=False))
    collection = client.get_or_create_collection(name='health_papers', metadata={'hnsw:space': 'cosine'})
    model = SentenceTransformer(MODEL, revision=MODEL_REVISION, trust_remote_code=False, cache_folder=str(BASE / 'model_cache'), device=device)
    rows = db.execute('SELECT id, payload FROM papers ORDER BY id')
    total = db.execute('SELECT COUNT(*) FROM papers').fetchone()[0]
    processed, updated = 0, 0
    valid_ids = set()
    while True:
        chunk = rows.fetchmany(256)
        if not chunk:
            break
        papers = [json.loads(payload) for _, payload in chunk]
        valid_ids.update(p['paper_id'] for p in papers)
        existing = collection.get(ids=[p['paper_id'] for p in papers], include=['metadatas'])
        hashes = {pid: (meta or {}).get('content_hash') for pid, meta in zip(existing['ids'], existing['metadatas'])}
        changed = [p for p in papers if hashes.get(p['paper_id']) != content_hash(p)]
        if changed:
            docs = [document(p) for p in changed]
            vectors = model.encode(docs, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False)
            metadata = []
            for p in changed:
                metadata.append({'source': p['source'], 'sources': '; '.join(p['sources']),
                    'year': int(p.get('year') or 0), 'authors': p.get('authors', ''),
                    'title': p['title'], 'doi': p.get('doi') or '', 'url': p.get('url') or '',
                    'topics': '; '.join(p['topics']), 'is_preprint': bool(p.get('is_preprint', False)),
                    'license': p.get('license', ''), 'license_source_url': p.get('license_source_url', ''),
                    'changes': p.get('changes', ''),
                    'content_hash': content_hash(p), 'embedding_model': MODEL, 'corpus_managed': True})
            collection.upsert(ids=[p['paper_id'] for p in changed], documents=docs,
                              embeddings=vectors.tolist(), metadatas=metadata)
            updated += len(changed)
        processed += len(chunk)
        print(json.dumps({'indexed_checked': processed, 'total': total, 'updated': updated}), flush=True)
    removed = prune_managed_index(collection, valid_ids)
    db.close()
    return {'papers': total, 'updated': updated, 'removed_obsolete': removed, 'chroma_count': collection.count(), 'model': MODEL}


def build_themes(db_path, output_dir, n_topics=15):
    import numpy as np
    from sklearn.cluster import MiniBatchKMeans
    from sklearn.feature_extraction.text import TfidfVectorizer
    db = sqlite3.connect(db_path)
    papers = [json.loads(payload) for (payload,) in db.execute('SELECT payload FROM papers ORDER BY id')]
    db.close()
    if len(papers) < n_topics:
        raise ValueError('Tema sayısından daha fazla makale gerekiyor')
    vectorizer = TfidfVectorizer(max_features=10000, stop_words='english', min_df=3,
                                 max_df=0.85, ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(document(p) for p in papers)
    model = MiniBatchKMeans(n_clusters=n_topics, random_state=42, n_init=5, batch_size=1024)
    labels = model.fit_predict(matrix)
    keywords = vectorizer.get_feature_names_out()
    topics = []
    for cluster, count in Counter(int(x) for x in labels).most_common():
        words = keywords[np.argsort(model.cluster_centers_[cluster])[-10:][::-1]].tolist()
        topics.append({'rank': len(topics) + 1, 'name': ' / '.join(words[:3]),
                       'documents': count, 'percentage': round(count / len(papers) * 100, 2),
                       'keywords': ', '.join(words)})
    summary = {'total_documents': len(papers), 'total_topics': len(topics), 'topics': topics,
               'method': 'TF-IDF + MiniBatchKMeans; isimler kümenin en güçlü terimlerinden üretilir',
               'generated_at': datetime.now(timezone.utc).isoformat()}
    output_dir.mkdir(parents=True, exist_ok=True)
    temporary = output_dir / 'temalar.json.tmp'
    temporary.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(output_dir / 'temalar.json')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=BASE / 'veriler/corpus.sqlite3')
    parser.add_argument('--chroma', type=Path, default=BASE / 'chromadb_data')
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--batch-size', type=int, default=128)
    parser.add_argument('--themes-only', action='store_true')
    args = parser.parse_args()
    if not args.db.is_file():
        parser.error('Önce collect.py ile makaleleri toplayın')
    if not args.themes_only:
        print(json.dumps(index_corpus(args.db, args.chroma, args.device, args.batch_size)), flush=True)
    summary = build_themes(args.db, BASE / 'analiz')
    print(json.dumps({'total_documents': summary['total_documents'], 'total_topics': summary['total_topics']}), flush=True)


if __name__ == '__main__':
    main()
