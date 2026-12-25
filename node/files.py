import hashlib
import json

CHUNK_SIZE = 64 * 1024


def split_chunks(data, size=CHUNK_SIZE):
    if size <= 0:
        raise ValueError("Размер чанка должен быть положительным")
    return [data[i:i + size] for i in range(0, len(data), size)]


def get_cid(data):
    return hashlib.sha256(data).hexdigest()


def make_manifest(chunk_ids):
    return json.dumps({"chunks": chunk_ids}, separators=(",", ":")).encode()


def assemble_file(manifest, read_block):
    return b"".join(read_block(cid) for cid in json.loads(manifest)["chunks"])
