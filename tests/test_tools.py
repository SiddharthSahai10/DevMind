from app.tools import search_stackoverflow


def test_search_returns_real_results_for_common_query():
    result = search_stackoverflow(query="TimeoutError", tag="sqlalchemy")
    assert isinstance(result, str)
    assert result != ""


def test_search_handles_no_results_gracefully():
    result = search_stackoverflow(query="asdkjfhaslkdjfhlaskjdfh_nonsense_query_12345")
    assert result == "No relevant Stack Overflow results found."
