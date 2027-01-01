"""Chunkers. Each takes a Markdown document and a size limit in characters and returns chunks."""

from __future__ import annotations

import re

import numpy as np

from llm_lab.providers import EmbeddingProvider

_SENTENCE = re.compile(r"(?<=[.?!])\s+")


def fixed(text: str, size: int, overlap: int = 0) -> list[str]:
    """Cut every `size` characters, wherever that lands."""
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")
    chunks = []
    for start in range(0, len(text), size - overlap):
        chunks.append(text[start:start + size])
        if start + size >= len(text):
            break
    return chunks


def fixed_overlap(text: str, size: int) -> list[str]:
    return fixed(text, size, overlap=size // 4)


def _pack(pieces: list[str], size: int, joiner: str) -> list[str]:
    """Join neighbouring pieces while they fit."""
    out: list[str] = []
    for piece in pieces:
        if out and len(out[-1]) + len(joiner) + len(piece) <= size:
            out[-1] += joiner + piece
        else:
            out.append(piece)
    return out


def recursive(text: str, size: int) -> list[str]:
    """Split on paragraphs first, then sentences, and cut mid-sentence only when a sentence is too long."""
    pieces: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        if len(paragraph) <= size:
            pieces.append(paragraph)
            continue
        sentences = [s for s in _SENTENCE.split(paragraph) if s]
        pieces += _pack([part for s in sentences for part in fixed(s, size)], size, " ")
    return _pack(pieces, size, "\n\n")


def sections(text: str) -> list[tuple[str, str]]:
    """(heading path, body) for each section, e.g. ("Leave policy > Kochi office", "...")."""
    path: list[str] = []
    out: list[tuple[str, str]] = []
    body: list[str] = []

    def flush() -> None:
        if "".join(body).strip():
            out.append((" > ".join(path), "\n".join(body).strip()))
        body.clear()

    for line in text.splitlines():
        m = re.match(r"(#+)\s+(.*)", line)
        if m:
            flush()
            path[len(m.group(1)) - 1:] = [m.group(2)]
        else:
            body.append(line)
    flush()
    return out


def recursive_headings(text: str, size: int) -> list[str]:
    """`recursive` inside each section, with the heading path repeated on top of every chunk."""
    out = []
    for path, body in sections(text):
        room = size - len(path) - 1
        if room < 50:
            raise ValueError(f"size {size} leaves no room under the heading {path!r}")
        out += [f"{path}\n{chunk}" for chunk in recursive(body, room)]
    return out


def semantic(text: str, size: int, embedder: EmbeddingProvider, quantile: float = 0.25) -> list[str]:
    """Start a new chunk where neighbouring sentences are least alike, or when the chunk is full."""
    sentences = [part for p in re.split(r"\n\s*\n", text.strip()) for s in _SENTENCE.split(p) if s for part in fixed(s, size)]
    if len(sentences) < 2:
        return sentences
    v = embedder.embed(sentences)
    sims = np.round((v[:-1] * v[1:]).sum(axis=1), 9)
    cut_below = np.quantile(sims, quantile)
    chunks = [sentences[0]]
    for sentence, sim in zip(sentences[1:], sims):
        if sim <= cut_below or len(chunks[-1]) + 1 + len(sentence) > size:
            chunks.append(sentence)
        else:
            chunks[-1] += " " + sentence
    return chunks
