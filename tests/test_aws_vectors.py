"""Unit tests for Amazon S3 Vectors & S3 storage adapter (mocked boto3)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from src.ingestion.indexer import get_chroma_client, get_or_create_collection
from src.storage.aws_vectors import S3VectorsClient, S3VectorsCollection


def test_s3vectors_collection_upsert_query_count_delete() -> None:
    fake_boto = MagicMock()
    fake_boto.list_vectors.side_effect = [
        {
            "vectors": [
                {"key": "c1", "metadata": {"source_file": "a.pdf"}},
                {"key": "c2", "metadata": {"source_file": "b.pdf"}},
            ]
        },
        {
            "vectors": [
                {"key": "c1", "metadata": {"source_file": "a.pdf"}},
                {"key": "c2", "metadata": {"source_file": "b.pdf"}},
            ]
        },
    ]
    fake_boto.query_vectors.return_value = {
        "vectors": [
            {
                "key": "c1",
                "distance": 0.12,
                "metadata": {
                    "text": "hello world",
                    "source_file": "a.pdf",
                    "page_or_section": "p.1",
                    "clearance_level": 2,
                },
            }
        ]
    }

    col = S3VectorsCollection(fake_boto, vector_bucket_name="vb", index_name="idx", dimension=3)

    col.upsert(
        ids=["c1", "c2"],
        documents=["hello world", "second doc"],
        embeddings=[[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]],
        metadatas=[
            {"source_file": "a.pdf", "page_or_section": "p.1", "clearance_level": 2},
            {"source_file": "b.pdf", "page_or_section": "p.2", "clearance_level": 3},
        ],
    )
    fake_boto.put_vectors.assert_called_once()
    put_kwargs = fake_boto.put_vectors.call_args.kwargs
    assert len(put_kwargs["vectors"]) == 2
    assert put_kwargs["vectors"][0]["metadata"]["text"] == "hello world"

    assert col.count() == 2

    res = col.query(query_embeddings=[[0.1, 0.2, 0.3]], n_results=5, where={"clearance_level": {"$lte": 2}})
    assert res["ids"] == [["c1"]]
    assert res["documents"] == [["hello world"]]
    assert res["metadatas"][0][0]["source_file"] == "a.pdf"
    assert res["distances"] == [[0.12]]

    col.delete(where={"source_file": "a.pdf"})
    fake_boto.delete_vectors.assert_called_once_with(
        vectorBucketName="vb",
        indexName="idx",
        keys=["c1"],
    )


def test_get_chroma_client_switches_to_s3vectors(monkeypatch) -> None:
    monkeypatch.setenv("STORAGE_BACKEND", "s3vectors")
    monkeypatch.setenv("S3_VECTOR_BUCKET", "my-vec-bucket")
    monkeypatch.setenv("S3_VECTOR_INDEX", "company-knowledge")

    fake_boto = MagicMock()
    with patch("src.storage.aws_vectors.boto3.client", return_value=fake_boto):
        client = get_chroma_client()
        assert isinstance(client, S3VectorsClient)
        col = get_or_create_collection(client)
        assert isinstance(col, S3VectorsCollection)
        fake_boto.get_vector_bucket.assert_called_once_with(vectorBucketName="my-vec-bucket")
        fake_boto.get_index.assert_called_once_with(
            vectorBucketName="my-vec-bucket",
            indexName="company-knowledge",
        )
