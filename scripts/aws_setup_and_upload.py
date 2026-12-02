"""Provision AWS S3 + S3 Vectors resources and upload/index local data."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env", override=False)

    parser = argparse.ArgumentParser(
        description="Provision S3 + S3 Vectors and upload/index RAGQuest data."
    )
    parser.add_argument("--region", default=os.getenv("AWS_REGION", "us-east-1"))
    parser.add_argument("--s3-bucket", required=not os.getenv("S3_BUCKET"), default=os.getenv("S3_BUCKET", ""))
    parser.add_argument(
        "--vector-bucket",
        required=not os.getenv("S3_VECTOR_BUCKET"),
        default=os.getenv("S3_VECTOR_BUCKET", ""),
    )
    parser.add_argument(
        "--vector-index",
        default=os.getenv("S3_VECTOR_INDEX", "company-knowledge"),
    )
    parser.add_argument("--skip-ingest", action="store_true", help="Only upload raw data/ to S3 without re-indexing vectors.")
    args = parser.parse_args()

    os.environ["STORAGE_BACKEND"] = "s3vectors"
    os.environ["AWS_REGION"] = args.region
    os.environ["S3_BUCKET"] = args.s3_bucket
    os.environ["S3_VECTOR_BUCKET"] = args.vector_bucket
    os.environ["S3_VECTOR_INDEX"] = args.vector_index

    from src.config import BM25_CORPUS_PATH, CHROMA_DIR, DATA_DIR
    from src.ingestion.indexer import ingest_directory
    from src.storage.aws_vectors import S3VectorsClient, ensure_s3_bucket, upload_data_dir_to_s3

    print(f"[1/3] Ensuring S3 bucket '{args.s3_bucket}' in {args.region}...")
    ensure_s3_bucket(args.s3_bucket, args.region)

    print(f"[2/3] Uploading files from {DATA_DIR} to s3://{args.s3_bucket}/data/...")
    uploaded = upload_data_dir_to_s3(DATA_DIR, args.s3_bucket)
    print(f"      Uploaded {len(uploaded)} file(s).")

    if args.skip_ingest:
        print("[3/3] Skipped vector ingestion (--skip-ingest).")
        return

    print(
        f"[3/3] Ensuring S3 Vector bucket '{args.vector_bucket}' / index '{args.vector_index}' "
        "and indexing chunks..."
    )
    client = S3VectorsClient(
        vector_bucket_name=args.vector_bucket,
        index_name=args.vector_index,
        region_name=args.region,
    )
    client.ensure_bucket_and_index()

    report = ingest_directory(
        data_dir=DATA_DIR,
        chroma_dir=CHROMA_DIR,
        corpus_path=BM25_CORPUS_PATH,
        reset_index=True,
    )
    print(
        f"Done! Processed {len(report.files_processed)} file(s), "
        f"indexed {report.total_chunks_indexed} chunk(s) into S3 Vectors "
        f"and {report.bm25_doc_count} BM25 doc(s) into S3."
    )
    if report.failed_files:
        print("Failed files:", report.failed_files)


if __name__ == "__main__":
    main()
