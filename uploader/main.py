import os
from io import BytesIO
from random import randint

import httpx
from fastapi import FastAPI, HTTPException
from PIL import Image, ImageDraw

app = FastAPI(title="Генератор изображений")


@app.post("/generate", summary="Нарисовать картинку и загрузить на первую ноду")
def generate() -> dict[str, str]:
    picture = Image.new("RGB", (240, 160), "white")
    draw = ImageDraw.Draw(picture)
    for _ in range(20):
        x, y = randint(0, 210), randint(0, 130)
        color = tuple(randint(0, 255) for _ in range(3))
        draw.ellipse((x, y, x + 30, y + 30), fill=color)
    buffer = BytesIO()
    picture.save(buffer, format="PNG")
    try:
        with httpx.Client(timeout=90, trust_env=False) as client:
            reply = client.put(os.environ["NODE_URL"] + "/files",
                               files={"file": ("circles.png", buffer.getvalue(), "image/png")})
            reply.raise_for_status()
            return reply.json()
    except httpx.HTTPError as error:
        raise HTTPException(502, "Нода не подтвердила загрузку картинки") from error
