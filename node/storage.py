import os

import psycopg

from .files import get_cid, make_manifest, split_chunks


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"])


def create_tables():
    with connect() as db:
        db.execute("CREATE TABLE IF NOT EXISTS blocks (cid TEXT PRIMARY KEY, data BYTEA NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS manifests (cid TEXT PRIMARY KEY, data BYTEA NOT NULL)")


def save_file(data):
    chunk_ids = []
    with connect() as db:
        for chunk in split_chunks(data):
            cid = get_cid(chunk)
            chunk_ids.append(cid)
            db.execute("INSERT INTO blocks VALUES (%s, %s) ON CONFLICT DO NOTHING", (cid, chunk))
        manifest = make_manifest(chunk_ids)
        cid = get_cid(manifest)
        db.execute("INSERT INTO manifests VALUES (%s, %s) ON CONFLICT DO NOTHING", (cid, manifest))
    return cid


def read_part(kind, cid):
    query = {
        "blocks": "SELECT data FROM blocks WHERE cid = %s",
        "manifests": "SELECT data FROM manifests WHERE cid = %s",
    }
    with connect() as db:
        row = db.execute(query[kind], (cid,)).fetchone()
    return row[0] if row else None


def save_part(kind, cid, data):
    query = {
        "blocks": "INSERT INTO blocks VALUES (%s, %s) ON CONFLICT DO NOTHING",
        "manifests": "INSERT INTO manifests VALUES (%s, %s) ON CONFLICT DO NOTHING",
    }
    with connect() as db:
        db.execute(query[kind], (cid, data))
