"""harf-izi Streamlit arayüzü: dikteyi dinlet, yazılanı gir, risk skorunu ve hata türlerini gör.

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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from harf_izi.align import CORRECT, align  # noqa: E402
from harf_izi.features import FEATURE_NAMES, FEATURE_TYPES, extract_features  # noqa: E402
from harf_izi.model import explain  # noqa: E402

MODEL_PATH = ROOT / "models" / "ana.joblib"
METRICS_PATH = ROOT / "reports" / "metrikler_ana.json"

TYPE_LABELS = {
    "harf_atlama": "Harf atlama",
    "harf_ekleme": "Harf ekleme",
    "yer_degistirme": "Harf sırası değişimi",
    "unlu_karismasi": "Ünlü karışması",
    "gorsel_karisma": "Görsel karışma (b-d, m-n)",
    "bitisik_ayri": "Bitişik/ayrı yazma",
    "unsuz_benzesmesi": "Ünsüz benzeşmesi (p-b, t-d, k-g)",
    "g_yumusak": "Ğ hatası",
    "aksan_kaybi": "Nokta/çengel kaybı (ç, ş, ı, ö, ü)",
    "yazim_kurali": "Yazım kuralı (de/da, kesme, büyük harf)",
    "diger_degistirme": "Diğer harf hatası",
    "noktalama": "Noktalama",
}
FEATURE_LABELS = {f"oran_{t}": TYPE_LABELS[t] for t in FEATURE_TYPES} | {
    "toplam_risk_orani": "Toplam risk hatası oranı",
    "toplam_yaniltici_orani": "Disleksi dışı hata oranı",
    "hatali_sozcuk_orani": "Hatalı sözcük oranı",
}

# Demoda okutulan metinler (eğitim cümle havuzunda yok).
DIKTELER = {
    "Dikte 1 (2. sınıf)": (2, "Babam bana büyük bir balon aldı. Bahçede dört ördek dolaşıyor. Küçük kardeşim dün dondurma yedi."),
    "Dikte 2 (3. sınıf)": (3, "Öğretmenimiz tahtaya uzun bir cümle yazdı. Pencerenin önünde duran kedi birden uyandı. Pazar günü ailece pikniğe gideceğiz."),
    "Dikte 3 (4. sınıf)": (4, "Bizim mahalledeki fırından taze ekmek aldım. Minik tavşan havucunu yaprakların arasına sakladı. Nehrin kenarında dün balık tuttuk."),
}


@st.cache_resource
def load_bundle():
    return joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None


def speak_button(text: str) -> None:
    """Tarayıcının sesli okuma özelliği: metin ekranda görünmeden dinletilir."""
    components.html(
        f"""<button onclick='oku()' style='font-size:18px;padding:8px 16px'>🔊 Metni Oku</button>
        <script>function oku(){{speechSynthesis.cancel();
        const s=new SpeechSynthesisUtterance({json.dumps(text)});
        s.lang='tr-TR'; s.rate=0.7; speechSynthesis.speak(s);}}</script>""",
        height=60,
    )


def highlight(ops: list[dict]) -> str:
    parts = []
    for op in ops:
        if op["type"] == CORRECT:
            parts.append(html.escape(op["hyp"]))
            continue
        shown = op["hyp"] if op["hyp"].strip() else "␣"
        tip = f"{TYPE_LABELS.get(op['type'], op['type'])}: '{op['ref']}' → '{op['hyp']}'"
        parts.append(
            f"<span style='background:#ff6b6b;color:black;border-radius:3px' title=\"{html.escape(tip)}\">"
            f"{html.escape(shown)}</span>"
        )
    return "".join(parts)


def main() -> None:
    st.set_page_config(page_title="harf-izi · Disleksi Risk Taraması", page_icon="✏️")
    st.title("✏️ harf-izi · Disleksi Risk Taraması")
    st.warning(
        "Bu bir **tanı aracı değildir**. Sentetik veriyle eğitilmiş bir prototiptir; "
        "amaç uzman değerlendirmesine yönlendirilmesi gereken çocukları belirlemeye yardımcı olmaktır."
    )

    bundle = load_bundle()
    if bundle is None:
        st.error("Model bulunamadı. Önce şu komutları çalıştırın:")
        st.code("python scripts/generate_dataset.py\npython scripts/train_model.py", language="bash")
        return
    primary = bundle["models"][bundle["primary"]]
    model, threshold = primary["model"], primary["threshold"]

    choice = st.selectbox("Dikte metni", list(DIKTELER) + ["Kendi metnim"])
    if choice == "Kendi metnim":
        reference = st.text_area("Referans metin (çocuğa okunacak)", height=100)
        default_grade = 3
    else:
        default_grade, reference = DIKTELER[choice]
    grade = st.selectbox("Çocuğun sınıfı", [2, 3, 4], index=[2, 3, 4].index(default_grade))

    if reference.strip():
        speak_button(reference)
        with st.expander("Referans metni göster (çocuk görmesin)"):
            st.write(reference)

    written = st.text_area(
        "Çocuğun yazdığı metin (harfi harfine, düzeltmeden girin)", height=120,
        help="Büyük/küçük harf, kesme işareti ve boşlukları çocuğun yazdığı gibi bırakın.",
    )
    if st.button("Analiz Et", type="primary"):
        if not reference.strip():
            st.error("Referans metni girin.")
            return
        if len(written.strip()) < len(reference.strip()) * 0.5:
            st.error("Metin çok kısa. Diktenin tamamını girin.")
            return

        feats, errors = extract_features(reference, written)
        X = pd.DataFrame([feats | {"grade": grade}], columns=FEATURE_NAMES + ["grade"])
        risk = float(model.predict_proba(X)[0, 1])

        st.subheader(f"Risk skoru: %{risk * 100:.0f}")
        st.progress(risk)
        st.caption(f"Yönlendirme eşiği: %{threshold * 100:.0f} (doğrulama setinde duyarlılık ≥ %90 olacak şekilde seçildi)")
        if risk >= threshold:
            st.error("Uzman değerlendirmesine (ör. RAM) yönlendirilmesi önerilir.")
        else:
            st.success("Belirgin bir risk örüntüsü görülmedi.")

        st.markdown("**Yazım üzerinde hatalar** (␣: eksik harf ya da boşluk; üzerine gelince türü görünür)")
        st.markdown(f"<p style='font-size:20px'>{highlight(align(reference, written))}</p>", unsafe_allow_html=True)

        counts = pd.Series({TYPE_LABELS[t]: 0 for t in FEATURE_TYPES})
        for e in errors:
            counts[TYPE_LABELS[e["type"]]] += 1
        st.markdown("**Hata türleri**")
        st.bar_chart(counts[counts > 0] if counts.sum() else counts, horizontal=True)

        top = explain(model, X)
        if top:
            st.markdown("**Skoru en çok yükselten etkenler** (yaşıtlarına göre): " + ", ".join(FEATURE_LABELS[n] for n, _ in top))

    with st.expander("Model performansı (yalnızca sentetik veride)"):
        if METRICS_PATH.exists():
            metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
            rows = [
                {"Model": m, "Set": s, "Duyarlılık": v["duyarlilik"], "Özgüllük": v["ozgulluk"],
                 "PPV": v["ppv"], "F1": v["f1"], "ROC-AUC": v["roc_auc"]}
                for m, sets in metrics.items() for s, v in sets.items()
            ]
            st.dataframe(pd.DataFrame(rows).round(3), hide_index=True)
        st.caption("Bu değerler gerçek çocuklardaki başarıyı göstermez.")


if __name__ == "__main__":
    main()
