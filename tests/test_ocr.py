import random

import pytest
from PIL import Image

from harf_izi.handwriting import available_fonts, render_notebook
from harf_izi.ocr import MAX_SIDE, preprocess


def test_preprocess_limits_size_and_grayscale():
    img = preprocess(Image.new("RGB", (4000, 3000), (200, 180, 160)))
    assert img.mode == "L"
    assert max(img.size) <= MAX_SIDE


@pytest.mark.skipif(not available_fonts(), reason="el yazısı fontu yok")
def test_render_notebook_produces_image():
    img = render_notebook("Dedem bahçede domates topladı. " * 6, available_fonts()[0], random.Random(0))
    assert img.size[0] >= 1400 and img.size[1] > 200
