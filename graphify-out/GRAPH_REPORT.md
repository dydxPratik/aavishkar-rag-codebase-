# Graph Report - RAGQUEST-PROJ  (2026-12-03)

## Corpus Check
- 75 files · ~262,678 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .log 3, .csv 2)

## Summary
- 840 nodes · 2103 edges · 55 communities (35 shown, 20 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 50 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0d0d9991`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- deploy_ec2.py
- App.tsx
- parsers.py
- eval_generation_and_security.py
- MWI Infrastructure SRE On-Call Runbook (`sre_oncall_runbook.md`)
- aws_vectors.py
- tabular_sql.py
- generate_grounded_answer
- package.json
- test_rag_pytest_suite.py
- MWI Engineering — Q4 2026 Production Release Checklist (`release_checklist_q4_2026.md`)
- compilerOptions
- api.ts
- execute_traced_ingestion
- PipelineCanvas.tsx
- MWI Pvt. Ltd. — Internal Glossary, Acronyms & Platform Terminology (`internal_glossary_and_acronyms.md`)
- RAGQuest Local Hybrid Enterprise RAG Architecture
- Local Hybrid RAG Pipeline
- hybrid_retrieve_and_rerank
- indexer.py
- rank-bm25 (BM25Okapi) + Custom RRF (k=60)
- Media Wave Interactive Pvt. Ltd.
- execute_traced_query
- eval_performance_load.py
- evaluate_rag_e2e.py
- aws_vectors.py
- Decoupled Offline Ingestion & Online Query Pipelines
- run_server.py
- eval_excel_audit.py
- ragquest
- Groq Python SDK (v1.7.0) + Pydantic (v2.14.4)
- OpenPyXL (v3.1.5)
- Pillow (v13.0.0) + RapidOCR ONNX (v1.4.4)
- PyMuPDF (v2.1)
- Streamlit (v1.67.0) Web UI & Debug Panel
- uv (v0.13.8) + Python 3.12
- Any
- react
- scripts
- answer_question
- Citation
- test_image_rag_e2e.py
- app.py
- server.py

## God Nodes (most connected - your core abstractions)
1. `hybrid_retrieve_and_rerank()` - 57 edges
2. `ingest_directory()` - 48 edges
3. `execute_traced_query()` - 34 edges
4. `generate_grounded_answer()` - 33 edges
5. `RAGResponse` - 31 edges
6. `get_chroma_client()` - 31 edges
7. `RetrievedChunk` - 30 edges
8. `get_or_create_collection()` - 29 edges
9. `parse_file()` - 29 edges
10. `load_bm25_index()` - 28 edges

## Surprising Connections (you probably didn't know these)
- `Hallucination, Grounding, and Prompt Injection Testing` --semantically_similar_to--> `Grounded Generation with Quote Containment`  [INFERRED] [semantically similar]
  src/ingestion/Untitled-1.md → README.md
- `TestSchemasAndGeneratorMockedUnit` --uses--> `Citation`  [INFERRED]
  tests/test_unit_rag.py → src/schemas.py
- `main()` --uses--> `RAGResponse`  [INFERRED]
  app.py → src/schemas.py
- `render_assistant_turn()` --uses--> `RAGResponse`  [INFERRED]
  app.py → src/schemas.py
- `benchmark_live_e2e_groq_tokens_and_latency()` --uses--> `RAGResponse`  [INFERRED]
  tests/eval_performance_load.py → src/schemas.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **RAGQuest 5-Stage End-to-End Pipeline** — ragquest_complete_project_chronicle_multi_format_parsing, ragquest_complete_project_chronicle_word_aligned_chunking, ragquest_complete_project_chronicle_dual_local_indexing, ragquest_complete_project_chronicle_four_stage_hybrid_retrieval, ragquest_complete_project_chronicle_zero_hallucination_generation [EXTRACTED 1.00]
- **Grounded Generation & Real-Time Observability Architecture** — rag_hackathon_mnnit_technical_preparation_three_tier_schema_fallback, rag_hackathon_mnnit_technical_preparation_three_gate_hallucination_guard, rag_hackathon_mnnit_technical_preparation_fastapi_sse_observability [EXTRACTED 1.00]
- **Local CPU Hybrid Retrieval & Reranking Stack** — ragquest_tech_stack_and_rationale_chromadb, ragquest_tech_stack_and_rationale_bge_small_en, ragquest_tech_stack_and_rationale_rank_bm25_rrf, ragquest_tech_stack_and_rationale_flashrank [EXTRACTED 1.00]
- **RAGQuest Studio Local Hybrid RAG and Observability Architecture** — readme_ragquest_studio, readme_hybrid_rag_pipeline, readme_rrf_reranking, readme_grounded_generation, readme_sse_observability [EXTRACTED 1.00]

## Communities (55 total, 20 thin omitted)

### Community 0 - "deploy_ec2.py"
Cohesion: 0.11
Nodes (10): main(), build_app_zip(), build_user_data(), ensure_key_pair(), ensure_security_group(), find_al2023_ami(), main(), main() (+2 more)

### Community 1 - "App.tsx"
Cohesion: 0.16
Nodes (18): ChatMessage, CLEARANCE_OPTIONS, SAMPLE_QUERIES, KV(), STAGE_DESCRIPTIONS, StageInspector(), StageInspectorProps, Citation (+10 more)

### Community 2 - "parsers.py"
Cohesion: 0.05
Nodes (29): _alnum_count(), _batch_tabular_rows(), _describe_text_free_image(), _format_json_record(), _format_row_label(), get_ocr_engine(), _ocr_pdf_page(), parse_csv() (+21 more)

### Community 3 - "eval_generation_and_security.py"
Cohesion: 0.22
Nodes (6): check_verbatim_quotes(), main(), _norm_text(), run_backend_edge_parameter_tests(), run_contradiction_sandbox_test(), run_indirect_prompt_injection_sandbox_test()

### Community 4 - "MWI Infrastructure SRE On-Call Runbook (`sre_oncall_runbook.md`)"
Cohesion: 0.15
Nodes (12): 1. On-Call Shift Structure & Paging Channels, 2. Severity Classification & Initial Response SLA, 3.1 Symptoms, 3.2 Immediate Mitigation (< 5 Minutes), 3. Playbook 1: RTMP Ingest Node OOM Kill & `ERR_DROP_CONN` Burst (`INC-2026-020`), 4. Playbook 2: Unauthorized S3 Bucket ACL Exposure (`INC-2026-019`), 5. Playbook 3: Auth Token Redis Sentinel Failover (`INC-2026-009`), 6. Playbook 4: Live Chat WebSocket Shard Latency (`INC-2026-012`) (+4 more)

### Community 5 - "aws_vectors.py"
Cohesion: 0.06
Nodes (15): get_index_stats(), create_sample_company_pdf(), main(), get_chroma_client(), get_or_create_collection(), _CollectionSummary, _invalidate_count_cache(), _is_already_exists() (+7 more)

### Community 6 - "tabular_sql.py"
Cohesion: 0.07
Nodes (25): infer_chunk_clearance(), _apply_rbac_row_filter(), _coerce_csv_or_cell_value(), _dedupe_identifiers(), execute_tabular_sql_query(), format_schemas_for_sql_prompt(), load_tabular_connection(), _unique_table_name() (+17 more)

### Community 7 - "generate_grounded_answer"
Cohesion: 0.17
Nodes (9): generate_grounded_answer(), RAGResponse, RetrievedChunk, test_cross_lingual_generation_keeps_verbatim_english_citation(), test_end_to_end_answer_question_offline_mock(), test_generator_falls_back_to_json_object_when_json_schema_unsupported(), test_generator_non_recoverable_bad_request_propagates(), test_quote_verifier_normalizes_typography_and_filters_fabricated_quotes() (+1 more)

### Community 8 - "package.json"
Cohesion: 0.12
Nodes (21): devDependencies, autoprefixer@^10.4.20, postcss@^8.4.49, tailwindcss@^3.4.17, @types/react@^18.3.18, @types/react-dom@^18.3.5, typescript@^5.7.2, vite@^6.0.5 (+13 more)

### Community 9 - "test_rag_pytest_suite.py"
Cohesion: 0.12
Nodes (7): format_chunks_for_prompt(), get_groq_client(), _sanitize_chunk_xml_body(), reciprocal_rank_fusion(), has_aggregation_intent(), ChunkMetadata, DocumentChunk

### Community 10 - "MWI Engineering — Q4 2026 Production Release Checklist (`release_checklist_q4_2026.md`)"
Cohesion: 0.18
Nodes (10): 1. Purpose & Release Governance, 2.1 Build Artifact & Dependency Hygiene, 2.2 Non-Production Bucket & Security Isolation Gate (`Cloud_Configuration_Standard.pdf` §4.2), 2.3 QA Regression & Soak Testing Matrix, 2. Mandatory Pre-Release Gates (Must Pass Prior to Canary), 3. Canary Rollout & Production Cutover Procedure, 4. Rollback & Post-Deploy Sign-Off, 5.1 Post-Deployment Verification Checklist (T+24 Hours) (+2 more)

### Community 11 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+9 more)

### Community 12 - "api.ts"
Cohesion: 0.19
Nodes (20): checkJson(), deleteDocument(), exploreRetrieval(), fetchDocuments(), fetchEvaluation(), fetchHealth(), fetchOverview(), fetchRun() (+12 more)

### Community 13 - "execute_traced_ingestion"
Cohesion: 0.08
Nodes (9): _locked_ingestion(), RunManager, utc_now_iso(), execute_traced_ingestion(), make_chunk_id(), recursive_split_text(), _split_with_separator(), test_recursive_split_respects_max_length_and_determinism() (+1 more)

### Community 14 - "PipelineCanvas.tsx"
Cohesion: 0.21
Nodes (12): BlueprintNode, extractBadge(), INGESTION_BLUEPRINT, INGESTION_EDGES, nodeTypes, PipelineCanvas(), PipelineCanvasProps, QUERY_BLUEPRINT (+4 more)

### Community 15 - "MWI Pvt. Ltd. — Internal Glossary, Acronyms & Platform Terminology (`internal_glossary_and_acronyms.md`)"
Cohesion: 0.29
Nodes (6): 1. Corporate & Organizational Terms, 2. Streaming, Video & Infrastructure Acronyms, 3. Monetization, Finance & Tax Terms, 4. Trust & Safety, Legal & Security Governance Terms, 5. Database Tables & Log Artifact Quick Reference, MWI Pvt. Ltd. — Internal Glossary, Acronyms & Platform Terminology (`internal_glossary_and_acronyms.md`)

### Community 16 - "RAGQuest Local Hybrid Enterprise RAG Architecture"
Cohesion: 0.15
Nodes (5): 12-Phase Empirical & Adversarial Audit, Serverless AWS S3 Vectors & Hackathon Cloud Roadmap, RAGQuest Complete Engineering & Audit Chronicle, RAGQuest Local Hybrid Enterprise RAG Architecture, RAGQuest Technologies Used & Engineering Rationale

### Community 17 - "Local Hybrid RAG Pipeline"
Cohesion: 0.20
Nodes (10): RAGQuest Studio HTML Entrypoint, Grounded Generation with Quote Containment, Local Hybrid RAG Pipeline, RAGQuest Studio, Reciprocal Rank Fusion and FlashRank Reranking, FastAPI SSE Real-Time DAG Visualizer, Chunking, Indexing, and Ingestion Evaluation, Hallucination, Grounding, and Prompt Injection Testing (+2 more)

### Community 18 - "hybrid_retrieve_and_rerank"
Cohesion: 0.17
Nodes (5): ingest_directory(), hybrid_retrieve_and_rerank(), _worker(), TestIsolatedIngestionAndEdgeCases, test_hybrid_retrieval_multiformat_and_rerank_ordering()

### Community 19 - "indexer.py"
Cohesion: 0.08
Nodes (16): api_run_evaluation(), _cache_key(), IngestionReport, invalidate_bm25_cache(), _is_word_char(), load_bm25_index(), save_bm25_corpus(), tokenize_for_bm25() (+8 more)

### Community 20 - "rank-bm25 (BM25Okapi) + Custom RRF (k=60)"
Cohesion: 0.25
Nodes (7): Cross-Encoder Multi-Hop Recall Demotion (EVAL-10), Reciprocal Rank Fusion (Cormack et al., SIGIR 2009), 100k-Document Scaling Bottlenecks & Production Roadmap, Sentence-Transformers (v6.3.0) + BAAI/bge-small-en-v1.5, ChromaDB (v1.5.9) Local Persistent Vector Store, FlashRank (v0.2.10, ms-marco-MiniLM-L-12-v2 ONNX), rank-bm25 (BM25Okapi) + Custom RRF (k=60)

### Community 21 - "Media Wave Interactive Pvt. Ltd."
Cohesion: 0.33
Nodes (5): About Media Wave Interactive, Citation Format, Dataset Scope & Conventions, Media Wave Interactive Pvt. Ltd., Repository Contents

### Community 22 - "execute_traced_query"
Cohesion: 0.09
Nodes (22): execute_traced_query(), _are_immediate_neighbors(), augment_bm25_candidates(), diversify_hits(), expand_lexical_tokens(), _explicitly_mentions_file(), _extract_chunk_seq(), extract_query_codes() (+14 more)

### Community 23 - "eval_performance_load.py"
Cohesion: 0.14
Nodes (9): warm_local_models(), api_retrieval_explore(), get_embedding_model(), get_reranker(), benchmark_concurrency(), benchmark_live_e2e_groq_tokens_and_latency(), benchmark_scale_tier(), build_synthetic_workload() (+1 more)

### Community 25 - "evaluate_rag_e2e.py"
Cohesion: 0.14
Nodes (12): _normalize_for_quote_match(), _build_offline_mock_client(), _chunk_is_relevant(), _compute_ablation_doc_And_snippet_recall(), _snippet_recall(), _load_font(), main(), _materialize_eval_corpus() (+4 more)

### Community 26 - "aws_vectors.py"
Cohesion: 0.17
Nodes (14): _warm_and_ensure_index(), _aws_region(), bm25_s3_key(), download_file_from_s3(), get_storage_backend(), is_s3vectors_enabled(), _s3_bucket(), _s3_client() (+6 more)

### Community 29 - "eval_excel_audit.py"
Cohesion: 0.16
Nodes (7): chunk_file(), audit_excel_ingestion_and_edge_cases(), audit_excel_retrieval_and_grounded_qa(), main(), isolated_rag_env(), rbac_sandbox(), tabular_sandbox()

### Community 46 - "Any"
Cohesion: 0.22
Nodes (10): api_delete_document(), api_get_evaluation(), api_get_run(), api_get_settings(), api_health(), api_list_documents(), api_list_runs(), api_overview() (+2 more)

### Community 47 - "react"
Cohesion: 0.15
Nodes (14): dependencies, framer-motion@^11.15.0, lucide-react@^0.469.0, react@^18.3.1, react-dom@^18.3.1, @xyflow/react@^12.3.6, PipelineNode(), STAGE_ICONS (+6 more)

### Community 48 - "scripts"
Cohesion: 0.50
Nodes (4): scripts, build, dev, preview

### Community 49 - "answer_question"
Cohesion: 0.21
Nodes (5): main(), main(), run_test_case(), main(), answer_question()

### Community 50 - "Citation"
Cohesion: 0.18
Nodes (3): Citation, TestEndToEndUIAndCLI, TestObservabilityAPIEndToEnd

### Community 51 - "test_image_rag_e2e.py"
Cohesion: 0.26
Nodes (5): _create_document_screenshot_png(), _create_table_chart_jpg(), _create_text_free_diagram_webp(), _load_font(), TestImageIngestionAndEndToEndRAG

### Community 52 - "app.py"
Cohesion: 0.26
Nodes (5): ensure_initial_index(), _escape_dollars(), main(), render_assistant_turn(), run_rag_turn()

### Community 54 - "server.py"
Cohesion: 0.11
Nodes (9): api_start_ingestion(), api_start_query(), api_update_settings(), _file_category(), lifespan(), QueryStartRequest, RetrievalExploreRequest, RuntimeSettingsUpdate (+1 more)

## Knowledge Gaps
- **20 isolated node(s):** `ragquest`, `Serverless AWS S3 Vectors & Hackathon Cloud Roadmap`, `RAGQuest Complete Engineering & Audit Chronicle`, `RAGQuest Technologies Used & Engineering Rationale`, `RAGQuest Studio HTML Entrypoint` (+15 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 331 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **20 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `hybrid_retrieve_and_rerank()` connect `hybrid_retrieve_and_rerank` to `deploy_ec2.py`, `eval_generation_and_security.py`, `aws_vectors.py`, `tabular_sql.py`, `generate_grounded_answer`, `test_rag_pytest_suite.py`, `answer_question`, `indexer.py`, `app.py`, `test_image_rag_e2e.py`, `execute_traced_query`, `eval_performance_load.py`, `evaluate_rag_e2e.py`, `aws_vectors.py`, `eval_excel_audit.py`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `execute_traced_query()` (e.g. with `api_start_query()` and `.emit()`) actually correct?**
  _`execute_traced_query()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `ragquest`, `Serverless AWS S3 Vectors & Hackathon Cloud Roadmap`, `RAGQuest Complete Engineering & Audit Chronicle` to the rest of the system?**
  _20 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `deploy_ec2.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11375661375661375 - nodes in this community are weakly interconnected._
- **Why does `ingest_directory()` connect `hybrid_retrieve_and_rerank` to `deploy_ec2.py`, `parsers.py`, `eval_generation_and_security.py`, `aws_vectors.py`, `tabular_sql.py`, `generate_grounded_answer`, `indexer.py`, `app.py`, `test_image_rag_e2e.py`, `server.py`, `eval_performance_load.py`, `evaluate_rag_e2e.py`, `aws_vectors.py`, `eval_excel_audit.py`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `RAGResponse` (e.g. with `main()` and `render_assistant_turn()`) actually correct?**
  _`RAGResponse` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Should `parsers.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05109218807848945 - nodes in this community are weakly interconnected._