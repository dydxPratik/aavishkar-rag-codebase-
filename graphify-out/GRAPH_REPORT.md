# Graph Report - RAGQUEST-PROJ  (2026-12-02)

## Corpus Check
- 72 files · ~257,719 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .log 3, .csv 2)

## Summary
- 782 nodes · 1938 edges · 61 communities (39 shown, 22 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 51 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1030aec3`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- argparse
- App.tsx
- parsers.py
- hybrid_retrieve_and_rerank
- MWI Infrastructure SRE On-Call Runbook (`sre_oncall_runbook.md`)
- indexer.py
- traced_pipeline.py
- RAGResponse
- package.json
- test_rag_pytest_suite.py
- MWI Engineering — Q4 2026 Production Release Checklist (`release_checklist_q4_2026.md`)
- compilerOptions
- api.ts
- recursive_split_text
- PipelineCanvas.tsx
- MWI Pvt. Ltd. — Internal Glossary, Acronyms & Platform Terminology (`internal_glossary_and_acronyms.md`)
- RAGQuest Local Hybrid Enterprise RAG Architecture
- Local Hybrid RAG Pipeline
- generator.py
- parse_file
- rank-bm25 (BM25Okapi) + Custom RRF (k=60)
- Media Wave Interactive Pvt. Ltd.
- execute_traced_ingestion
- get_chroma_client
- aws_vectors.py
- test_rag_pytest_suite.py
- server.py
- Decoupled Offline Ingestion & Online Query Pipelines
- run_server.py
- traced_pipeline.py
- ragquest
- Groq Python SDK (v1.7.0) + Pydantic (v2.14.4)
- OpenPyXL (v3.1.5)
- Pillow (v13.0.0) + RapidOCR ONNX (v1.4.4)
- PyMuPDF (v2.1)
- Streamlit (v1.67.0) Web UI & Debug Panel
- uv (v0.13.8) + Python 3.12
- hybrid_retriever.py
- react
- scripts
- parse_image
- json
- parse_file
- api_stream_run
- hybrid_retriever.py
- api_retrieval_explore
- .test_e2e_image_text_table_textfree_unanswerable_and_regression
- evaluate_rag_e2e.py
- parse_csv
- telemetry.py

## God Nodes (most connected - your core abstractions)
1. `hybrid_retrieve_and_rerank()` - 50 edges
2. `ingest_directory()` - 48 edges
3. `generate_grounded_answer()` - 33 edges
4. `RAGResponse` - 31 edges
5. `get_chroma_client()` - 31 edges
6. `get_or_create_collection()` - 29 edges
7. `parse_file()` - 29 edges
8. `load_bm25_index()` - 28 edges
9. `RetrievedChunk` - 27 edges
10. `execute_traced_query()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `Hallucination, Grounding, and Prompt Injection Testing` --semantically_similar_to--> `Grounded Generation with Quote Containment`  [INFERRED] [semantically similar]
  src/ingestion/Untitled-1.md → README.md
- `_snippet_recall()` --calls--> `_normalize_for_quote_match()`  [EXTRACTED]
  tests/evaluate_rag_e2e.py → src/generation/generator.py
- `TestSchemasAndGeneratorMockedUnit` --uses--> `Citation`  [INFERRED]
  tests/test_unit_rag.py → src/schemas.py
- `main()` --uses--> `RAGResponse`  [INFERRED]
  app.py → src/schemas.py
- `render_assistant_turn()` --uses--> `RAGResponse`  [INFERRED]
  app.py → src/schemas.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **RAGQuest 5-Stage End-to-End Pipeline** — ragquest_complete_project_chronicle_multi_format_parsing, ragquest_complete_project_chronicle_word_aligned_chunking, ragquest_complete_project_chronicle_dual_local_indexing, ragquest_complete_project_chronicle_four_stage_hybrid_retrieval, ragquest_complete_project_chronicle_zero_hallucination_generation [EXTRACTED 1.00]
- **Grounded Generation & Real-Time Observability Architecture** — rag_hackathon_mnnit_technical_preparation_three_tier_schema_fallback, rag_hackathon_mnnit_technical_preparation_three_gate_hallucination_guard, rag_hackathon_mnnit_technical_preparation_fastapi_sse_observability [EXTRACTED 1.00]
- **Local CPU Hybrid Retrieval & Reranking Stack** — ragquest_tech_stack_and_rationale_chromadb, ragquest_tech_stack_and_rationale_bge_small_en, ragquest_tech_stack_and_rationale_rank_bm25_rrf, ragquest_tech_stack_and_rationale_flashrank [EXTRACTED 1.00]
- **RAGQuest Studio Local Hybrid RAG and Observability Architecture** — readme_ragquest_studio, readme_hybrid_rag_pipeline, readme_rrf_reranking, readme_grounded_generation, readme_sse_observability [EXTRACTED 1.00]

## Communities (61 total, 22 thin omitted)

### Community 0 - "argparse"
Cohesion: 0.23
Nodes (5): main(), main(), run_query_demo(), main(), main()

### Community 1 - "App.tsx"
Cohesion: 0.16
Nodes (19): lucide-react@^0.469.0, ChatMessage, SAMPLE_QUERIES, KV(), STAGE_DESCRIPTIONS, StageInspector(), StageInspectorProps, Citation (+11 more)

### Community 2 - "parsers.py"
Cohesion: 0.17
Nodes (7): _alnum_count(), _format_json_record(), parse_docx(), parse_json(), parse_pdf(), parse_sqlite_db(), ParsedSection

### Community 3 - "hybrid_retrieve_and_rerank"
Cohesion: 0.05
Nodes (29): create_sample_company_pdf(), main(), chunk_file(), ingest_directory(), hybrid_retrieve_and_rerank(), audit_excel_ingestion_and_edge_cases(), audit_excel_retrieval_and_grounded_qa(), main() (+21 more)

### Community 4 - "MWI Infrastructure SRE On-Call Runbook (`sre_oncall_runbook.md`)"
Cohesion: 0.15
Nodes (12): 1. On-Call Shift Structure & Paging Channels, 2. Severity Classification & Initial Response SLA, 3.1 Symptoms, 3.2 Immediate Mitigation (< 5 Minutes), 3. Playbook 1: RTMP Ingest Node OOM Kill & `ERR_DROP_CONN` Burst (`INC-2026-020`), 4. Playbook 2: Unauthorized S3 Bucket ACL Exposure (`INC-2026-019`), 5. Playbook 3: Auth Token Redis Sentinel Failover (`INC-2026-009`), 6. Playbook 4: Live Chat WebSocket Shard Latency (`INC-2026-012`) (+4 more)

### Community 5 - "indexer.py"
Cohesion: 0.12
Nodes (7): _cache_key(), IngestionReport, invalidate_bm25_cache(), _is_word_char(), tokenize_for_bm25(), test_bm25_tokenizer_handles_unicode_scripts_and_preserves_codes(), TestTokenizerAndRRFUnit

### Community 6 - "traced_pipeline.py"
Cohesion: 0.06
Nodes (24): infer_chunk_clearance(), _apply_rbac_row_filter(), _coerce_csv_or_cell_value(), _dedupe_identifiers(), execute_tabular_sql_query(), format_schemas_for_sql_prompt(), load_tabular_connection(), _unique_table_name() (+16 more)

### Community 7 - "RAGResponse"
Cohesion: 0.11
Nodes (6): Citation, RAGResponse, _build_offline_mock_client(), TestEndToEndUIAndCLI, test_cross_lingual_generation_keeps_verbatim_english_citation(), TestObservabilityAPIEndToEnd

### Community 8 - "package.json"
Cohesion: 0.12
Nodes (21): devDependencies, autoprefixer@^10.4.20, postcss@^8.4.49, tailwindcss@^3.4.17, @types/react@^18.3.18, @types/react-dom@^18.3.5, typescript@^5.7.2, vite@^6.0.5 (+13 more)

### Community 9 - "test_rag_pytest_suite.py"
Cohesion: 0.20
Nodes (7): parse_markdown(), parse_txt(), test_chunk_file_sets_image_vs_document_metadata(), test_parse_csv_utf8_bom_and_row_batching(), test_parse_excel_skips_blank_rows_and_preserves_sheet_headers(), test_parse_markdown_preamble_and_headings(), test_parse_txt_with_and_without_bracket_sections()

### Community 10 - "MWI Engineering — Q4 2026 Production Release Checklist (`release_checklist_q4_2026.md`)"
Cohesion: 0.18
Nodes (10): 1. Purpose & Release Governance, 2.1 Build Artifact & Dependency Hygiene, 2.2 Non-Production Bucket & Security Isolation Gate (`Cloud_Configuration_Standard.pdf` §4.2), 2.3 QA Regression & Soak Testing Matrix, 2. Mandatory Pre-Release Gates (Must Pass Prior to Canary), 3. Canary Rollout & Production Cutover Procedure, 4. Rollback & Post-Deploy Sign-Off, 5.1 Post-Deployment Verification Checklist (T+24 Hours) (+2 more)

### Community 11 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+9 more)

### Community 12 - "api.ts"
Cohesion: 0.20
Nodes (19): checkJson(), deleteDocument(), exploreRetrieval(), fetchDocuments(), fetchEvaluation(), fetchHealth(), fetchOverview(), fetchRun() (+11 more)

### Community 13 - "recursive_split_text"
Cohesion: 0.27
Nodes (3): recursive_split_text(), _split_with_separator(), TestChunkerUnit

### Community 14 - "PipelineCanvas.tsx"
Cohesion: 0.16
Nodes (17): @xyflow/react@^12.3.6, BlueprintNode, extractBadge(), INGESTION_BLUEPRINT, INGESTION_EDGES, nodeTypes, PipelineCanvas(), PipelineCanvasProps (+9 more)

### Community 15 - "MWI Pvt. Ltd. — Internal Glossary, Acronyms & Platform Terminology (`internal_glossary_and_acronyms.md`)"
Cohesion: 0.29
Nodes (6): 1. Corporate & Organizational Terms, 2. Streaming, Video & Infrastructure Acronyms, 3. Monetization, Finance & Tax Terms, 4. Trust & Safety, Legal & Security Governance Terms, 5. Database Tables & Log Artifact Quick Reference, MWI Pvt. Ltd. — Internal Glossary, Acronyms & Platform Terminology (`internal_glossary_and_acronyms.md`)

### Community 16 - "RAGQuest Local Hybrid Enterprise RAG Architecture"
Cohesion: 0.15
Nodes (5): 12-Phase Empirical & Adversarial Audit, Serverless AWS S3 Vectors & Hackathon Cloud Roadmap, RAGQuest Complete Engineering & Audit Chronicle, RAGQuest Local Hybrid Enterprise RAG Architecture, RAGQuest Technologies Used & Engineering Rationale

### Community 17 - "Local Hybrid RAG Pipeline"
Cohesion: 0.20
Nodes (10): RAGQuest Studio HTML Entrypoint, Grounded Generation with Quote Containment, Local Hybrid RAG Pipeline, RAGQuest Studio, Reciprocal Rank Fusion and FlashRank Reranking, FastAPI SSE Real-Time DAG Visualizer, Chunking, Indexing, and Ingestion Evaluation, Hallucination, Grounding, and Prompt Injection Testing (+2 more)

### Community 18 - "generator.py"
Cohesion: 0.14
Nodes (7): answer_question(), format_chunks_for_prompt(), generate_grounded_answer(), get_groq_client(), _sanitize_chunk_xml_body(), test_end_to_end_answer_question_offline_mock(), TestSchemasAndGeneratorMockedUnit

### Community 19 - "parse_file"
Cohesion: 0.14
Nodes (3): _record(), TestHardeningFixes, TestUploadGuards

### Community 20 - "rank-bm25 (BM25Okapi) + Custom RRF (k=60)"
Cohesion: 0.25
Nodes (7): Cross-Encoder Multi-Hop Recall Demotion (EVAL-10), Reciprocal Rank Fusion (Cormack et al., SIGIR 2009), 100k-Document Scaling Bottlenecks & Production Roadmap, Sentence-Transformers (v6.3.0) + BAAI/bge-small-en-v1.5, ChromaDB (v1.5.9) Local Persistent Vector Store, FlashRank (v0.2.10, ms-marco-MiniLM-L-12-v2 ONNX), rank-bm25 (BM25Okapi) + Custom RRF (k=60)

### Community 21 - "Media Wave Interactive Pvt. Ltd."
Cohesion: 0.33
Nodes (5): About Media Wave Interactive, Citation Format, Dataset Scope & Conventions, Media Wave Interactive Pvt. Ltd., Repository Contents

### Community 22 - "execute_traced_ingestion"
Cohesion: 0.16
Nodes (5): api_start_ingestion(), _locked_ingestion(), RunManager, utc_now_iso(), execute_traced_ingestion()

### Community 23 - "get_chroma_client"
Cohesion: 0.14
Nodes (9): warm_local_models(), _warm_and_ensure_index(), execute_traced_query(), get_chroma_client(), get_embedding_model(), get_reranker(), is_s3vectors_enabled(), _compute_ablation_doc_And_snippet_recall() (+1 more)

### Community 24 - "aws_vectors.py"
Cohesion: 0.06
Nodes (26): main(), get_or_create_collection(), save_bm25_corpus(), _aws_region(), bm25_s3_key(), _CollectionSummary, download_file_from_s3(), ensure_s3_bucket() (+18 more)

### Community 25 - "test_rag_pytest_suite.py"
Cohesion: 0.17
Nodes (7): make_chunk_id(), reciprocal_rank_fusion(), RetrievedChunk, test_generator_falls_back_to_json_object_when_json_schema_unsupported(), test_generator_non_recoverable_bad_request_propagates(), test_quote_verifier_normalizes_typography_and_filters_fabricated_quotes(), test_recursive_split_respects_max_length_and_determinism()

### Community 26 - "server.py"
Cohesion: 0.20
Nodes (9): api_delete_document(), api_get_evaluation(), api_get_settings(), api_health(), api_list_documents(), api_list_runs(), api_overview(), _file_category() (+1 more)

### Community 29 - "traced_pipeline.py"
Cohesion: 0.19
Nodes (4): has_aggregation_intent(), should_route_to_tabular_sql(), ChunkMetadata, DocumentChunk

### Community 46 - "hybrid_retriever.py"
Cohesion: 0.21
Nodes (6): ensure_initial_index(), _escape_dollars(), get_index_stats(), main(), render_assistant_turn(), run_rag_turn()

### Community 47 - "react"
Cohesion: 0.25
Nodes (7): dependencies, framer-motion@^11.15.0, react@^18.3.1, react-dom@^18.3.1, framer-motion, react, react-dom

### Community 48 - "scripts"
Cohesion: 0.50
Nodes (4): scripts, build, dev, preview

### Community 49 - "parse_image"
Cohesion: 0.18
Nodes (6): _describe_text_free_image(), get_ocr_engine(), _ocr_pdf_page(), parse_image(), _reconstruct_spatial_lines(), test_spatial_ocr_line_and_column_reconstruction()

### Community 50 - "json"
Cohesion: 0.23
Nodes (7): api_run_evaluation(), load_bm25_index(), audit_chunking_quality(), compute_ir_metrics(), dcg_at_k(), main(), run_ablation_retrievers()

### Community 51 - "parse_file"
Cohesion: 0.27
Nodes (4): parse_excel(), parse_file(), parse_log(), validate_file_signature()

### Community 52 - "api_stream_run"
Cohesion: 0.24
Nodes (3): api_get_run(), api_stream_run(), event_generator()

### Community 54 - "api_retrieval_explore"
Cohesion: 0.25
Nodes (6): api_retrieval_explore(), api_start_query(), api_update_settings(), QueryStartRequest, RetrievalExploreRequest, RuntimeSettingsUpdate

### Community 55 - ".test_e2e_image_text_table_textfree_unanswerable_and_regression"
Cohesion: 0.26
Nodes (5): _create_document_screenshot_png(), _create_table_chart_jpg(), _create_text_free_diagram_webp(), _load_font(), TestImageIngestionAndEndToEndRAG

### Community 56 - "evaluate_rag_e2e.py"
Cohesion: 0.36
Nodes (3): _normalize_for_quote_match(), _chunk_is_relevant(), _query_answer_relevance_overlap()

### Community 57 - "parse_csv"
Cohesion: 0.29
Nodes (3): _batch_tabular_rows(), _format_row_label(), parse_csv()

## Knowledge Gaps
- **20 isolated node(s):** `ragquest`, `Serverless AWS S3 Vectors & Hackathon Cloud Roadmap`, `RAGQuest Complete Engineering & Audit Chronicle`, `RAGQuest Technologies Used & Engineering Rationale`, `RAGQuest Studio HTML Entrypoint` (+15 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 309 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **22 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ingest_directory()` connect `hybrid_retrieve_and_rerank` to `evaluate_rag_e2e.py`, `indexer.py`, `traced_pipeline.py`, `hybrid_retriever.py`, `json`, `parse_file`, `parse_file`, `.test_e2e_image_text_table_textfree_unanswerable_and_regression`, `generator.py`, `get_chroma_client`, `aws_vectors.py`, `test_rag_pytest_suite.py`, `server.py`?**
  _High betweenness centrality (0.034) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `RAGResponse` (e.g. with `main()` and `render_assistant_turn()`) actually correct?**
  _`RAGResponse` has 6 INFERRED edges - model-reasoned connections that need verification._
- **What connects `ragquest`, `Serverless AWS S3 Vectors & Hackathon Cloud Roadmap`, `RAGQuest Complete Engineering & Audit Chronicle` to the rest of the system?**
  _20 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `hybrid_retrieve_and_rerank` be split into smaller, more focused modules?**
  _Cohesion score 0.05132317562149158 - nodes in this community are weakly interconnected._
- **Why does `hybrid_retrieve_and_rerank()` connect `hybrid_retrieve_and_rerank` to `argparse`, `indexer.py`, `traced_pipeline.py`, `hybrid_retriever.py`, `generator.py`, `json`, `hybrid_retriever.py`, `.test_e2e_image_text_table_textfree_unanswerable_and_regression`, `get_chroma_client`, `aws_vectors.py`, `test_rag_pytest_suite.py`, `evaluate_rag_e2e.py`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Should `indexer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11688311688311688 - nodes in this community are weakly interconnected._
- **Why does `RunManager` connect `execute_traced_ingestion` to `telemetry.py`, `api_stream_run`, `get_chroma_client`, `server.py`, `traced_pipeline.py`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._