from contextlib import asynccontextmanager

import httpx
from fastapi import Body, FastAPI, HTTPException, Request, Response, UploadFile

from . import storage
from .files import assemble_file, get_cid
from .peers import get_peers


@asynccontextmanager
async def lifespan(app):
    storage.create_tables()
    yield


app = FastAPI(title="Узел мини-IPFS", lifespan=lifespan)


class FileResponse(Response):
    media_type = "application/octet-stream"


@app.get("/peers", summary="Соседи в сети Docker")
def peers() -> dict[str, list[str]]:
    return {"peers": get_peers()}


@app.put("/replicas", summary="Принять копию файла от соседней ноды")
def receive_copy(data: bytes = Body(default=b"", media_type="application/octet-stream")) -> dict[str, str]:
    # Пустой файл тоже можно передать соседу.
    return {"cid": storage.save_file(data)}


@app.put("/files", summary="Сохранить файл и передать копию соседям")
def upload(file: UploadFile) -> dict[str, str]:
    data = file.file.read()
    cid = storage.save_file(data)
    copied = False
    with httpx.Client(timeout=30, trust_env=False) as client:
        for peer in get_peers():
            try:
                reply = client.put(
                    peer + "/replicas",
                    content=data,
                    headers={"Content-Type": "application/octet-stream"},
                )
                if reply.is_success and reply.json().get("cid") == cid:
                    copied = True
            except (httpx.HTTPError, ValueError):
                continue
    if not copied:
        raise HTTPException(503, "Файл сохранён локально, но ни одна нода не подтвердила копию")
    return {"cid": cid}


def read_part(kind, cid, client, peers):
    data = storage.read_part(kind, cid)
    if data is not None:
        return data

    unavailable = False
    for peer in peers:
        try:
            # Сосед проверяет только свою базу, чтобы запрос не пошёл по кругу.
            reply = client.get(f"{peer}/{kind}/{cid}", headers={"X-Local-Only": "1"})
            if reply.status_code == 404:
                continue
            reply.raise_for_status()
        except httpx.HTTPError:
            unavailable = True
            continue
        if get_cid(reply.content) != cid:
            unavailable = True
            continue
        storage.save_part(kind, cid, reply.content)
        return reply.content

    if unavailable:
        raise HTTPException(503, "Не удалось получить данные от соседа")
    raise HTTPException(404, "Данные не найдены")


@app.get("/manifests/{cid}", summary="Получить локальный JSON-манифест", response_model=dict[str, list[str]])
def manifest(cid: str):
    data = storage.read_part("manifests", cid)
    if data is None:
        raise HTTPException(404, "Манифест не найден на этой ноде")
    return Response(data, media_type="application/json")


@app.get("/blocks/{cid}", summary="Получить блок по его CID", response_class=FileResponse)
def block(cid: str, request: Request):
    peers = [] if request.headers.get("X-Local-Only") == "1" else get_peers()
    with httpx.Client(timeout=10, trust_env=False) as client:
        return FileResponse(read_part("blocks", cid, client, peers))


@app.get("/files/{cid}", summary="Собрать и скачать файл", response_class=FileResponse)
def download(cid: str):
    peers = get_peers()
    with httpx.Client(timeout=10, trust_env=False) as client:
        manifest = read_part("manifests", cid, client, peers)

        def read_block(block_id):
            return read_part("blocks", block_id, client, peers)

        data = assemble_file(manifest, read_block)
    return FileResponse(data, headers={"Content-Disposition": "attachment"})
