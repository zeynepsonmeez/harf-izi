"""Defter fotoğrafından metin okuma: ön işleme + yerel görsel dil modeli (Ollama üzerinden Gemma 3).

Fotoğraf bilgisayardan dışarı çıkmaz. Dil modelleri çocuğun hatalarını kendiliğinden
"düzeltmeye" eğilimlidir (ör. "dalon" -> "balon"); bu yüzden okunan metin her zaman
öğretmene gösterilip onaylatılmalı, analiz onaylanan metin üzerinden yapılmalıdır.
"""

from __future__ import annotations

import base64
import io
import json
import urllib.error
import urllib.request

from PIL import Image, ImageOps

OLLAMA_HOST = "http://localhost:11434"
DEFAULT_MODEL = "gemma3:4b"
MAX_SIDE = 1600

PROMPT = (
    "Bu fotoğrafta bir ilkokul öğrencisinin el yazısıyla yazdığı Türkçe bir dikte metni var. "
    "Metni HARFİ HARFİNE aktar. Yazım hatalarını, eksik veya fazla harfleri, ters yazılmış harfleri, "
    "büyük/küçük harfleri, kesme işaretlerini ve boşlukları KESİNLİKLE DÜZELTME; çocuk nasıl yazdıysa "
    "öyle bırak. Sözcükleri tamamlama, anlamlı hale getirme. Yalnızca metni yaz, açıklama ekleme."
)


def preprocess(image: Image.Image) -> Image.Image:
    """Yönü düzeltir, griye çevirir, kontrastı artırır ve boyutu sınırlar."""
    image = ImageOps.exif_transpose(image)
    gray = ImageOps.autocontrast(image.convert("L"), cutoff=1)
    gray.thumbnail((MAX_SIDE, MAX_SIDE))
    return gray


def _to_png_b64(image: Image.Image) -> str:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _request(path: str, payload: dict | None = None, timeout: float = 10) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        OLLAMA_HOST + path, data=data, headers={"Content-Type": "application/json"} if data else {}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def available_models() -> list[str]:
    """Ollama'da yüklü modeller; Ollama çalışmıyorsa boş liste."""
    try:
        return [m["name"] for m in _request("/api/tags").get("models", [])]
    except (urllib.error.URLError, OSError, ValueError):
        return []


def transcribe(image: Image.Image, model: str = DEFAULT_MODEL, timeout: float = 300) -> str:
    """Fotoğraftaki el yazısını metne çevirir (ön işleme dahil)."""
    payload = {
        "model": model,
        "prompt": PROMPT,
        "images": [_to_png_b64(preprocess(image))],
        "stream": False,
        "options": {"temperature": 0},
    }
    text = _request("/api/generate", payload, timeout=timeout)["response"].strip()
    # Model bazen metni tırnak ya da kod bloğu içine alıyor.
    text = text.strip("`").strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'“”":
        text = text[1:-1].strip()
    return " ".join(text.split())
