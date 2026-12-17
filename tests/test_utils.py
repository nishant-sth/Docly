import pytest

from src.utils import chunk_text, clean_text


def test_clean_text_joins_words_broken_across_lines():
    assert clean_text("exam-\nple text") == "example text"


def test_clean_text_collapses_whitespace():
    assert clean_text("a   b \n c") == "a b c"


def test_chunk_text_returns_no_chunks_for_blank_input():
    assert chunk_text("   \n  ") == []


def test_chunk_text_short_text_stays_in_one_chunk():
    assert chunk_text("one two three", chunk_size=300, overlap=100) == ["one two three"]


def test_chunk_text_neighbours_overlap():
    words = [f"w{i}" for i in range(700)]
    chunks = chunk_text(" ".join(words), chunk_size=300, overlap=100)

    assert len(chunks) == 3
    assert chunks[0].split()[0] == "w0"
    assert chunks[1].split()[0] == "w200"  # 100-word overlap with chunk 1
    assert chunks[1].split()[-1] == "w499"
    assert chunks[2].split()[-1] == "w699"  # nothing is lost at the end


def test_chunk_text_rejects_overlap_not_smaller_than_chunk():
    with pytest.raises(ValueError):
        chunk_text("a b c", chunk_size=10, overlap=10)
