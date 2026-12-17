from src.utils import clean_text, sha256_bytes


def test_clean_text_joins_words_broken_across_lines():
    assert clean_text("exam-\nple text") == "example text"


def test_clean_text_collapses_whitespace():
    assert clean_text("a   b \n c") == "a b c"


def test_sha256_bytes_is_stable_and_content_specific():
    assert sha256_bytes(b"same bytes") == sha256_bytes(b"same bytes")
    assert sha256_bytes(b"same bytes") != sha256_bytes(b"other bytes")
