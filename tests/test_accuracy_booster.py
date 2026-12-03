"""Unit tests for the non-intrusive RAG accuracy booster and quote normalizer."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from src.generation.generator import _normalize_for_quote_match
from src.retrieval.accuracy_booster import (
    _merge_overlapping_text,
    augment_bm25_candidates,
    diversify_hits,
    find_anchored_sources,
    needs_conversational_rewrite,
    rewrite_conversational_query,
    select_top_n_with_anchor_coverage,
    stitch_neighbor_chunks,
)
from src.schemas import RetrievedChunk


def test_diversify_hits_caps_noisy_csv_and_preserves_prose_docs() -> None:
    noisy = [
        {"chunk_id": f"csv::{i}", "source_file": "payment_gateway.csv", "text": f"row {i}", "page_or_section": "R", "bm25_score": 20.0 - i * 0.1}
        for i in range(10)
    ]
    prose = [
        {"chunk_id": "pol::1", "source_file": "MWI_Policy.pdf", "text": "threshold 2000", "page_or_section": "Page 3", "bm25_score": 8.0},
    ]
    out = diversify_hits(noisy + prose, target_k=6, query="What is the payout threshold?")
    assert len(out) == 6
    assert any(h["source_file"] == "MWI_Policy.pdf" for h in out)


def test_diversify_hits_backfills_small_corpora_without_dropping_results() -> None:
    small = [
        {"chunk_id": f"csv::{i}", "source_file": "staff.csv", "text": f"row {i}", "page_or_section": "R", "bm25_score": 10.0 - i}
        for i in range(6)
    ]
    out = diversify_hits(small, target_k=6, query="list staff")
    assert len(out) == 6


def test_find_anchored_sources_prefers_prose_policy_over_email_mentions() -> None:
    corpus = [
        {"chunk_id": "p0", "source_file": "Monetization_Policy.pdf", "text": "Document ID: POL-MON-004", "page_or_section": "Page 1", "clearance_level": 2},
        {"chunk_id": "e0", "source_file": "emails.json", "text": "See POL-MON-004 for details", "page_or_section": "Row 1", "clearance_level": 2},
    ]
    anchored = find_anchored_sources("payout thresholds under POL-MON-004", corpus, user_clearance=4)
    assert anchored == {"Monetization_Policy.pdf"}


def test_stitch_neighbor_chunks_merges_overlap_and_enforces_rbac() -> None:
    corpus = [
        {
            "chunk_id": "pol.pdf::chunk_0000_aaa",
            "source_file": "pol.pdf",
            "page_or_section": "Page 1",
            "text": "Section 4.2 Minimum Thresholds: Standard settlements disburse monthly.",
            "clearance_level": 2,
        },
        {
            "chunk_id": "pol.pdf::chunk_0001_bbb",
            "source_file": "pol.pdf",
            "page_or_section": "Page 2",
            "text": "Standard settlements disburse monthly. The minimum disbursement threshold is ₹2,000.",
            "clearance_level": 2,
        },
        {
            "chunk_id": "pol.pdf::chunk_0002_ccc",
            "source_file": "pol.pdf",
            "page_or_section": "Page 2",
            "text": "Restricted executive addendum clause.",
            "clearance_level": 4,
        },
    ]
    base_chunk = RetrievedChunk(
        chunk_id="pol.pdf::chunk_0000_aaa",
        text=corpus[0]["text"],
        source_file="pol.pdf",
        page_or_section="Page 1",
        rerank_score=0.91,
    )

    stitched = stitch_neighbor_chunks([base_chunk], corpus_records=corpus, user_clearance=2)
    assert len(stitched) == 1
    assert "The minimum disbursement threshold is ₹2,000." in stitched[0].text
    # Overlap must not be duplicated
    assert stitched[0].text.count("Standard settlements disburse monthly.") == 1
    assert stitched[0].page_or_section == "Page 1 / Page 2"

    # RBAC check: Tier 2 user stitching chunk_0001 must NOT pull Tier 4 chunk_0002
    mid_chunk = RetrievedChunk(
        chunk_id="pol.pdf::chunk_0001_bbb",
        text=corpus[1]["text"],
        source_file="pol.pdf",
        page_or_section="Page 2",
        rerank_score=0.88,
    )
    stitched_t2 = stitch_neighbor_chunks([mid_chunk], corpus_records=corpus, user_clearance=2)
    assert "Restricted executive addendum" not in stitched_t2[0].text


def test_quote_normalizer_heals_pdf_linebreak_hyphens_and_curly_quotes() -> None:
    chunk_txt = "No creator may receive ad-\nrevenue share under \u201cPOL-MON-004\u201d."
    llm_quote = 'receive ad-revenue share under "POL-MON-004"...'
    assert _normalize_for_quote_match(llm_quote) in _normalize_for_quote_match(chunk_txt)


def test_conversational_rewrite_triggers_only_on_followups_with_history() -> None:
    assert needs_conversational_rewrite("What are the ad-revenue splits under POL-MON-004?", None) is False
    assert needs_conversational_rewrite("What are the ad-revenue splits under POL-MON-004?", []) is False
    history = [
        {"role": "user", "content": "What is the Partner split in POL-MON-004?"},
        {"role": "assistant", "content": "Partner creators receive 70% under POL-MON-004."},
    ]
    assert needs_conversational_rewrite("What about their minimum payout threshold?", history) is True

    mock_groq = MagicMock()
    mock_groq.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="What is the minimum payout threshold for Partner creators under POL-MON-004?"))]
    )
    rewritten = rewrite_conversational_query("What about their minimum payout threshold?", history, mock_groq, "openai/gpt-oss-120b")
    assert "POL-MON-004" in rewritten


def test_select_top_n_with_anchor_coverage_preserves_second_anchored_doc() -> None:
    chunks = [
        RetrievedChunk(chunk_id=f"docA::{i}", text="A", source_file="docA.pdf", page_or_section="P1", rerank_score=0.95 - i * 0.01)
        for i in range(5)
    ] + [
        RetrievedChunk(chunk_id="docB::0", text="B", source_file="docB.pdf", page_or_section="P1", rerank_score=0.70)
    ]
    out = select_top_n_with_anchor_coverage(chunks, top_n=4, anchored_sources={"docA.pdf", "docB.pdf"})
    assert len(out) == 4
    assert {c.source_file for c in out} == {"docA.pdf", "docB.pdf"}
