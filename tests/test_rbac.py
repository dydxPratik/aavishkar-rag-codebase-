"""Tests for Role-Based Access Control (RBAC) across ChromaDB, BM25, and DuckDB SQL."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import pytest

from src.ingestion.indexer import infer_chunk_clearance, ingest_directory
from src.retrieval.hybrid_retriever import hybrid_retrieve_and_rerank
from src.retrieval.tabular_sql import load_tabular_connection


@pytest.fixture()
def rbac_sandbox(monkeypatch):
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    root = Path(tempfile.mkdtemp(prefix="ragquest_rbac_"))
    data_dir = root / "data"
    chroma_dir = root / "chroma"
    corpus_path = chroma_dir / "bm25_corpus.json"
    data_dir.mkdir(parents=True, exist_ok=True)
    try:
        (data_dir / "hr_policy.md").write_text(
            "# Travel Cap\nLodging cap in Zurich is $340 USD per night.",
            encoding="utf-8",
        )
        (data_dir / "warranty.md").write_text(
            "# POL-WAR-910\nHelios-9 includes a 36-month confidential hardware warranty.",
            encoding="utf-8",
        )
        (data_dir / "it_security_runbook.txt").write_text(
            "[SEC-RUN-880]\nProduction SSH requires YubiKey 5C NFC on prod-helios-eu.",
            encoding="utf-8",
        )
        (data_dir / "employee_directory.csv").write_text(
            "employee_id,full_name,clearance_tier\n"
            "NV-EMP-1001,Dr. Elena Rostova,Tier-4-Restricted\n"
            "NV-EMP-1042,Priya Nair,Tier-3-Confidential\n"
            "NV-EMP-1155,Mateo Silva,Tier-2-Internal\n",
            encoding="utf-8",
        )
        ingest_directory(data_dir, chroma_dir, corpus_path, reset_index=True)
        yield data_dir, chroma_dir, corpus_path
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_infer_chunk_clearance_levels() -> None:
    assert infer_chunk_clearance("it_security_runbook.txt", "anything") == 4
    assert infer_chunk_clearance("employee_directory.csv", "Tier-4-Restricted") == 4
    assert infer_chunk_clearance("warranty.pdf", "POL-WAR-910") == 3
    assert infer_chunk_clearance("hr_policy.md", "Zurich lodging cap") == 2


def test_rbac_filters_chromadb_and_bm25_by_user_clearance(rbac_sandbox) -> None:
    _, chroma_dir, corpus_path = rbac_sandbox

    # Tier 2 user CANNOT retrieve SEC-RUN-880 (Tier 4) or POL-WAR-910 (Tier 3)
    hits_t2_sec = hybrid_retrieve_and_rerank(
        "YubiKey 5C NFC prod-helios-eu",
        top_n=6,
        chroma_dir=chroma_dir,
        corpus_path=corpus_path,
        user_clearance=2,
    )
    assert all(h.source_file != "it_security_runbook.txt" for h in hits_t2_sec)
    assert all(h.source_file != "warranty.md" for h in hits_t2_sec)

    # Tier 2 user CAN retrieve Tier 2 HR policy
    hits_t2_hr = hybrid_retrieve_and_rerank(
        "Zurich lodging cap",
        top_n=6,
        chroma_dir=chroma_dir,
        corpus_path=corpus_path,
        user_clearance=2,
    )
    assert any(h.source_file == "hr_policy.md" for h in hits_t2_hr)

    # Tier 4 admin CAN retrieve SEC-RUN-880
    hits_t4_sec = hybrid_retrieve_and_rerank(
        "YubiKey 5C NFC prod-helios-eu",
        top_n=6,
        chroma_dir=chroma_dir,
        corpus_path=corpus_path,
        user_clearance=4,
    )
    assert any(h.source_file == "it_security_runbook.txt" for h in hits_t4_sec)


def test_rbac_filters_duckdb_sql_rows_by_user_clearance(rbac_sandbox) -> None:
    data_dir, _, _ = rbac_sandbox

    conn_t2, _ = load_tabular_connection(data_dir, user_clearance=2)
    try:
        cnt_t2 = conn_t2.execute("SELECT COUNT(*) FROM employee_directory").fetchone()[0]
        assert cnt_t2 == 1  # Only Mateo Silva (Tier-2-Internal)
    finally:
        conn_t2.close()

    conn_t3, _ = load_tabular_connection(data_dir, user_clearance=3)
    try:
        cnt_t3 = conn_t3.execute("SELECT COUNT(*) FROM employee_directory").fetchone()[0]
        assert cnt_t3 == 2  # Tier 2 + Tier 3
    finally:
        conn_t3.close()

    conn_t4, _ = load_tabular_connection(data_dir, user_clearance=4)
    try:
        cnt_t4 = conn_t4.execute("SELECT COUNT(*) FROM employee_directory").fetchone()[0]
        assert cnt_t4 == 3  # All employees
    finally:
        conn_t4.close()


def test_mwi_chunk_clearance_levels() -> None:
    # Tier 4 Restricted MWI assets
    assert infer_chunk_clearance("Data_Breach_Response_Playbook.pdf", "PLB-SEC-009") == 4
    assert infer_chunk_clearance("sre_oncall_runbook.md", "RUN-INF-001") == 4
    assert infer_chunk_clearance("hdfc_fraud_alert_nov17.txt", "velocity alert") == 4
    assert infer_chunk_clearance("auth_access.log", "SSH_KEY") == 4
    assert infer_chunk_clearance("cloud_acl_audit.json", "GET_OBJECT") == 4
    assert infer_chunk_clearance("mwi_enterprise.db", "PERM-0001", "Table: role_permissions (Rows 1-40)") == 4
    assert infer_chunk_clearance("messages.json", "channel_id: CH-07 #incident-response") == 4

    # Tier 3 Confidential MWI assets
    assert infer_chunk_clearance("Q3_2026_Financial_Summary.pdf", "FIN-RPT-2026Q3") == 3
    assert infer_chunk_clearance("Partner_Contract_Guidelines.docx", "revenue split") == 3
    assert infer_chunk_clearance("gifting_events.csv", "Super-Crown") == 3
    assert infer_chunk_clearance("mwi_enterprise.db", "PAY-8801", "Table: payouts (Rows 1-40)") == 3
    assert infer_chunk_clearance("messages.json", "channel_id: CH-04 #trust-and-safety") == 3

    # Tier 2 Internal MWI assets
    assert infer_chunk_clearance("Employee_Handbook_2026.pdf", "HR-HBK-2026") == 2
    assert infer_chunk_clearance("MWI_Creator_Monetization_Policy_v4.pdf", "POL-MON-004") == 2
    assert infer_chunk_clearance("mwi_enterprise.db", "EMP-001", "Table: employees (Rows 1-40)") == 2
    assert infer_chunk_clearance("messages.json", "channel_id: CH-01 #general") == 2


def test_mwi_sqlite_and_csv_rbac_filtering() -> None:
    from src.config import DATA_DIR

    if not (DATA_DIR / "database" / "mwi_enterprise.db").exists():
        pytest.skip("MWI dataset not present")

    conn_t2, tables_t2 = load_tabular_connection(DATA_DIR, user_clearance=2)
    try:
        names_t2 = {t.table_name for t in tables_t2}
        assert {"employees", "projects", "creators", "agencies"}.issubset(names_t2)
        assert "payouts" not in names_t2
        assert "gifting_events" not in names_t2
        assert "role_permissions" not in names_t2
        assert "fraud_overrides" not in names_t2
        ip_val = conn_t2.execute("SELECT workstation_ip FROM employees LIMIT 1").fetchone()[0]
        assert ip_val == "[REDACTED-TIER-4]"
    finally:
        conn_t2.close()

    conn_t3, tables_t3 = load_tabular_connection(DATA_DIR, user_clearance=3)
    try:
        names_t3 = {t.table_name for t in tables_t3}
        assert {"payouts", "transactions", "gifting_events", "payment_gateway"}.issubset(names_t3)
        assert "role_permissions" not in names_t3
        assert "fraud_overrides" not in names_t3
    finally:
        conn_t3.close()

    conn_t4, tables_t4 = load_tabular_connection(DATA_DIR, user_clearance=4)
    try:
        names_t4 = {t.table_name for t in tables_t4}
        assert {"role_permissions", "fraud_overrides", "payouts", "employees"}.issubset(names_t4)
        ip_val_t4 = conn_t4.execute("SELECT workstation_ip FROM employees LIMIT 1").fetchone()[0]
        assert ip_val_t4 != "[REDACTED-TIER-4]"
    finally:
        conn_t4.close()
