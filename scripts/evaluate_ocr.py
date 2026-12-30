"""Okuma modülünü sentetik defter görüntüleriyle değerlendirir.

Test setindeki "yazılan" metinler el yazısı fontuyla çizgili kâğıda basılır, Gemma ile okunur ve
şunlar ölçülür:
  - CER: okunan metin ile çocuğun gerçekten yazdığı metin arasındaki karakter hata oranı
  - Korunan çocuk hatası: çocuğun hatalarından kaçı okunan metinde de var (düzeltilmemiş)
  - Eklenen sahte hata: çocukta olmayıp okuma yüzünden ortaya çıkan hatalar

Kullanım: python scripts/evaluate_ocr.py [--n 20] [--model gemma3:4b]
Not: Ollama çalışıyor olmalı. Görüntü başına ~15-30 sn sürer.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from harf_izi.align import edit_distance, extract_errors  # noqa: E402
from harf_izi.handwriting import available_fonts, render_notebook  # noqa: E402
from harf_izi.model import load_jsonl  # noqa: E402
from harf_izi.ocr import DEFAULT_MODEL, available_models, transcribe  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def error_counts(ref: str, hyp: str) -> Counter:
    return Counter(e["type"] for e in extract_errors(ref, hyp) if e["type"] != "noktalama")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "generated" / "test.jsonl")
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--save-images", type=Path, help="üretilen görüntüleri bu klasöre kaydet")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if args.model not in available_models():
        sys.exit(f"Ollama'da '{args.model}' bulunamadı. `ollama list` ile kontrol edin.")
    fonts = available_fonts()
    if not fonts:
        sys.exit("El yazısı fontu bulunamadı (Windows: Ink Free, Segoe Print, Comic Sans).")

    rng = random.Random(0)
    rows = rng.sample(load_jsonl(args.data), args.n)
    if args.save_images:
        args.save_images.mkdir(parents=True, exist_ok=True)

    char_err = chars = kept = child = spurious = 0
    per_font: dict[str, list[float]] = {}
    examples = []
    for k, r in enumerate(rows):
        font = fonts[k % len(fonts)]
        img = render_notebook(r["written"], font, rng)
        if args.save_images:
            img.save(args.save_images / f"{r['id']}.png")
        t = time.time()
        ocr = transcribe(img, model=args.model)
        dist = edit_distance(r["written"], ocr)
        char_err += dist
        chars += len(r["written"])
        per_font.setdefault(font.stem, []).append(dist / len(r["written"]))

        true_e, ocr_e = error_counts(r["reference"], r["written"]), error_counts(r["reference"], ocr)
        kept += sum((true_e & ocr_e).values())
        child += sum(true_e.values())
        spurious += sum((ocr_e - true_e).values())
        if len(examples) < 5:
            examples.append((r["written"], ocr))
        print(f"[{k + 1}/{args.n}] {font.stem:<8} CER={dist / len(r['written']):.3f}  {time.time() - t:.0f} sn")

    lines = [
        "# Okuma modülü değerlendirmesi (sentetik defter görüntüleri)",
        "",
        f"Model: `{args.model}`, {args.n} görüntü, fontlar: {', '.join(f.stem for f in fonts)}.",
        "",
        "> ⚠️ Bilgisayar fontuyla basılmış metin gerçek çocuk el yazısından çok daha kolay okunur; "
        "bu sonuçlar bir üst sınırdır.",
        "",
        "| Ölçüt | Değer |",
        "|---|---|",
        f"| Karakter hata oranı (CER) | {char_err / chars:.3f} |",
        f"| Korunan çocuk hatası (düzeltilmeden okunan) | {kept}/{child} ({kept / max(child, 1):.1%}) |",
        f"| Okuma kaynaklı sahte hata (dikte başına) | {spurious / args.n:.2f} |",
        "",
        "| Font | Ortalama CER |",
        "|---|---|",
        *[f"| {name} | {sum(v) / len(v):.3f} |" for name, v in per_font.items()],
        "",
        "## Örnekler",
        "",
        *[f"- **Yazılan:** {w}\n  **Okunan:** {o}" for w, o in examples],
    ]
    out = ROOT / "reports" / "ocr_degerlendirme.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
