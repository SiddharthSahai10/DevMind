from app.nodes import as_text


def test_text_blocks_are_joined():
    assert as_text([{"type": "text", "text": "a"}, "b", {"type": "text", "text": "c"}]) == "abc"


def test_blocks_without_text_key_are_skipped():
    assert as_text([{"type": "thinking", "thinking": "..."}]) == ""
    assert as_text([{"type": "image", "url": "x"}, {"type": "text", "text": "ok"}]) == "ok"


def test_plain_string_passes_through():
    assert as_text("hello") == "hello"
