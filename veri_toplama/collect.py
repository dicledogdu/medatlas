"""Sağlık makalelerini sayfalı, yeniden başlatılabilir biçimde topla.

Kullanım: python veri_toplama/collect.py --target 50000
PubMed kayıtları Europe PMC'nin MED indeksi üzerinden alınır; tam metin indirilmez.
"""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from collections import deque
from datetime import date, datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sqlite3
import time
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = Path(__file__).resolve().parent
TOPICS = {
    "oncology": 'cancer OR oncology OR neoplasm',
    "cardiovascular": 'cardiovascular OR cardiology OR "heart disease"',
    "metabolic": 'diabetes OR obesity OR "metabolic disease"',
    "neurology": 'neurology OR dementia OR Alzheimer OR Parkinson',
    "infectious": '"infectious disease" OR infection OR vaccine',
    "mental_health": '"mental health" OR psychiatry OR depression',
    "public_health": '"public health" OR epidemiology OR prevention',
    "maternal_child": 'pediatric OR maternal OR pregnancy OR neonatal',
    "immunology": 'autoimmune OR immunology OR inflammation',
    "digital_health": '"digital health" OR "medical imaging" OR "clinical artificial intelligence"',
}
HEALTH_TERMS = re.compile(
    r'\b(health\w*|medic\w*|clinic\w*|patient\w*|disease\w*|cancer\w*|'
    r'diabet\w*|cardio\w*|neuro\w*|psychiatr\w*|therap\w*|diagnos\w*|'
    r'vaccine\w*|epidemiolog\w*|pediatric\w*|maternal|pregnan\w*|infection\w*)\b', re.I
)
FIELDS = ['paper_id', 'source', 'sources', 'retrieved_via', 'source_id', 'doi', 'pmid',
          'title', 'abstract', 'year', 'authors', 'journal_or_conference', 'url',
          'topics', 'publication_type', 'is_preprint', 'collected_at']


def text(value):
    if isinstance(value, list):
        value = '; '.join(str(x) for x in value)
    value = html.unescape(str(value or ''))
    if '<' in value and '>' in value:
        value = BeautifulSoup(value, 'html.parser').get_text(' ')
    return ' '.join(html.unescape(value).split())


def identifiers(paper):
    keys = []
    doi = str(paper.get('doi') or '').strip().lower()
    doi = re.sub(r'^https?://(?:dx\.)?doi\.org/', '', doi)
    doi = re.sub(r'^doi:\s*', '', doi)
    if doi:
        paper['doi'] = doi
        keys.append('doi:' + doi)
    if paper.get('pmid'):
        keys.append('pmid:' + str(paper['pmid']))
    if paper.get('source_id'):
        sid = str(paper['source_id'])
        if paper['source'] == 'arxiv':
            sid = re.sub(r'v\d+$', '', sid)
        keys.append(paper['source'] + ':' + sid)
    title = re.sub(r'[^\w]+', '', paper['title'].casefold())
    if len(title) >= 30:
        keys.append('title:' + hashlib.sha256(title.encode()).hexdigest())
    return keys


class Corpus:
    def __init__(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS papers (id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS identifiers (
                key TEXT PRIMARY KEY, paper_id TEXT NOT NULL REFERENCES papers(id));
            CREATE TABLE IF NOT EXISTS checkpoints (job TEXT PRIMARY KEY, payload TEXT NOT NULL);
        ''')

    def count(self):
        return self.db.execute('SELECT COUNT(*) FROM papers').fetchone()[0]

    def checkpoint(self, job):
        row = self.db.execute('SELECT payload FROM checkpoints WHERE job=?', (job,)).fetchone()
        return json.loads(row[0]) if row else {'cursor': '*', 'seen': 0, 'complete': False}

    def merge(self, old, new):
        # Özet kesilmez; daha uzun özet ve mevcut tanımlayıcılar korunur.
        merged = dict(old)
        for key, value in new.items():
            if value and (not merged.get(key) or (key == 'abstract' and len(value) > len(merged[key]))):
                merged[key] = value
        for key in ('sources', 'topics', 'retrieved_via'):
            merged[key] = sorted(set(old.get(key, []) + new.get(key, [])))
        return merged

    def add(self, paper, topic):
        paper = dict(paper)
        paper['title'], paper['abstract'] = text(paper.get('title')), text(paper.get('abstract'))
        if len(paper['title']) < 10 or len(paper['abstract']) < 200:
            return 'rejected'
        keys = identifiers(paper)
        if not keys:
            return 'rejected'
        paper['sources'] = [paper['source']]
        paper['topics'] = [topic]
        paper['retrieved_via'] = [paper.get('retrieved_via', paper['source'])]
        paper['collected_at'] = datetime.now(timezone.utc).isoformat()
        placeholders = ','.join('?' for _ in keys)
        matches = self.db.execute(
            f'SELECT DISTINCT paper_id FROM identifiers WHERE key IN ({placeholders})', keys
        ).fetchall()
        pid = matches[0][0] if matches else hashlib.sha256(keys[0].encode()).hexdigest()[:32]
        # Bir DOI ile daha önce ayrı kaydedilen iki kaydı bağlayan sonuçları da birleştir.
        for (existing_id,) in matches:
            old = json.loads(self.db.execute('SELECT payload FROM papers WHERE id=?', (existing_id,)).fetchone()[0])
            paper = self.merge(old, paper)
            if existing_id != pid:
                self.db.execute('UPDATE identifiers SET paper_id=? WHERE paper_id=?', (pid, existing_id))
                self.db.execute('DELETE FROM papers WHERE id=?', (existing_id,))
        paper['paper_id'] = pid
        self.db.execute('INSERT OR REPLACE INTO papers VALUES (?,?)', (pid, json.dumps(paper, ensure_ascii=False)))
        for key in keys:
            self.db.execute('INSERT OR IGNORE INTO identifiers VALUES (?,?)', (key, pid))
        return 'duplicate' if matches else 'added'

    def save_page(self, job, state, records, topic, target):
        counts = {'added': 0, 'duplicate': 0, 'rejected': 0}
        processed = 0
        with self.db:
            # Birden fazla toplama süreci aynı korpusu kullanırsa hedef kontrolü de kilit içinde kalır.
            if not self.db.in_transaction:
                self.db.execute('BEGIN IMMEDIATE')
            remaining = max(0, target - self.count())
            if remaining == 0:
                return counts
            for paper in records:
                if remaining <= 0:
                    break
                processed += 1
                result = self.add(paper, topic)
                counts[result] += 1
                if result == 'added':
                    remaining -= 1
            if processed < len(records):
                # Hedef sayfa ortasında dolduysa sonraki çalıştırmada sayfa tekrar alınır.
                previous = self.checkpoint(job)
                state = {**state, 'cursor': previous['cursor'], 'seen': previous['seen'], 'complete': False}
            self.db.execute('INSERT OR REPLACE INTO checkpoints VALUES (?,?)', (job, json.dumps(state)))
        return counts

    def export(self, directory):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / 'makaleler_tum_kaynaklar.csv'
        temporary = destination.with_suffix(f'.csv.{os.getpid()}.tmp')
        source_counts, topic_counts, years = {}, {}, {}
        total = 0
        with temporary.open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction='ignore')
            writer.writeheader()
            for (payload,) in self.db.execute('SELECT payload FROM papers ORDER BY id'):
                paper = json.loads(payload)
                source_counts[paper['source']] = source_counts.get(paper['source'], 0) + 1
                for topic in paper['topics']:
                    topic_counts[topic] = topic_counts.get(topic, 0) + 1
                year = str(paper.get('year', 'unknown'))
                years[year] = years.get(year, 0) + 1
                for field in ('sources', 'topics', 'retrieved_via'):
                    paper[field] = '; '.join(paper[field])
                writer.writerow(paper)
                total += 1
        temporary.replace(destination)
        summary = {'unique_papers': total, 'primary_sources': source_counts,
                   'topics': topic_counts, 'years': dict(sorted(years.items())),
                   'min_abstract_characters': 200, 'exported_at': datetime.now(timezone.utc).isoformat(),
                   'note': 'Başlık ve özet metadata; tam metin indirilmedi. Kaynaklar arasında yinelenen kayıtlar birleştirilir.'}
        (directory / 'collection_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
        return summary


class PoliteRetry(Retry):
    def get_backoff_time(self):
        return max(3.1, super().get_backoff_time())

    def get_retry_after(self, response):
        delay = super().get_retry_after(response)
        return max(3.1, delay) if delay is not None else None


class API:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers['User-Agent'] = 'TubitakHealthResearch/1.0 (academic metadata collection)'
        retries = PoliteRetry(total=3, read=0, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504], respect_retry_after_header=True)
        self.session.mount('https://', HTTPAdapter(max_retries=retries))
        self.last_request = {}

    def get(self, url, params, interval=1):
        host = url.split('/')[2]
        wait = interval - (time.monotonic() - self.last_request.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        self.last_request[host] = time.monotonic()
        response = self.session.get(url, params=params, timeout=(15, 45))
        response.raise_for_status()
        return response

    def europepmc(self, query, cursor, size):
        data = self.get('https://www.ebi.ac.uk/europepmc/webservices/rest/search', {
            'query': query, 'format': 'json', 'resultType': 'core',
            'pageSize': size, 'cursorMark': cursor,
        }).json()
        items = data.get('resultList', {}).get('result', [])
        records = []
        for item in items:
            journal = item.get('journalInfo', {}).get('journal', {}).get('title', '')
            records.append({'source': 'pubmed', 'retrieved_via': 'europepmc',
                'source_id': str(item.get('id', '')), 'pmid': str(item.get('pmid') or item.get('id', '')),
                'doi': item.get('doi', ''), 'title': item.get('title', ''),
                'abstract': item.get('abstractText', ''), 'year': int(item.get('pubYear') or 0),
                'authors': item.get('authorString', ''), 'journal_or_conference': journal,
                'url': 'https://pubmed.ncbi.nlm.nih.gov/' + str(item.get('id', '')) + '/',
                'publication_type': item.get('pubTypeList', {}).get('pubType', []), 'is_preprint': False})
        return records, data.get('nextCursorMark'), len(items)

    def crossref(self, query, cursor, size, start, end):
        data = self.get('https://api.crossref.org/works', {
            'query': query, 'rows': size, 'cursor': cursor,
            'filter': f'has-abstract:true,type:journal-article,from-pub-date:{start},until-pub-date:{end}',
        }, interval=2).json()['message']
        items, records = data.get('items', []), []
        for item in items:
            abstract, title = text(item.get('abstract')), text(item.get('title'))
            if not HEALTH_TERMS.search(title + ' ' + abstract):
                continue
            parts = item.get('published', {}).get('date-parts', [[0]])
            records.append({'source': 'crossref', 'source_id': item.get('DOI', ''),
                'doi': item.get('DOI', ''), 'title': title, 'abstract': abstract,
                'year': parts[0][0] if parts and parts[0] else 0,
                'authors': '; '.join(' '.join([a.get('given', ''), a.get('family', '')]).strip() for a in item.get('author', [])),
                'journal_or_conference': text(item.get('container-title')), 'url': item.get('URL', ''),
                'publication_type': 'journal-article', 'is_preprint': False})
        return records, data.get('next-cursor'), len(items)

    def arxiv(self, query, cursor, size):
        start = 0 if cursor == '*' else int(cursor)
        response = self.get('https://export.arxiv.org/api/query', {
            'search_query': query, 'start': start, 'max_results': size,
            'sortBy': 'submittedDate', 'sortOrder': 'descending',
        }, interval=3.1)
        root = ET.fromstring(response.content)
        ns = {'a': 'http://www.w3.org/2005/Atom', 'x': 'http://arxiv.org/schemas/atom'}
        records = []
        entries = root.findall('a:entry', ns)
        for item in entries:
            url = item.findtext('a:id', default='', namespaces=ns)
            if '/abs/' not in url:
                raise RuntimeError('arXiv geçerli makale yerine API hata kaydı döndürdü')
            records.append({'source': 'arxiv', 'source_id': url.split('/abs/')[-1],
                'doi': item.findtext('x:doi', default='', namespaces=ns),
                'title': item.findtext('a:title', default='', namespaces=ns),
                'abstract': item.findtext('a:summary', default='', namespaces=ns),
                'year': int(item.findtext('a:published', namespaces=ns)[:4]),
                'authors': '; '.join(a.findtext('a:name', default='', namespaces=ns) for a in item.findall('a:author', ns)),
                'url': url.replace('http:', 'https:'), 'journal_or_conference': 'arXiv',
                'publication_type': 'preprint', 'is_preprint': True})
        return records, str(start + len(entries)), len(entries)


def run_job(corpus, api, source, topic, query, limit, target, start, end):
    job = hashlib.sha256(json.dumps([source, topic, query, start, end]).encode()).hexdigest()
    state = corpus.checkpoint(job)
    if state['complete'] or state['seen'] >= limit:
        return
    while state['seen'] < limit and corpus.count() < target:
        page_size = {'pubmed': 500, 'crossref': 250, 'arxiv': 100}[source]
        size = min(page_size, limit - state['seen'], target - corpus.count())
        cursor = state['cursor']
        while True:
            try:
                if source == 'pubmed':
                    records, next_cursor, fetched = api.europepmc(query, cursor, size)
                elif source == 'crossref':
                    records, next_cursor, fetched = api.crossref(query, cursor, size, start, end)
                else:
                    records, next_cursor, fetched = api.arxiv(query, cursor, size)
                break
            except (requests.ConnectionError, requests.Timeout):
                if size <= 100:
                    raise
                size = max(100, size // 2)
                print(json.dumps({'retry': source, 'page_size': size}), flush=True)
                time.sleep(3.1)
        state = {'cursor': next_cursor, 'seen': state['seen'] + fetched,
                 'complete': fetched == 0 or not next_cursor or next_cursor == cursor,
                 'source': source, 'topic': topic, 'query': query,
                 'date_start': start, 'date_end': end,
                 'updated_at': datetime.now(timezone.utc).isoformat()}
        counts = corpus.save_page(job, state, records, topic, target)
        print(json.dumps({'source': source, 'topic': topic, 'seen': state['seen'],
                          'unique_total': corpus.count(), **counts}), flush=True)
        if state['complete']:
            break


def balanced_pubmed(corpus, target, start_year, end_date):
    """Bağımsız konu/yıl sayfalarını en fazla üç istekle topla; DB yalnız ana thread'de."""
    years = range(start_year, date.fromisoformat(end_date).year + 1)
    quota = max(25, target * 8 // 100 // len(years))
    jobs = deque()
    for topic, words in TOPICS.items():
        for year in years:
            end = min(f'{year}-12-31', end_date)
            query = f'SRC:MED HAS_ABSTRACT:Y LANG:eng FIRST_PDATE:[{year}-01-01 TO {end}] ({words}) NOT PUB_TYPE:"Retracted Publication"'
            start = f'{start_year}-01-01'
            job = hashlib.sha256(json.dumps(['pubmed', topic, query, start, end_date]).encode()).hexdigest()
            state = corpus.checkpoint(job)
            if not state['complete'] and state['seen'] < quota:
                jobs.append((job, topic, query, state))
    errors = []
    def fetch(query, cursor, size):
        return API().europepmc(query, cursor, size)
    with ThreadPoolExecutor(max_workers=3) as pool:
        pending = {}
        while (jobs or pending) and corpus.count() < target:
            while jobs and len(pending) < 3:
                job, topic, query, state = jobs.popleft()
                size = min(1000, quota - state['seen'], target - corpus.count())
                future = pool.submit(fetch, query, state['cursor'], size)
                pending[future] = (job, topic, query, state)
            completed, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in completed:
                job, topic, query, previous = pending.pop(future)
                try:
                    records, cursor, fetched = future.result()
                except (requests.RequestException, ValueError) as exc:
                    error = {'source': 'pubmed', 'topic': topic, 'error': type(exc).__name__ + ': ' + str(exc)[-400:]}
                    errors.append(error)
                    print(json.dumps({'error': error}), flush=True)
                    continue
                state = {'cursor': cursor, 'seen': previous['seen'] + fetched,
                         'complete': fetched == 0 or not cursor or cursor == previous['cursor'],
                         'source': 'pubmed', 'topic': topic, 'query': query,
                         'date_start': f'{start_year}-01-01', 'date_end': end_date,
                         'updated_at': datetime.now(timezone.utc).isoformat()}
                counts = corpus.save_page(job, state, records, topic, target)
                print(json.dumps({'source': 'pubmed', 'topic': topic, 'seen': state['seen'],
                                  'unique_total': corpus.count(), **counts}), flush=True)
                if not state['complete'] and state['seen'] < quota:
                    jobs.appendleft((job, topic, query, state))
        for future in pending:
            future.cancel()
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=int, default=50000)
    parser.add_argument('--arxiv-limit', type=int, default=1000)
    parser.add_argument('--start-year', type=int, default=2015)
    parser.add_argument('--end-date', default=date.today().isoformat())
    parser.add_argument('--sources', nargs='+', choices=['pubmed', 'arxiv', 'crossref'], default=['arxiv', 'crossref', 'pubmed'])
    parser.add_argument('--db', type=Path, default=BASE / 'veriler/corpus.sqlite3')
    parser.add_argument('--export-only', action='store_true')
    parser.add_argument('--topup-only', action='store_true', help='Konu kotalarını beklemeden genel PubMed sorgusuyla hedefi tamamla')
    args = parser.parse_args()
    if args.target < 1 or not 1900 <= args.start_year <= date.fromisoformat(args.end_date).year:
        parser.error('Geçerli hedef ve tarih aralığı gerekiyor')
    corpus, api = Corpus(args.db), API()
    start = f'{args.start_year}-01-01'
    errors = []
    try:
        if not args.export_only:
            # Önce küçük kaynak kotaları, sonra 10 tıp konusu; kalan hedefi PubMed ile tamamla.
            for source in ([] if args.topup_only else args.sources):
                if source == 'pubmed':
                    errors.extend(balanced_pubmed(corpus, args.target, args.start_year, args.end_date))
                    continue
                for topic, words in TOPICS.items():
                    if corpus.count() >= args.target:
                        break
                    if source == 'arxiv':
                        if topic != 'oncology':
                            continue
                        terms = ' OR '.join('all:' + term for term in ('healthcare', 'medical', 'clinical', 'disease', 'cancer'))
                        query = f'({terms}) AND submittedDate:[{start.replace("-", "")}0000 TO {args.end_date.replace("-", "")}2359]'
                        limit = args.arxiv_limit
                    elif source == 'crossref':
                        query = words.replace(' OR ', ' ')
                        limit = max(100, args.target // 100)
                    try:
                        run_job(corpus, api, source, 'health_preprints' if source == 'arxiv' else topic, query, limit, args.target, start, args.end_date)
                    except (requests.RequestException, ValueError, ET.ParseError, RuntimeError) as exc:
                        errors.append({'source': source, 'topic': topic, 'error': type(exc).__name__ + ': ' + str(exc)[-400:]})
                        print(json.dumps({'error': errors[-1]}), flush=True)
                        # Bir kaynak erişilemiyorsa aynı servisi on kez tekrar deneme.
                        break
            if corpus.count() < args.target and 'pubmed' in args.sources:
                query = f'SRC:MED HAS_ABSTRACT:Y LANG:eng FIRST_PDATE:[{start} TO {args.end_date}] NOT PUB_TYPE:"Retracted Publication" sort_date:y'
                run_job(corpus, api, 'pubmed', 'general_health', query, args.target * 3, args.target, start, args.end_date)
    except (requests.RequestException, ValueError, RuntimeError) as exc:
        errors.append({'source': 'collection', 'error': type(exc).__name__ + ': ' + str(exc)[-400:]})
        print(json.dumps({'error': errors[-1]}), flush=True)
    except KeyboardInterrupt:
        print('Durduruldu; tamamlanan sayfalar kaydedildi.', flush=True)
    finally:
        summary = corpus.export(args.db.parent)
        summary['errors'] = errors
        (args.db.parent / 'collection_run.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
        print(json.dumps(summary, ensure_ascii=False), flush=True)
        corpus.db.close()
    if errors:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
