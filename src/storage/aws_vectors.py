"""Amazon S3 Vectors & S3 storage backend matching the ChromaDB collection interface."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import ClientError

from src.config import (
    AWS_REGION,
    COLLECTION_NAME,
    S3_BUCKET,
    S3_DATA_PREFIX,
    S3_INDEX_PREFIX,
    S3_VECTOR_BUCKET,
    S3_VECTOR_DIM,
    S3_VECTOR_INDEX,
    STORAGE_BACKEND,
    SUPPORTED_EXTENSIONS,
)


def get_storage_backend() -> str:
    """Return active storage backend ('local' or 's3vectors') from env/config."""
    return os.getenv("STORAGE_BACKEND", STORAGE_BACKEND).strip().lower()


def is_s3vectors_enabled() -> bool:
    """Return True when Amazon S3 Vectors is configured as the active backend."""
    return get_storage_backend() == "s3vectors"


def _aws_region() -> str:
    return os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", AWS_REGION)).strip()


def _s3_bucket() -> str:
    return os.getenv("S3_BUCKET", S3_BUCKET).strip()


def _s3_vector_bucket() -> str:
    return os.getenv("S3_VECTOR_BUCKET", S3_VECTOR_BUCKET).strip()


def _s3_vector_index() -> str:
    return os.getenv("S3_VECTOR_INDEX", S3_VECTOR_INDEX).strip()


def _s3_vector_dim() -> int:
    return int(os.getenv("S3_VECTOR_DIM", str(S3_VECTOR_DIM)))


def _is_not_found(exc: ClientError) -> bool:
    code = exc.response.get("Error", {}).get("Code", "")
    status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
    return code in {"NotFoundException", "NoSuchBucket", "NoSuchKey", "404"} or status == 404


def _is_already_exists(exc: ClientError) -> bool:
    code = exc.response.get("Error", {}).get("Code", "")
    status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
    return code in {"ConflictException", "BucketAlreadyOwnedByYou", "ResourceAlreadyExistsException"} or status == 409


def _sanitize_metadata(meta: dict[str, Any], text: str) -> dict[str, Any]:
    """Convert chunk metadata + text into S3 Vectors-compatible flat primitives."""
    clean: dict[str, Any] = {}
    for k, v in (meta or {}).items():
        if isinstance(v, (str, int, float, bool)):
            clean[k] = v
        elif v is not None:
            clean[k] = str(v)
    clean["text"] = text
    return clean


def _matches_where(meta: dict[str, Any], where: dict[str, Any] | None) -> bool:
    """Evaluate a simple Chroma-style where filter against a metadata dict."""
    if not where:
        return True
    for field, cond in where.items():
        val = meta.get(field)
        if isinstance(cond, dict):
            for op, target in cond.items():
                if op == "$lte" and not (val is not None and val <= target):
                    return False
                if op == "$gte" and not (val is not None and val >= target):
                    return False
                if op == "$lt" and not (val is not None and val < target):
                    return False
                if op == "$gt" and not (val is not None and val > target):
                    return False
                if op == "$eq" and val != target:
                    return False
                if op == "$ne" and val == target:
                    return False
        else:
            if val != cond:
                return False
    return True


@dataclass
class _CollectionSummary:
    """Minimal Chroma-compatible collection summary returned by list_collections()."""

    name: str


_COUNT_CACHE: dict[tuple[str, str], tuple[float, int]] = {}
_COUNT_CACHE_TTL_SEC = 120.0


def _invalidate_count_cache(vector_bucket: str, index_name: str) -> None:
    _COUNT_CACHE.pop((vector_bucket, index_name), None)


class S3VectorsCollection:
    """Drop-in replacement for chromadb.Collection backed by Amazon S3 Vectors."""

    def __init__(
        self,
        client: Any,
        vector_bucket_name: str,
        index_name: str,
        dimension: int = 384,
    ) -> None:
        self._client = client
        self.vector_bucket_name = vector_bucket_name
        self.index_name = index_name
        self.dimension = dimension

    def count(self) -> int:
        """Return total number of vectors stored in the S3 Vector index (cached briefly)."""
        cache_key = (self.vector_bucket_name, self.index_name)
        cached = _COUNT_CACHE.get(cache_key)
        now = time.monotonic()
        if cached is not None and (now - cached[0]) < _COUNT_CACHE_TTL_SEC:
            return cached[1]

        total = 0
        next_token: str | None = None
        try:
            while True:
                kwargs: dict[str, Any] = {
                    "vectorBucketName": self.vector_bucket_name,
                    "indexName": self.index_name,
                    "maxResults": 1000,
                    "returnData": False,
                    "returnMetadata": False,
                }
                if next_token:
                    kwargs["nextToken"] = next_token
                resp = self._client.list_vectors(**kwargs)
                total += len(resp.get("vectors", []))
                next_token = resp.get("nextToken")
                if not next_token:
                    break
        except ClientError as exc:
            if _is_not_found(exc):
                return 0
            raise
        _COUNT_CACHE[cache_key] = (time.monotonic(), total)
        return total

    def upsert(
        self,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
        batch_size: int = 100,
    ) -> None:
        """Upsert chunk vectors and metadata into S3 Vectors in batches."""
        if not ids:
            return
        _invalidate_count_cache(self.vector_bucket_name, self.index_name)
        records = [
            {
                "key": cid,
                "data": {"float32": [float(x) for x in emb]},
                "metadata": _sanitize_metadata(meta, doc),
            }
            for cid, doc, emb, meta in zip(ids, documents, embeddings, metadatas)
        ]
        total_batches = (len(records) + batch_size - 1) // batch_size
        for b_idx, start in enumerate(range(0, len(records), batch_size), start=1):
            self._client.put_vectors(
                vectorBucketName=self.vector_bucket_name,
                indexName=self.index_name,
                vectors=records[start : start + batch_size],
            )
            if b_idx == 1 or b_idx % 5 == 0 or b_idx == total_batches:
                print(
                    f"      [S3 Vectors] Upserted batch {b_idx}/{total_batches} "
                    f"({min(start + batch_size, len(records))}/{len(records)} vectors)",
                    flush=True,
                )

    def delete(self, where: dict[str, Any] | None = None, ids: list[str] | None = None) -> None:
        """Delete vectors by explicit IDs or by matching metadata filter."""
        keys_to_delete: list[str] = list(ids or [])
        if where:
            next_token: str | None = None
            while True:
                kwargs: dict[str, Any] = {
                    "vectorBucketName": self.vector_bucket_name,
                    "indexName": self.index_name,
                    "maxResults": 500,
                    "returnData": False,
                    "returnMetadata": True,
                }
                if next_token:
                    kwargs["nextToken"] = next_token
                try:
                    resp = self._client.list_vectors(**kwargs)
                except ClientError as exc:
                    if _is_not_found(exc):
                        return
                    raise
                for vec in resp.get("vectors", []):
                    if _matches_where(vec.get("metadata") or {}, where):
                        keys_to_delete.append(vec["key"])
                next_token = resp.get("nextToken")
                if not next_token:
                    break

        if keys_to_delete:
            _invalidate_count_cache(self.vector_bucket_name, self.index_name)
        for start in range(0, len(keys_to_delete), 100):
            self._client.delete_vectors(
                vectorBucketName=self.vector_bucket_name,
                indexName=self.index_name,
                keys=keys_to_delete[start : start + 100],
            )

    def query(
        self,
        query_embeddings: list[list[float]],
        n_results: int = 12,
        where: dict[str, Any] | None = None,
        include: list[str] | None = None,
    ) -> dict[str, list[list[Any]]]:
        """Query S3 Vectors and return ChromaDB-shaped result lists."""
        if not query_embeddings or n_results <= 0:
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

        q_vec = [float(x) for x in query_embeddings[0]]
        kwargs: dict[str, Any] = {
            "vectorBucketName": self.vector_bucket_name,
            "indexName": self.index_name,
            "queryVector": {"float32": q_vec},
            "topK": min(int(n_results), 30),
            "returnMetadata": True,
            "returnDistance": True,
        }
        if where:
            kwargs["filter"] = where

        resp = self._client.query_vectors(**kwargs)
        matches = resp.get("vectors", resp.get("results", []))

        res_ids: list[str] = []
        res_docs: list[str] = []
        res_metas: list[dict[str, Any]] = []
        res_dists: list[float] = []

        for match in matches:
            meta = dict(match.get("metadata") or {})
            doc_text = str(meta.pop("text", ""))
            res_ids.append(match["key"])
            res_docs.append(doc_text)
            res_metas.append(meta)
            res_dists.append(float(match.get("distance", 0.0)))

        return {
            "ids": [res_ids],
            "documents": [res_docs],
            "metadatas": [res_metas],
            "distances": [res_dists],
        }


class S3VectorsClient:
    """Drop-in replacement for chromadb.ClientAPI backed by Amazon S3 Vectors."""

    def __init__(
        self,
        vector_bucket_name: str | None = None,
        index_name: str | None = None,
        region_name: str | None = None,
        dimension: int | None = None,
    ) -> None:
        self.vector_bucket_name = vector_bucket_name or _s3_vector_bucket()
        if not self.vector_bucket_name:
            raise ValueError(
                "S3_VECTOR_BUCKET must be set when STORAGE_BACKEND=s3vectors"
            )
        self.index_name = index_name or _s3_vector_index()
        self.region_name = region_name or _aws_region()
        self.dimension = dimension or _s3_vector_dim()
        self._client = boto3.client("s3vectors", region_name=self.region_name)

    def _resolve_index_name(self, name: str) -> str:
        # Map Chroma's default COLLECTION_NAME ("company_knowledge") to the configured S3 Vector index
        if name == COLLECTION_NAME:
            return self.index_name
        return name.replace("_", "-").lower()

    def ensure_bucket_and_index(self, index_name: str | None = None) -> None:
        """Create the S3 Vector bucket and cosine index if they do not exist yet."""
        target_index = index_name or self.index_name
        try:
            self._client.get_vector_bucket(vectorBucketName=self.vector_bucket_name)
        except ClientError as exc:
            if not _is_not_found(exc):
                raise
            try:
                self._client.create_vector_bucket(vectorBucketName=self.vector_bucket_name)
            except ClientError as create_exc:
                if not _is_already_exists(create_exc):
                    raise

        try:
            self._client.get_index(
                vectorBucketName=self.vector_bucket_name,
                indexName=target_index,
            )
        except ClientError as exc:
            if not _is_not_found(exc):
                raise
            try:
                self._client.create_index(
                    vectorBucketName=self.vector_bucket_name,
                    indexName=target_index,
                    dataType="float32",
                    dimension=self.dimension,
                    distanceMetric="cosine",
                )
            except ClientError as create_exc:
                if not _is_already_exists(create_exc):
                    raise

    def list_collections(self) -> list[_CollectionSummary]:
        """List existing vector indexes in the configured S3 Vector bucket."""
        try:
            resp = self._client.list_indexes(vectorBucketName=self.vector_bucket_name)
        except ClientError as exc:
            if _is_not_found(exc):
                return []
            raise
        summaries: list[_CollectionSummary] = []
        for idx in resp.get("indexes", []):
            idx_name = idx.get("indexName", "")
            if idx_name == self.index_name:
                summaries.append(_CollectionSummary(name=COLLECTION_NAME))
            elif idx_name:
                summaries.append(_CollectionSummary(name=idx_name))
        return summaries

    def delete_collection(self, name: str) -> None:
        """Delete the S3 Vector index corresponding to the given collection name."""
        target_index = self._resolve_index_name(name)
        _invalidate_count_cache(self.vector_bucket_name, target_index)
        try:
            self._client.delete_index(
                vectorBucketName=self.vector_bucket_name,
                indexName=target_index,
            )
        except ClientError as exc:
            if not _is_not_found(exc):
                raise

    def get_or_create_collection(
        self,
        name: str = COLLECTION_NAME,
        metadata: dict[str, Any] | None = None,
    ) -> S3VectorsCollection:
        """Ensure the S3 Vector bucket/index exist and return a collection wrapper."""
        target_index = self._resolve_index_name(name)
        self.ensure_bucket_and_index(index_name=target_index)
        return S3VectorsCollection(
            client=self._client,
            vector_bucket_name=self.vector_bucket_name,
            index_name=target_index,
            dimension=self.dimension,
        )


def _s3_client() -> Any:
    return boto3.client("s3", region_name=_aws_region())


def ensure_s3_bucket(bucket_name: str | None = None, region: str | None = None) -> str:
    """Create the standard S3 bucket for documents & BM25 corpus if it does not exist."""
    bucket = bucket_name or _s3_bucket()
    if not bucket:
        raise ValueError("S3_BUCKET must be set")
    reg = region or _aws_region()
    s3 = boto3.client("s3", region_name=reg)
    try:
        s3.head_bucket(Bucket=bucket)
    except ClientError as exc:
        if not _is_not_found(exc):
            raise
        kwargs: dict[str, Any] = {"Bucket": bucket}
        if reg != "us-east-1":
            kwargs["CreateBucketConfiguration"] = {"LocationConstraint": reg}
        s3.create_bucket(**kwargs)
    return bucket


def upload_file_to_s3(local_path: Path, s3_key: str, bucket_name: str | None = None) -> None:
    """Upload a local file to S3."""
    bucket = bucket_name or _s3_bucket()
    if not bucket or not Path(local_path).exists():
        return
    _s3_client().upload_file(str(local_path), bucket, s3_key)


def download_file_from_s3(s3_key: str, local_path: Path, bucket_name: str | None = None) -> bool:
    """Download a file from S3 to local_path. Returns True if downloaded, False if missing."""
    bucket = bucket_name or _s3_bucket()
    if not bucket:
        return False
    local_path = Path(local_path)
    local_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        _s3_client().download_file(bucket, s3_key, str(local_path))
        return True
    except ClientError as exc:
        if _is_not_found(exc):
            return False
        raise


def bm25_s3_key(corpus_path: Path) -> str:
    """Return the S3 object key for a BM25 corpus file."""
    prefix = os.getenv("S3_INDEX_PREFIX", S3_INDEX_PREFIX).strip().lstrip("/")
    if prefix and not prefix.endswith("/"):
        prefix += "/"
    return f"{prefix}{Path(corpus_path).name}"


def upload_data_dir_to_s3(data_dir: Path, bucket_name: str | None = None) -> list[str]:
    """Recursively upload all supported files in data_dir to s3://<bucket>/<S3_DATA_PREFIX>."""
    bucket = bucket_name or _s3_bucket()
    if not bucket:
        return []
    data_root = Path(data_dir)
    prefix = os.getenv("S3_DATA_PREFIX", S3_DATA_PREFIX).strip().lstrip("/")
    if prefix and not prefix.endswith("/"):
        prefix += "/"
    s3 = _s3_client()
    uploaded: list[str] = []
    for path in sorted(data_root.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            rel = path.relative_to(data_root).as_posix()
            key = f"{prefix}{rel}"
            s3.upload_file(str(path), bucket, key)
            uploaded.append(key)
    return uploaded


def sync_data_dir_from_s3(data_dir: Path, bucket_name: str | None = None) -> list[str]:
    """Download any supported files from s3://<bucket>/<S3_DATA_PREFIX> missing locally."""
    bucket = bucket_name or _s3_bucket()
    if not bucket:
        return []
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    prefix = os.getenv("S3_DATA_PREFIX", S3_DATA_PREFIX).strip().lstrip("/")
    if prefix and not prefix.endswith("/"):
        prefix += "/"
    s3 = _s3_client()
    downloaded: list[str] = []
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            rel = key[len(prefix):] if key.startswith(prefix) else Path(key).name
            rel_path = Path(rel)
            if not rel or rel.endswith("/") or rel_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            target = data_dir / rel_path
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                s3.download_file(bucket, key, str(target))
                downloaded.append(rel_path.as_posix())
    return downloaded
