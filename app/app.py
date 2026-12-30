"""harf-izi Streamlit arayüzü.

Akış: dikteyi dinlet → çocuğun yazdığını elle gir ya da defter fotoğrafından okut (öğretmen onaylar)
→ hata türleri ve yaşıtlarına göre risk değerlendirmesi.

Çalıştırma (önce veri üretip modeli eğitin):
    python scripts/generate_dataset.py
    python scripts/train_model.py
    streamlit run app/app.py
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from harf_izi.align import CORRECT, align  # noqa: E402
from harf_izi.error_ops import CONFOUNDER_TYPES, RISK_TYPES  # noqa: E402
from harf_izi.features import FEATURE_NAMES, FEATURE_TYPES, extract_features  # noqa: E402
from harf_izi.model import explain  # noqa: E402
from harf_izi.ocr import DEFAULT_MODEL, available_models, transcribe  # noqa: E402

MODEL_PATH = ROOT / "models" / "ana.joblib"
METRICS_PATH = ROOT / "reports" / "metrikler_ana.json"

TYPE_LABELS = {
    "harf_atlama": "Harf atlama",
    "harf_ekleme": "Harf ekleme",
    "yer_degistirme": "Harf sırası değişimi",
    "unlu_karismasi": "Ünlü karışması",
    "gorsel_karisma": "Görsel karışma (b–d, m–n)",
    "bitisik_ayri": "Bitişik / ayrı yazma",
    "unsuz_benzesmesi": "Ünsüz benzeşmesi (p–b, t–d, k–g)",
    "g_yumusak": "Ğ hatası",
    "aksan_kaybi": "Nokta / çengel kaybı",
    "yazim_kurali": "Yazım kuralı (de/da, kesme, büyük harf)",
    "diger_degistirme": "Diğer harf değişimi",
    "noktalama": "Noktalama",
}
FEATURE_LABELS = {f"oran_{t}": TYPE_LABELS[t].lower() for t in FEATURE_TYPES} | {
    "toplam_risk_orani": "toplam hata oranı",
    "toplam_yaniltici_orani": "disleksi dışı hatalar",
    "hatali_sozcuk_orani": "hatalı sözcük oranı",
}

# Demoda okutulan metinler (eğitim cümle havuzunda yok).
DIKTELER = {
    "Dikte 1 · 2. sınıf düzeyi": (2, "Babam bana büyük bir balon aldı. Bahçede dört ördek dolaşıyor. Küçük kardeşim dün dondurma yedi."),
    "Dikte 2 · 3. sınıf düzeyi": (3, "Öğretmenimiz tahtaya uzun bir cümle yazdı. Pencerenin önünde duran kedi birden uyandı. Pazar günü ailece pikniğe gideceğiz."),
    "Dikte 3 · 4. sınıf düzeyi": (4, "Bizim mahalledeki fırından taze ekmek aldım. Minik tavşan havucunu yaprakların arasına sakladı. Nehrin kenarında dün balık tuttuk."),
}
OWN_TEXT = "Kendi metnim"

CSS = """
<style>
.block-container {max-width: 840px; padding-top: 2rem;}
h1, h2, h3 {letter-spacing: -0.01em;}

/* Üst bant: lacivert defter kapağı, ince çizgilerle */
.hi-header {background: #1f3a5f; color: #fdf9ef; padding: 1.3rem 1.6rem 1.1rem 1.6rem;
            border-radius: 6px; margin-bottom: 1.2rem; position: relative; overflow: hidden;
            background-image: repeating-linear-gradient(0deg, rgba(255,255,255,.05) 0 1px, transparent 1px 22px);}
.hi-header::after {content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 5px;
                   background: linear-gradient(90deg, #e0a339 0 33%, #4f8a7b 33% 66%, #c0613a 66% 100%);}
p.hi-brand {font-family: Georgia, 'Times New Roman', serif !important; font-size: 2.3rem !important;
            line-height: 1.1 !important; margin: 0 !important; color: #fdf9ef !important;}
p.hi-sub {color: #c9d6e6 !important; margin: .25rem 0 0 0 !important;}

/* Yapışkan not */
.hi-note {background: #fff3c4; border: 1px solid #ecd78a; border-left: 4px solid #e0a339;
          padding: .6rem .95rem; color: #5a4a1c; font-size: .92rem; margin-bottom: 1.4rem; border-radius: 3px;}

/* Adım başlıkları: renkli numara */
.hi-step {font-family: Georgia, serif; font-size: 1.3rem; margin: 1.9rem 0 .5rem 0;
          border-bottom: 2px solid var(--c); padding-bottom: .35rem; display: flex; align-items: center;}
.hi-step span {background: var(--c); color: #fff; width: 1.7rem; height: 1.7rem; border-radius: 50%;
               display: inline-flex; align-items: center; justify-content: center; font-size: 1rem;
               margin-right: .6rem; font-family: system-ui, sans-serif;}

/* Yazılan metin: defter sayfası */
.hi-text, .hi-text * {line-height: 2.2rem !important;}
.hi-text {font-size: 1.25rem; font-family: Georgia, serif; color: #23344d;
          background-color: #fffdf6; border: 1px solid #e6dfd1; border-radius: 3px;
          padding: .55rem 1.1rem .55rem 2.6rem; position: relative;
          background-image: repeating-linear-gradient(180deg, transparent 0 calc(2.2rem - 1px), #c8d8ea calc(2.2rem - 1px) 2.2rem);
          background-position: 0 .55rem;}
.hi-text::before {content: ""; position: absolute; top: 0; bottom: 0; left: 1.7rem; width: 2px; background: #eaa0a0;}
.hi-err {border-bottom: 2px solid #c0613a; background: #fbe1d3; padding: 0 2px; border-radius: 2px;}
.hi-gap {color: #c0613a; font-weight: 700;}
.hi-ok  {border-bottom: 2px solid #5b86b0; background: #e1ecf7; padding: 0 2px; border-radius: 2px;}

/* Sonuç kartı */
.hi-result {border: 1px solid #ddd6c8; padding: 1rem 1.2rem; margin: .6rem 0 1.2rem 0; border-radius: 4px;}
.hi-result.flag {background: #fcefe7; border-left: 5px solid #c0613a;}
.hi-result.clear {background: #ecf4ee; border-left: 5px solid #4f8a7b;}
.hi-result .verdict {font-family: Georgia, serif; font-size: 1.25rem; margin-bottom: .35rem;}
.hi-result.flag .verdict {color: #8f3f1f;}
.hi-result.clear .verdict {color: #2f5f52;}
.hi-result .meta {color: #6b665c; font-size: .88rem; margin-top: .5rem;}
.hi-meter {position: relative; height: 12px; border-radius: 6px; margin: .8rem 0 .2rem 0;
           background: linear-gradient(90deg, #8cc0a5 0%, #e9cf7c 50%, #df8a63 100%);}
.hi-meter .tick {position: absolute; top: -4px; width: 2px; height: 20px; background: #1d1d1b;}
.hi-meter .dot {position: absolute; top: -5px; width: 22px; height: 22px; border-radius: 50%;
                background: #fff; border: 3px solid #1f3a5f; transform: translateX(-50%);}
.hi-meter-labels {display: flex; justify-content: space-between; font-size: .78rem; color: #7a7366;}

.hi-legend {color: #6b665c; font-size: .85rem; margin-top: .5rem;}
.hi-group {font-weight: 600; margin: .9rem 0 .3rem 0; display: flex; align-items: center;}
.hi-group i {width: 10px; height: 10px; border-radius: 50%; display: inline-block; margin-right: .45rem;}
table.hi-table {width: 100%; border-collapse: collapse; font-size: .95rem;}
table.hi-table td {padding: .3rem .4rem; border-bottom: 1px solid #ece6da;}
table.hi-table td.n {text-align: right; width: 3rem;}
table.hi-table td.n b {display: inline-block; min-width: 1.6rem; text-align: center; border-radius: 10px;
                       padding: 0 .4rem; color: #fff; font-variant-numeric: tabular-nums;}
table.hi-table.risk td.n b {background: #c0613a;}
table.hi-table.conf td.n b {background: #5b86b0;}
table.hi-table tr.zero td {color: #b3ab9c;}
table.hi-table tr.zero td.n b {background: transparent; color: #b3ab9c;}

/* Birincil düğme */
.stButton button[kind="primary"] {background: #c0613a; border-color: #c0613a;}
.stButton button[kind="primary"]:hover {background: #a8522f; border-color: #a8522f;}
</style>
"""

STEP_COLORS = {1: "#1f3a5f", 2: "#4f8a7b", 3: "#c0613a"}


@st.cache_resource
def load_bundle():
    return joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None


def step(n: int, title: str) -> None:
    st.markdown(f"<div class='hi-step' style='--c:{STEP_COLORS[n]}'><span>{n}</span>{title}</div>",
                unsafe_allow_html=True)


def speak_buttons(text: str) -> None:
    """Tarayıcının sesli okuma özelliği; metin çocuğa gösterilmeden dinletilir."""
    components.html(
        f"""
        <style>
          button {{font: 15px system-ui, sans-serif; padding: 7px 14px; margin-right: 6px;
                  background: #e6f0ec; border: 1px solid #a9c9bd; border-radius: 3px; color: #2f5f52;
                  cursor: pointer;}}
          button:hover {{background: #d5e7df;}}
          button.stop {{background: #fffdf8; border-color: #c9c0ae; color: #6b665c;}}
        </style>
        <button onclick='oku(0.75)'>Sesli oku</button>
        <button onclick='oku(0.55)'>Yavaş oku</button>
        <button class='stop' onclick='speechSynthesis.cancel()'>Durdur</button>
        <script>function oku(r){{speechSynthesis.cancel();
          const s=new SpeechSynthesisUtterance({json.dumps(text)});
          s.lang='tr-TR'; s.rate=r; speechSynthesis.speak(s);}}</script>""",
        height=48,
    )


def highlight(ops: list[dict]) -> str:
    parts = []
    for op in ops:
        if op["type"] == CORRECT:
            parts.append(html.escape(op["hyp"]))
            continue
        tip = html.escape(f"{TYPE_LABELS.get(op['type'], op['type'])}: «{op['ref']}» → «{op['hyp']}»")
        if not op["hyp"].strip():
            parts.append(f"<span class='hi-gap' title=\"{tip}\">‸</span>")
        else:
            cls = "hi-ok" if op["type"] in CONFOUNDER_TYPES or op["type"] == "noktalama" else "hi-err"
            parts.append(f"<span class='{cls}' title=\"{tip}\">{html.escape(op['hyp'])}</span>")
    return "".join(parts)


def count_table(errors: list[dict], types: tuple[str, ...], kind: str) -> str:
    counts = {t: 0 for t in types}
    for e in errors:
        if e["type"] in counts:
            counts[e["type"]] += 1
    rows = "".join(
        f"<tr class='{'zero' if c == 0 else ''}'><td>{TYPE_LABELS[t]}</td><td class='n'><b>{c}</b></td></tr>"
        for t, c in sorted(counts.items(), key=lambda kv: -kv[1])
    )
    return f"<table class='hi-table {kind}'>{rows}</table>"


def meter(risk: float, threshold: float) -> str:
    """Risk skoru çubuğu: renk geçişi, eşik çizgisi ve çocuğun konumu."""
    return (
        f"<div class='hi-meter'><div class='tick' style='left:{threshold * 100:.1f}%'></div>"
        f"<div class='dot' style='left:{risk * 100:.1f}%'></div></div>"
        f"<div class='hi-meter-labels'><span>düşük</span><span>eşik {threshold:.2f}</span><span>yüksek</span></div>"
    )


def written_input() -> str | None:
    """Çocuğun yazdığı metni döndürür; fotoğraf yolunda öğretmen onayı yoksa None."""
    source = st.radio("Giriş yöntemi", ["Elle yazarak", "Defter fotoğrafından"], horizontal=True,
                      label_visibility="collapsed")
    if source == "Elle yazarak":
        return st.text_area(
            "Çocuğun yazdığı metin", height=120,
            help="Harfi harfine girin: büyük/küçük harf, kesme işareti ve boşlukları değiştirmeyin.",
        )

    models = available_models()
    if DEFAULT_MODEL not in models:
        st.info(f"Fotoğraftan okuma için Ollama'da `{DEFAULT_MODEL}` modeli çalışıyor olmalı "
                "(`ollama pull gemma3:4b`). Fotoğraf bilgisayardan dışarı gönderilmez.")
        return None
    upload = st.file_uploader("Defter sayfasının fotoğrafı", type=["png", "jpg", "jpeg"])
    if upload is None:
        return None
    image = Image.open(upload)
    col_img, col_txt = st.columns([1, 1])
    col_img.image(image, width="stretch")
    key = f"ocr_{upload.file_id}"
    if key not in st.session_state:
        with st.spinner("Fotoğraf okunuyor…"):
            st.session_state[key] = transcribe(image)
    text = col_txt.text_area(
        "Okunan metin — fotoğrafla karşılaştırıp çocuğun yazdığı gibi düzeltin", st.session_state[key], height=220,
    )
    confirmed = col_txt.checkbox("Metni fotoğrafla karşılaştırdım, çocuğun yazdığıyla aynı.")
    if not confirmed:
        st.caption("Okuma modeli çocuğun hatalarını farkında olmadan düzeltebilir ya da yeni hata ekleyebilir; "
                   "bu yüzden analizden önce onay gerekir.")
        return None
    return text


def show_result(reference: str, written: str, grade: int, model, threshold: float) -> None:
    feats, errors = extract_features(reference, written)
    X = pd.DataFrame([feats | {"grade": grade}], columns=FEATURE_NAMES + ["grade"])
    risk = float(model.predict_proba(X)[0, 1])
    flagged = risk >= threshold

    verdict = "Uzman değerlendirmesine yönlendirme önerilir" if flagged else "Belirgin bir risk örüntüsü görülmedi"
    drivers = explain(model, X)
    why = ("Yaşıtlarına göre belirgin olan: " + ", ".join(FEATURE_LABELS[n] for n, _ in drivers) + ".") if drivers else ""
    st.markdown(
        f"<div class='hi-result {'flag' if flagged else 'clear'}'>"
        f"<div class='verdict'>{verdict}</div>"
        f"<div>{html.escape(why)}</div>"
        f"{meter(risk, threshold)}"
        f"<div class='meta'>Risk skoru {risk:.2f} · yönlendirme eşiği {threshold:.2f} · {grade}. sınıf normlarına göre</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    st.markdown("**Yazılan metin üzerinde farklar**")
    st.markdown(f"<div class='hi-text'>{highlight(align(reference, written))}</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='hi-legend'><span class='hi-err'>turuncu</span> disleksiyle ilişkili olabilecek hata · "
        "<span class='hi-ok'>mavi</span> disleksi dışı hata (yazım kuralı, nokta/çengel, ünsüz benzeşmesi) · "
        "<span class='hi-gap'>‸</span> eksik harf ya da boşluk · ayrıntı için üzerine gelin</div>",
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)
    left.markdown("<div class='hi-group'><i style='background:#c0613a'></i>Disleksiyle ilişkili olabilecek</div>"
                  + count_table(errors, RISK_TYPES + ("diger_degistirme",), "risk"), unsafe_allow_html=True)
    right.markdown("<div class='hi-group'><i style='background:#5b86b0'></i>Disleksi dışı kaynaklar</div>"
                   + count_table(errors, CONFOUNDER_TYPES, "conf"), unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(page_title="harf-izi", layout="centered")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown("<div class='hi-header'><p class='hi-brand'>harf-izi</p>"
                "<p class='hi-sub'>Dikte temelli okuma-yazma güçlüğü taraması · öğretmen aracı</p></div>",
                unsafe_allow_html=True)
    st.markdown(
        "<div class='hi-note'>Bu araç <b>tanı koymaz</b>. Yazım hatalarının örüntüsüne bakarak bir çocuğun "
        "uzman değerlendirmesine (ör. RAM) yönlendirilip yönlendirilmeyeceğine karar vermeye yardımcı olur. "
        "Model şu an yalnızca sentetik veriyle eğitilmiş bir prototiptir.</div>",
        unsafe_allow_html=True,
    )

    bundle = load_bundle()
    if bundle is None:
        st.error("Model bulunamadı. Önce şu komutları çalıştırın:")
        st.code("python scripts/generate_dataset.py\npython scripts/train_model.py", language="bash")
        return
    primary = bundle["models"][bundle["primary"]]

    step(1, "Dikte")
    c1, c2 = st.columns([2, 1])
    choice = c1.selectbox("Metin", list(DIKTELER) + [OWN_TEXT])
    if choice == OWN_TEXT:
        reference, default_grade = st.text_area("Çocuğa okunacak metin", height=100), 3
    else:
        default_grade, reference = DIKTELER[choice]
    grade = c2.selectbox("Çocuğun sınıfı", [2, 3, 4], index=[2, 3, 4].index(default_grade),
                         format_func=lambda g: f"{g}. sınıf")
    if reference.strip():
        speak_buttons(reference)
        with st.expander("Metni göster (çocuğa göstermeyin)"):
            st.write(reference)

    step(2, "Çocuğun yazdığı")
    written = written_input()

    step(3, "Değerlendirme")
    if st.button("Değerlendir", type="primary"):
        if not reference.strip():
            st.warning("Önce dikte metnini girin.")
        elif written is None or not written.strip():
            st.warning("Çocuğun yazdığı metni girin ya da fotoğraftan okunan metni onaylayın.")
        elif len(written.strip()) < len(reference.strip()) * 0.5:
            st.warning("Yazılan metin referansın yarısından kısa. Diktenin tamamını girin.")
        else:
            show_result(reference, written, grade, primary["model"], primary["threshold"])

    with st.expander("Yöntem ve sınırlılıklar"):
        st.markdown(
            "- Yazılan metin referansla karakter düzeyinde hizalanır (Damerau-Levenshtein) ve her fark bir hata "
            "türüne ayrılır.\n"
            "- Hata oranları, aynı sınıftaki tipik çocukların dağılımına göre standartlaştırılır.\n"
            "- Lojistik regresyon bir risk skoru üretir; eşik, sentetik doğrulama setinde riskli çocukların en az "
            "%90'ını yakalayacak şekilde seçilmiştir. Bu yüzden yanlış alarm oranı yüksektir.\n"
            "- Defter fotoğrafları yerel bir modelle (Gemma 3, Ollama) okunur; fotoğraf bilgisayardan çıkmaz."
        )
        if METRICS_PATH.exists():
            m = json.loads(METRICS_PATH.read_text(encoding="utf-8"))[bundle["primary"]]
            rows = [{"Set": s, "Duyarlılık": v["duyarlilik"], "Özgüllük": v["ozgulluk"], "PPV": v["ppv"],
                     "ROC-AUC": v["roc_auc"]} for s, v in m.items()]
            st.caption("Sentetik veri sonuçları — gerçek çocuklardaki başarıyı göstermez.")
            st.dataframe(pd.DataFrame(rows).round(3), hide_index=True)


if __name__ == "__main__":
    main()
