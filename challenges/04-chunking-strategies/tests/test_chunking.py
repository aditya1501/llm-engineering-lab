import json

import pytest

from chunking import chunkers
from llm_lab.bench import ROOT
from llm_lab.providers import HashingEmbedder

DATA = json.loads((ROOT / "datasets" / "policies" / "v1.json").read_text(encoding="utf-8"))
ALL = {
    "fixed": chunkers.fixed, "fixed_overlap": chunkers.fixed_overlap, "recursive": chunkers.recursive,
    "semantic": lambda t, s: chunkers.semantic(t, s, HashingEmbedder()), "recursive_headings": chunkers.recursive_headings,
}


def squash(text):
    return "".join(text.split())


def test_evidence_exists_in_its_document():
    for q in DATA["questions"]:
        text = DATA["documents"][q["document"]].lower()
        assert all(e.lower() in text for e in q["evidence"]), q["text"]


@pytest.mark.parametrize("name", ALL)
@pytest.mark.parametrize("size", [200, 400, 800])
def test_chunks_respect_the_size_limit(name, size):
    for doc in DATA["documents"].values():
        assert all(0 < len(c) <= size for c in ALL[name](doc, size))


@pytest.mark.parametrize("name", ["fixed", "recursive", "semantic"])
def test_no_text_is_lost(name):
    for doc in DATA["documents"].values():
        assert squash("".join(ALL[name](doc, 200))) == squash(doc)


def test_recursive_keeps_sentences_whole():
    chunks = chunkers.recursive("One two three. Four five six. Seven eight nine.", 30)
    assert chunks == ["One two three. Four five six.", "Seven eight nine."]


def test_recursive_cuts_a_sentence_that_cannot_fit():
    assert chunkers.recursive("x" * 25, 10) == ["x" * 10, "x" * 10, "x" * 5]


def test_heading_path_follows_levels():
    assert chunkers.sections("# A\nintro\n## B\none\n# C\ntwo") == [("A", "intro"), ("A > B", "one"), ("C", "two")]


def test_bad_sizes_are_rejected():
    with pytest.raises(ValueError):
        chunkers.fixed("abc", 10, overlap=10)
    with pytest.raises(ValueError):
        chunkers.recursive_headings("# A long heading here\ntext", 30)


@pytest.mark.parametrize("name", ALL)
def test_empty_document(name):
    assert [c for c in ALL[name]("", 200) if c] == []
