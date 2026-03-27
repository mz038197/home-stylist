from pathlib import Path

from app.services.style_classifier import StyleClassifier


def _taxonomy_path() -> Path:
    return Path(__file__).resolve().parents[3] / "config" / "taxonomy.yaml"


def test_classify_mediterranean_phrase() -> None:
    classifier = StyleClassifier(_taxonomy_path())

    style = classifier.classify("淡淡的藍搭配皎潔的白")

    assert style == "地中海"


def test_classify_fallback_to_default_style() -> None:
    classifier = StyleClassifier(_taxonomy_path())

    style = classifier.classify("我喜歡有活力又帶一點科技感")

    assert style == "現代簡約"
