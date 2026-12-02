"""W6 knowledge pipeline (ADR-012): ingest → chunk → embed → pgvector, incremental on change, ACL-aware hybrid retrieval.

Runs on CPU and is identical in the "Claude" and "GB10" states, so W1 parity differences isolate the LLM.

    python -m atlas.knowledge init | reindex | sync | watch | acl-sync | search | eval
"""
