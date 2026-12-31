import inspect

import pytest

from oxii.modules.knowledge.search import (
    MAX_RANK_LIMIT,
    MAX_VECTOR_DIMENSIONS,
    cosine_similarity,
    normalize_subject,
    rank_active_subject_candidates,
    store_revision_vectors,
    validate_query,
    validated_embeddings,
)


def test_normalize_subject_casefolds_strips_and_bounds():
    assert normalize_subject("  Retur  ") == "retur"
    with pytest.raises(ValueError):
        normalize_subject("   ")
    with pytest.raises(ValueError):
        normalize_subject("x" * 151)


def test_validate_query_strips_and_bounds():
    assert validate_query("  kebijakan retur? ") == "kebijakan retur?"
    with pytest.raises(ValueError):
        validate_query("")
    with pytest.raises(ValueError):
        validate_query("x" * 1001)


def test_cosine_similarity_properties():
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0
    with pytest.raises(ValueError):
        cosine_similarity([1.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        cosine_similarity([], [])
    with pytest.raises(ValueError):
        cosine_similarity([1.0] * (MAX_VECTOR_DIMENSIONS + 1), [1.0] * (MAX_VECTOR_DIMENSIONS + 1))


def test_validated_embeddings_rejects_bad_provider_output():
    assert validated_embeddings([[1.0, 0.5]], expected=1) == [[1.0, 0.5]]
    with pytest.raises(ValueError):
        validated_embeddings([[1.0], [2.0]], expected=1)
    with pytest.raises(ValueError):
        validated_embeddings([[]], expected=1)
    with pytest.raises(ValueError):
        validated_embeddings([[float("nan")]], expected=1)
    with pytest.raises(ValueError):
        validated_embeddings([[float("inf")]], expected=1)
    with pytest.raises(ValueError):
        validated_embeddings([[1.0] * (MAX_VECTOR_DIMENSIONS + 1)], expected=1)


def test_embedder_must_be_injected_explicitly_with_no_default():
    for func in (rank_active_subject_candidates, store_revision_vectors):
        parameter = inspect.signature(func).parameters["embedder"]
        assert parameter.default is inspect.Parameter.empty
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
    assert MAX_RANK_LIMIT == 20
