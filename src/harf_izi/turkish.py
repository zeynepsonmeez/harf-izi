"""Türkçe alfabe, büyük/küçük harf dönüşümü ve hata üretiminde kullanılan harf grupları."""

from __future__ import annotations

ALPHABET = "abcçdefgğhıijklmnoöprsştuüvyz"
VOWELS = frozenset("aeıioöuü")

# Yalnızca nokta/çengel farkı olan çiftler. Bunlar `aksan_kaybi` kategorisine aittir;
# ünlü karışması üretilirken ünlünün nokta/çengel eşi aday olarak kullanılmaz.
DIACRITIC_LOSS = {"ç": "c", "ş": "s", "ğ": "g", "ı": "i", "i": "ı", "ö": "o", "ü": "u"}
DIACRITIC_PARTNER = {"ı": "i", "i": "ı", "o": "ö", "ö": "o", "u": "ü", "ü": "u"}

# Görsel olarak birbirine benzeyen harfler (ayna/ters çevirme).
VISUAL_CONFUSIONS = {"b": "d", "d": "b", "m": "n", "n": "m"}

# Ötümlü/ötümsüz ünsüz çiftleri. Konuşma dili ve ağız etkisiyle de görülür (yanıltıcı kaynak).
# ç-c çifti burada yok, çünkü aksan_kaybi ile çakışır.
VOICING_PAIRS = {"p": "b", "b": "p", "t": "d", "d": "t", "k": "g", "g": "k"}

# Ayrı yazılması gereken bağlaç ve soru ekleri (yazım kuralı hatası olarak bitişik yazılır).
SEPARATE_WORDS = frozenset({"de", "da", "ki", "mi", "mı", "mu", "mü"})

SENTENCE_END = ".!?"


def tr_lower(text: str) -> str:
    return text.replace("I", "ı").replace("İ", "i").lower()


def tr_upper(text: str) -> str:
    return text.replace("i", "İ").replace("ı", "I").upper()


def is_letter(ch: str) -> bool:
    return len(ch) == 1 and tr_lower(ch) in ALPHABET


def is_upper(ch: str) -> bool:
    return is_letter(ch) and ch != tr_lower(ch)


def match_case(source: str, new: str) -> str:
    """`new` harfini `source` harfinin büyük/küçük durumuna getirir."""
    return tr_upper(new) if is_upper(source) else tr_lower(new)


def vowel_candidates(vowel: str) -> list[str]:
    """Bir ünlünün karışabileceği diğer ünlüler (nokta/çengel eşi hariç)."""
    v = tr_lower(vowel)
    excluded = {v, DIACRITIC_PARTNER.get(v)}
    return [c for c in ALPHABET if c in VOWELS and c not in excluded]
