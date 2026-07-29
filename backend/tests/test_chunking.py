from app.ai.chunking.chunker import chunk_text


def test_chunk_text_basic_overlap():
    text = "a" * 2500
    chunks = chunk_text(text, chunk_size=1000, overlap=200)
    assert len(chunks) == 3
    # verify overlap: end of chunk 1 should reappear at start of chunk 2
    assert chunks[0][-200:] == chunks[1][:200]


def test_chunk_text_empty_string():
    assert chunk_text("") == []


def test_chunk_text_rejects_bad_overlap():
    import pytest

    with pytest.raises(ValueError):
        chunk_text("hello world", chunk_size=10, overlap=10)
