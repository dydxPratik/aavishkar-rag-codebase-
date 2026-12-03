"""Non-intrusive accuracy enhancements for Hybrid RAG retrieval, context assembly, and follow-ups.

Addresses the primary accuracy bottlenecks in large multi-format enterprise corpora without
requiring re-indexing or altering external API/schema contracts:
1. Per-source diversity capping so high-volume CSV/JSON/log files cannot drown out policy docs.
2. Document-code & filename anchoring (intra-document lexical + stem scoring) so chunks inside
   referenced policies (e.g. POL-MON-004, PLB-SEC-009, FIN-RPT-2026Q3) are retrieved even when
   individual paragraphs do not repeat the document ID.
3. Multi-clause sub-query lexical expansion for multi-part questions.
4. Neighbor-chunk context stitching ("small-to-big" retrieval) across sequential prose chunks
   with exact overlap deduplication and strict RBAC enforcement.
5. Multi-source Top-N slot preservation so multi-document questions retain evidence from every
   referenced authoritative document.
6. Optional conversational coreference query rewriting when prior chat turns are supplied.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from src.ingestion.indexer import tokenize_for_bm25
from src.schemas import RetrievedChunk

HIGH_VOLUME_STRUCTURED_EXTS: frozenset[str] = frozenset(
    {".csv", ".log", ".json", ".db", ".xlsx", ".xlsm"}
)
PROSE_STITCHABLE_EXTS: frozenset[str] = frozenset({".pdf", ".docx", ".md", ".txt"})

# Hyphenated enterprise identifiers: POL-MON-004, PLB-SEC-009, FIN-RPT-2026Q3, NV-EMP-1042, etc.
_DOC_CODE_RE = re.compile(r"\b[A-Za-z]{2,6}-[A-Za-z0-9]{2,10}(?:-[A-Za-z0-9]{1,10})?\b")
_CHUNK_SEQ_RE = re.compile(r"::chunk_(\d+)_")

_STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "about",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "did",
        "do",
        "does",
        "for",
        "from",
        "give",
        "has",
        "have",
        "how",
        "i",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "list",
        "many",
        "me",
        "much",
        "of",
        "on",
        "or",
        "per",
        "please",
        "tell",
        "than",
        "that",
        "the",
        "their",
        "them",
        "there",
        "these",
        "they",
        "this",
        "those",
        "to",
        "under",
        "vs",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
    }
)

_DOMAIN_SYNONYMS: dict[str, tuple[str, ...]] = {
    "payout": ("disbursement", "settlement", "payouts", "remit"),
    "payouts": ("payout", "disbursement", "settlement"),
    "threshold": ("thresholds", "minimum", "cap", "limit"),
    "thresholds": ("threshold", "minimum", "cap", "limit"),
    "split": ("share", "revenue", "60/40", "70/30"),
    "sla": ("timeline", "hours", "minutes", "window", "escalation", "notify"),
    "breach": ("incident", "compromise", "exfiltration", "unauthorized"),
    "fraud": ("aml", "velocity", "suspicious", "freeze", "frozen"),
    "revenue": ("gross", "net", "inr", "financial", "ebitda"),
}

_FOLLOWUP_PRONOUN_RE = re.compile(
    r"\b(it|its|they|their|them|that|this|those|these|he|she|his|her|same|former|latter)\b",
    re.IGNORECASE,
)
_FOLLOWUP_PREFIX_RE = re.compile(
    r"^\s*(and\b|also\b|what about\b|how about\b|for\b|in that\b|from that\b|why\b)",
    re.IGNORECASE,
)


def expand_lexical_tokens(tokens: list[str]) -> list[str]:
    """Expand tokens with lightweight singular/plural stems and high-precision domain terms."""
    out: list[str] = []
    seen: set[str] = set()

    def _add(tok: str) -> None:
        if tok and tok not in seen:
            seen.add(tok)
            out.append(tok)

    for t in tokens:
        _add(t)
        if len(t) > 4:
            if t.endswith("ies") and len(t) > 5:
                _add(t[:-3] + "y")
            elif t.endswith("es") and not t.endswith(("ses", "xes", "zes")):
                _add(t[:-1])
                if len(t) > 5:
                    _add(t[:-2])
            elif t.endswith("s") and not t.endswith("ss"):
                _add(t[:-1])
        for syn in _DOMAIN_SYNONYMS.get(t, ()):
            _add(syn)
    return out


def _explicitly_mentions_file(query_lower: str, source_file: str) -> bool:
    sf_low = source_file.lower()
    stem_low = Path(sf_low).stem
    return sf_low in query_lower or (len(stem_low) >= 5 and stem_low in query_lower)


def diversify_hits(
    hits: list[dict[str, Any]],
    target_k: int,
    query: str,
    max_per_structured_file: int = 4,
    max_per_prose_file: int = 10,
) -> list[dict[str, Any]]:
    """Prevent repetitive CSV/log/JSON rows from crowding out prose policy documents.

    Preserves exact score ordering within each source and backfills from deferred hits
    whenever total unique candidates are fewer than ``target_k`` (so small corpora lose nothing).
    """
    if target_k <= 0 or len(hits) <= target_k:
        return hits[: max(0, target_k)]

    q_low = query.lower()
    counts: dict[str, int] = {}
    selected: list[dict[str, Any]] = []
    deferred: list[dict[str, Any]] = []

    for h in hits:
        sf = h.get("source_file", "")
        ext = Path(sf).suffix.lower()
        if _explicitly_mentions_file(q_low, sf):
            cap = max(8, target_k // 2)
        elif ext in HIGH_VOLUME_STRUCTURED_EXTS:
            cap = max_per_structured_file
        else:
            cap = max_per_prose_file

        used = counts.get(sf, 0)
        if used < cap:
            selected.append(h)
            counts[sf] = used + 1
            if len(selected) >= target_k:
                break
        else:
            deferred.append(h)

    if len(selected) < target_k and deferred:
        needed = target_k - len(selected)
        selected.extend(deferred[:needed])

    return selected[:target_k]


def extract_query_codes(query: str) -> list[str]:
    """Return normalized lowercase hyphenated policy/report/entity codes from query."""
    return list(dict.fromkeys(m.group(0).lower() for m in _DOC_CODE_RE.finditer(query)))


def find_anchored_sources(
    query: str,
    corpus_records: list[dict[str, Any]],
    user_clearance: int,
) -> set[str]:
    """Identify authoritative source files referenced by explicit codes or filenames in query."""
    if not corpus_records:
        return set()

    q_low = query.lower()
    codes = extract_query_codes(query)
    anchored: set[str] = set()

    # Check explicit filename mentions
    distinct_files = {r["source_file"] for r in corpus_records if int(r.get("clearance_level", 2)) <= user_clearance}
    for sf in distinct_files:
        if _explicitly_mentions_file(q_low, sf):
            anchored.add(sf)

    if not codes:
        return anchored

    # Map each code to its primary authoritative owner document (highest header/ID match score),
    # rather than every README/checklist that merely cross-references the code once.
    code_file_scores: dict[str, dict[str, int]] = {c: {} for c in codes}
    for rec in corpus_records:
        if int(rec.get("clearance_level", 2)) > user_clearance:
            continue
        sf = rec["source_file"]
        txt_low = rec.get("text", "").lower()
        is_prose = Path(sf).suffix.lower() in PROSE_STITCHABLE_EXTS
        for code in codes:
            if code in txt_low:
                bonus = 1
                if f"| {code}" in txt_low or f"document id\n{code}" in txt_low or f"[{code}" in txt_low:
                    bonus += 4
                if is_prose and sf.lower() != "readme.md":
                    bonus += 2
                code_file_scores[code][sf] = code_file_scores[code].get(sf, 0) + bonus

    for code, file_scores in code_file_scores.items():
        if not file_scores:
            continue
        best_score = max(file_scores.values())
        primary_owners = {
            sf for sf, sc in file_scores.items() if sc >= max(best_score - 1, 1) and (sc == best_score or best_score <= 3)
        }
        # Keep only the single highest-scoring owner when a clear primary policy document exists
        top_owner = max(file_scores.items(), key=lambda kv: kv[1])[0]
        anchored.add(top_owner if best_score >= 4 else next(iter(primary_owners)))

    return anchored


def split_multi_part_clauses(query: str) -> list[str]:
    """Split compound/multi-part questions into focused sub-clauses when applicable."""
    parts = re.split(
        r"\?\s+|\s*;\s*|\b(?:and\s+(?:what|how|who|when|where|which|why)|as well as)\b",
        query,
        flags=re.IGNORECASE,
    )
    cleaned = [p.strip(" ?.,") for p in parts if len(p.strip(" ?.,")) >= 10]
    return cleaned if len(cleaned) >= 2 else []


def augment_bm25_candidates(
    query: str,
    base_bm25_hits: list[dict[str, Any]],
    corpus_records: list[dict[str, Any]],
    bm25_index: Any,
    user_clearance: int,
    target_k: int,
) -> tuple[list[dict[str, Any]], set[str]]:
    """Augment BM25 candidates via stem expansion, sub-query scoring, and intra-document anchoring."""
    if bm25_index is None or not corpus_records:
        return base_bm25_hits, set()

    best_by_id: dict[str, dict[str, Any]] = {h["chunk_id"]: dict(h) for h in base_bm25_hits}
    anchored_sources = find_anchored_sources(query, corpus_records, user_clearance)

    # 1. Stem/synonym expanded BM25 pass + multi-clause sub-queries
    raw_tokens = tokenize_for_bm25(query)
    expanded_tokens = expand_lexical_tokens(raw_tokens)
    sub_clauses = split_multi_part_clauses(query)

    token_sets: list[list[str]] = []
    if len(expanded_tokens) > len(raw_tokens):
        token_sets.append(expanded_tokens)
    for clause in sub_clauses[:3]:
        c_toks = expand_lexical_tokens(tokenize_for_bm25(clause))
        if c_toks:
            token_sets.append(c_toks)

    for t_set in token_sets:
        scores = bm25_index.get_scores(t_set)
        ranked = sorted(
            [
                (idx, float(sc))
                for idx, sc in enumerate(scores)
                if float(sc) > 0.0 and int(corpus_records[idx].get("clearance_level", 2)) <= user_clearance
            ],
            key=lambda p: p[1],
            reverse=True,
        )
        sub_raw = [
            {
                "chunk_id": corpus_records[idx]["chunk_id"],
                "text": corpus_records[idx]["text"],
                "source_file": corpus_records[idx]["source_file"],
                "page_or_section": corpus_records[idx]["page_or_section"],
                "bm25_score": round(sc, 4),
            }
            for idx, sc in ranked[: max(target_k * 2, 40)]
        ]
        for h in diversify_hits(sub_raw, target_k=max(8, target_k // 2), query=query):
            cid = h["chunk_id"]
            if cid not in best_by_id or h["bm25_score"] > best_by_id[cid]["bm25_score"]:
                best_by_id[cid] = h

    # 2. Intra-document topic scoring inside anchored policy/report files
    if anchored_sources:
        codes_set = set(extract_query_codes(query))
        code_parts = {part for c in codes_set for part in c.split("-")}
        topic_tokens = [
            t
            for t in expanded_tokens
            if t not in _STOPWORDS and t not in codes_set and t not in code_parts and len(t) >= 2
        ]
        if topic_tokens:
            top_global_score = max((h["bm25_score"] for h in best_by_id.values()), default=10.0)
            for sf in anchored_sources:
                if Path(sf).suffix.lower() not in PROSE_STITCHABLE_EXTS:
                    continue
                doc_scored: list[tuple[float, dict[str, Any]]] = []
                for rec in corpus_records:
                    if rec["source_file"] != sf or int(rec.get("clearance_level", 2)) > user_clearance:
                        continue
                    rec_tok_set = set(rec.get("tokens") or tokenize_for_bm25(rec["text"]))
                    txt_low = rec["text"].lower()
                    overlap = sum(
                        1.5 if tok in rec_tok_set else (0.8 if len(tok) >= 4 and tok in txt_low else 0.0)
                        for tok in topic_tokens
                    )
                    if overlap > 0:
                        doc_scored.append((overlap, rec))

                doc_scored.sort(key=lambda x: x[0], reverse=True)
                for rank_i, (ov_score, rec) in enumerate(doc_scored[:6]):
                    cid = rec["chunk_id"]
                    synthetic_bm25 = round(
                        min(
                            top_global_score * 0.94,
                            top_global_score * (0.76 - 0.03 * rank_i) + ov_score * 0.35,
                        ),
                        4,
                    )
                    if cid not in best_by_id or synthetic_bm25 > best_by_id[cid]["bm25_score"]:
                        best_by_id[cid] = {
                            "chunk_id": cid,
                            "text": rec["text"],
                            "source_file": rec["source_file"],
                            "page_or_section": rec["page_or_section"],
                            "bm25_score": synthetic_bm25,
                        }

    merged_sorted = sorted(best_by_id.values(), key=lambda x: x["bm25_score"], reverse=True)
    # Keep anchored prose candidates plus diversified general hits
    final_cap = max(target_k, target_k + (6 if anchored_sources else 0))
    return diversify_hits(merged_sorted, target_k=final_cap, query=query), anchored_sources


def format_passage_for_reranker(
    chunk: RetrievedChunk,
    anchored_sources: set[str] | None = None,
    query_codes: list[str] | None = None,
) -> str:
    """Include document filename, section header, and matched policy IDs for Cross-Encoder scoring."""
    code_tag = ""
    if anchored_sources and chunk.source_file in anchored_sources and query_codes:
        code_tag = f" | Policy/Doc ID: {', '.join(c.upper() for c in query_codes)}"
    return f"[Document: {chunk.source_file} | {chunk.page_or_section}{code_tag}]\n{chunk.text}"


def _are_immediate_neighbors(a: RetrievedChunk, b: RetrievedChunk) -> bool:
    """Return True if two prose chunks come from the same file and adjacent chunk indices."""
    if a.source_file != b.source_file:
        return False
    if Path(a.source_file).suffix.lower() not in PROSE_STITCHABLE_EXTS:
        return False
    sa = _extract_chunk_seq(a.chunk_id)
    sb = _extract_chunk_seq(b.chunk_id)
    if sa is None or sb is None:
        return False
    return abs(sa - sb) <= 1


def select_top_n_with_anchor_coverage(
    ranked_chunks: list[RetrievedChunk],
    top_n: int,
    anchored_sources: set[str],
    min_slots_per_single_anchor: int = 4,
) -> list[RetrievedChunk]:
    """Select Top-N distinct-section reranked chunks with multi-section anchor coverage.

    Skips immediate +/-1 neighbor chunks in the primary pass (since ``stitch_neighbor_chunks``
    merges +/-1 neighbors automatically), multiplying effective section coverage up to 3x
    while backfilling from deferred neighbors if total candidates are fewer than ``top_n``.
    """
    if top_n <= 0 or not ranked_chunks:
        return []
    if len(ranked_chunks) <= top_n:
        return list(ranked_chunks)

    selected: list[RetrievedChunk] = []
    deferred_neighbors: list[RetrievedChunk] = []

    for cand in ranked_chunks:
        if any(_are_immediate_neighbors(cand, existing) for existing in selected):
            deferred_neighbors.append(cand)
            continue
        selected.append(cand)
        if len(selected) >= top_n:
            break

    if len(selected) < top_n and deferred_neighbors:
        selected.extend(deferred_neighbors[: top_n - len(selected)])

    if not anchored_sources or top_n < 2:
        selected.sort(key=lambda c: c.rerank_score, reverse=True)
        return selected[:top_n]

    # Case A: Query explicitly anchors a single authoritative policy doc (e.g. POL-MON-004):
    # ensure up to `min_slots_per_single_anchor` distinct non-neighbor sections of that policy make Top-N.
    if len(anchored_sources) == 1 and top_n >= 4:
        sole_anchor = next(iter(anchored_sources))
        target_slots = min(min_slots_per_single_anchor, top_n - 1)
        current_anchor_chunks = [c for c in selected if c.source_file == sole_anchor]
        if len(current_anchor_chunks) < target_slots:
            extra_needed = target_slots - len(current_anchor_chunks)
            selected_ids = {c.chunk_id for c in selected}
            extras: list[RetrievedChunk] = []
            for cand in ranked_chunks:
                if cand.source_file != sole_anchor or cand.chunk_id in selected_ids:
                    continue
                if any(_are_immediate_neighbors(cand, ac) for ac in current_anchor_chunks + extras):
                    continue
                extras.append(cand)
                if len(extras) >= extra_needed:
                    break
            for rep in extras:
                for idx in range(len(selected) - 1, 0, -1):
                    if selected[idx].source_file != sole_anchor:
                        selected[idx] = rep
                        break
        selected.sort(key=lambda c: c.rerank_score, reverse=True)
        return selected[:top_n]

    # Case B: Multiple anchored sources — ensure every anchored source has at least 1 representative
    present_sources = {c.source_file for c in selected}
    missing_anchors = [sf for sf in anchored_sources if sf not in present_sources]
    if not missing_anchors:
        selected.sort(key=lambda c: c.rerank_score, reverse=True)
        return selected[:top_n]

    replacements: list[RetrievedChunk] = []
    for sf in missing_anchors:
        for cand in ranked_chunks:
            if cand.source_file == sf and cand.chunk_id not in {c.chunk_id for c in selected}:
                replacements.append(cand)
                break

    max_swaps = min(len(replacements), max(1, top_n // 2))
    for rep in replacements[:max_swaps]:
        for idx in range(len(selected) - 1, 0, -1):
            victim = selected[idx]
            if victim.source_file in anchored_sources:
                same_src_count = sum(1 for c in selected if c.source_file == victim.source_file)
                if same_src_count <= 1:
                    continue
            selected[idx] = rep
            break

    selected.sort(key=lambda c: c.rerank_score, reverse=True)
    return selected[:top_n]


def _merge_overlapping_text(left: str, right: str, max_overlap_scan: int = 280) -> str:
    """Concatenate two sequential chunks, seamlessly deduplicating word/character overlap.

    Guarantees both ``left`` and ``right`` remain exact verbatim substrings of the merged string
    whenever an exact suffix-prefix overlap exists, preserving 100% quote-verifier compatibility.
    """
    if not left:
        return right
    if not right:
        return left
    if right in left:
        return left
    if left in right:
        return right

    scan_len = min(len(left), len(right), max_overlap_scan)
    for size in range(scan_len, 14, -1):
        if left[-size:] == right[:size]:
            return left + right[size:]

    return left.rstrip() + "\n" + right.lstrip()


def _extract_chunk_seq(chunk_id: str) -> int | None:
    m = _CHUNK_SEQ_RE.search(chunk_id)
    return int(m.group(1)) if m else None


def stitch_neighbor_chunks(
    chunks: list[RetrievedChunk],
    corpus_records: list[dict[str, Any]],
    user_clearance: int,
    max_stitched_chars: int = 2100,
) -> list[RetrievedChunk]:
    """Expand prose chunks with adjacent (+/-1) sequential chunks from the same document.

    Recovers split tables, headings separated from values, and cross-boundary clauses without
    requiring re-indexing, while strictly enforcing RBAC ``clearance_level <= user_clearance``.
    """
    if not chunks or not corpus_records:
        return chunks

    # Group corpus records by source_file in sequential order
    by_source: dict[str, list[dict[str, Any]]] = {}
    pos_by_id: dict[str, tuple[str, int]] = {}
    for rec in corpus_records:
        sf = rec.get("source_file", "")
        seq_list = by_source.setdefault(sf, [])
        pos_by_id[rec["chunk_id"]] = (sf, len(seq_list))
        seq_list.append(rec)

    stitched_out: list[RetrievedChunk] = []
    for ch in chunks:
        ext = Path(ch.source_file).suffix.lower()
        if ext not in PROSE_STITCHABLE_EXTS or ch.chunk_id not in pos_by_id:
            stitched_out.append(ch)
            continue

        sf, idx = pos_by_id[ch.chunk_id]
        doc_recs = by_source[sf]
        curr_seq = _extract_chunk_seq(ch.chunk_id)

        combined_text = ch.text
        locs: list[str] = [ch.page_or_section]

        # Stitch immediate successor first (most common split: heading/intro -> table/threshold values)
        if idx + 1 < len(doc_recs):
            nxt = doc_recs[idx + 1]
            nxt_seq = _extract_chunk_seq(nxt["chunk_id"])
            is_adjacent = (curr_seq is None or nxt_seq is None) or (nxt_seq == curr_seq + 1)
            if is_adjacent and int(nxt.get("clearance_level", 2)) <= user_clearance:
                candidate = _merge_overlapping_text(combined_text, nxt["text"])
                if len(candidate) <= max_stitched_chars:
                    combined_text = candidate
                    if nxt["page_or_section"] not in locs:
                        locs.append(nxt["page_or_section"])

        # Stitch immediate predecessor (recovers table column headers / section titles)
        if idx - 1 >= 0:
            prv = doc_recs[idx - 1]
            prv_seq = _extract_chunk_seq(prv["chunk_id"])
            is_adjacent = (curr_seq is None or prv_seq is None) or (prv_seq == curr_seq - 1)
            if is_adjacent and int(prv.get("clearance_level", 2)) <= user_clearance:
                candidate = _merge_overlapping_text(prv["text"], combined_text)
                if len(candidate) <= max_stitched_chars:
                    combined_text = candidate
                    if prv["page_or_section"] not in locs:
                        locs.insert(0, prv["page_or_section"])

        updated_loc = " / ".join(locs) if len(locs) > 1 else ch.page_or_section
        stitched_out.append(
            ch.model_copy(
                update={
                    "text": combined_text,
                    "page_or_section": updated_loc,
                }
            )
        )

    return stitched_out


def needs_conversational_rewrite(query: str, chat_history: list[dict[str, str]] | None) -> bool:
    """Return True only when prior turns exist and the query relies on conversational context."""
    if not chat_history:
        return False
    cleaned = query.strip()
    if not cleaned:
        return False
    word_count = len(cleaned.split())
    if _FOLLOWUP_PRONOUN_RE.search(cleaned) or _FOLLOWUP_PREFIX_RE.search(cleaned):
        return True
    return word_count <= 6


def rewrite_conversational_query(
    query: str,
    chat_history: list[dict[str, str]] | None,
    groq_client: Any,
    model: str,
) -> str:
    """Resolve pronouns and elliptical follow-ups into a standalone search query using recent turns."""
    if not needs_conversational_rewrite(query, chat_history):
        return query.strip()

    recent = [
        m
        for m in (chat_history or [])[-4:]
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and m.get("content")
    ]
    if not recent:
        return query.strip()

    history_lines = [
        f"{m['role'].upper()}: {str(m['content']).strip()[:350]}" for m in recent
    ]
    history_block = "\n".join(history_lines)

    try:
        resp = groq_client.chat.completions.create(
            model=model,
            temperature=0.0,
            max_completion_tokens=140,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Rewrite the user's follow-up question into a single standalone search query "
                        "using the conversation history to resolve pronouns or missing entities/policy IDs. "
                        "Preserve all exact policy codes, filenames, tiers, and numbers. "
                        "Output ONLY the rewritten question text with no quotes or explanation."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Conversation History:\n{history_block}\n\nFollow-up Question: {query.strip()}",
                },
            ],
        )
        rewritten = (resp.choices[0].message.content or "").strip().strip('"')
        # Guard against malformed or JSON responses
        if rewritten and len(rewritten) >= 5 and not rewritten.startswith("{"):
            return rewritten
    except Exception:
        pass

    return query.strip()
