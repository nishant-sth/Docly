import re

import pytest

from src.chunking import chunk_pages


class WordTokenizer:
    """Stand-in for the model tokenizer: one token per whitespace-separated word."""

    def __call__(self, text, return_offsets_mapping=True, add_special_tokens=False):
        offsets = [(match.start(), match.end()) for match in re.finditer(r"\S+", text)]
        return {"input_ids": list(range(len(offsets))), "offset_mapping": offsets}


tokenizer = WordTokenizer()


def test_no_pages_means_no_chunks():
    assert chunk_pages([], tokenizer) == []
    assert chunk_pages(["   ", "\n"], tokenizer) == []


def test_short_page_stays_in_one_chunk():
    chunks = chunk_pages(["one two three"], tokenizer, chunk_size=256, overlap=32)

    assert [(chunk.text, chunk.page) for chunk in chunks] == [("one two three", 1)]


def test_neighbouring_chunks_overlap_and_nothing_is_lost():
    words = [f"w{i}" for i in range(700)]
    chunks = chunk_pages([" ".join(words)], tokenizer, chunk_size=300, overlap=100)

    assert len(chunks) == 3
    assert chunks[0].text.split()[0] == "w0"
    assert chunks[1].text.split()[0] == "w200"  # 100-token overlap with chunk 1
    assert chunks[1].text.split()[-1] == "w499"
    assert chunks[2].text.split()[-1] == "w699"


def test_each_chunk_knows_the_page_it_starts_on():
    page_one = " ".join(f"a{i}" for i in range(120))
    page_two = " ".join(f"b{i}" for i in range(120))

    chunks = chunk_pages([page_one, page_two], tokenizer, chunk_size=100, overlap=50)

    assert [chunk.page for chunk in chunks] == [1, 1, 1, 2]
    assert chunks[3].text.split()[0] == "b30"  # window 4 starts 30 tokens into page 2


def test_empty_pages_are_skipped_without_shifting_page_numbers():
    chunks = chunk_pages(["first page", "", "third page"], tokenizer, chunk_size=256, overlap=32)

    assert [(chunk.text, chunk.page) for chunk in chunks] == [
        ("first page\n\nthird page", 1)
    ]

    chunks = chunk_pages(["first page", "", "third page"], tokenizer, chunk_size=2, overlap=1)

    assert chunks[-1].text == "third page"
    assert chunks[-1].page == 3


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValueError):
        chunk_pages(["a b c"], tokenizer, chunk_size=10, overlap=10)
