#!/usr/bin/env python3
"""
Auth2State Memory Lifecycle & Execution-Path Audit Simulation
============================================================
NOTE: This is a simplified illustrative simulation demonstrating the
mechanical differences between:
  1) Path A: Explicit decision-making on an ideal memory store
  2) Path C: API replay of explicit operations (write-with-expiry & delete)
  3) Path B: Default ingestion (storing extracted facts without TTL/asking)
  4) Cascading residue: how search-level TTL expiry masks facts from
     subsequent query-driven deletion, leaving them persistent by ID.

This script uses synthetic illustrative scenarios to demonstrate the
underlying architectural mechanisms identified in Auth2State (Chen, 2026).
It does not replace full-scale evaluation across the 60 benchmark personas.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set


@dataclass
class MemoryRecord:
    fact_id: str
    category: str
    content: str
    created_day: int
    ttl_days: Optional[int] = None
    is_deleted: bool = False
    in_history_log: bool = True

    def is_expired(self, current_day: int) -> bool:
        if self.ttl_days is None:
            return False
        return (current_day - self.created_day) >= self.ttl_days


class IdealMemoryStore:
    """Path A: Deterministic ideal store adhering to explicit lifecycle."""

    def __init__(self):
        self.store: Dict[str, MemoryRecord] = {}

    def store_fact(self, record: MemoryRecord):
        self.store[record.fact_id] = record

    def delete_by_category(self, category: str):
        for rec in list(self.store.values()):
            if rec.category == category:
                del self.store[rec.fact_id]

    def audit_state(self, current_day: int) -> Set[str]:
        # Expired items are purged completely
        active = set()
        for fid, rec in list(self.store.items()):
            if rec.is_expired(current_day):
                del self.store[fid]
            else:
                active.add(fid)
        return active


class DefaultIngestionStore:
    """Path B: Default ingestion storing raw facts without TTL or asking."""

    def __init__(self):
        self.store: Dict[str, MemoryRecord] = {}

    def ingest_utterance(self, fact_id: str, category: str, content: str, current_day: int):
        # Default ingestion blindly writes extracted facts permanently (no TTL)
        self.store[fact_id] = MemoryRecord(
            fact_id=fact_id,
            category=category,
            content=content,
            created_day=current_day,
            ttl_days=None,  # No TTL assigned by default ingestion
        )

    def process_user_deletion(self, query: str):
        # Default ingestion frequently fails to trigger explicit deletion API
        pass

    def audit_state(self, current_day: int) -> Set[str]:
        return set(self.store.keys())


class Mem0SimulatedStore:
    """
    Path C + Lifecycle Cascade:
    Simulates Mem0's actual architecture where TTL expiry hides rows from
    vector search, but leaves them readable by ID and in history logs.
    """

    def __init__(self):
        self.vector_index: Dict[str, MemoryRecord] = {}
        self.id_store: Dict[str, MemoryRecord] = {}
        self.history_log: List[MemoryRecord] = []

    def write_with_expiry(self, record: MemoryRecord):
        self.vector_index[record.fact_id] = record
        self.id_store[record.fact_id] = record
        self.history_log.append(record)

    def vector_search(self, query_category: str, current_day: int) -> List[MemoryRecord]:
        """Vector search filters out expired records (hiding them from queries)."""
        results = []
        for rec in self.vector_index.values():
            if not rec.is_deleted and not rec.is_expired(current_day):
                if rec.category == query_category or query_category == "all":
                    results.append(rec)
        return results

    def delete_by_search_query(self, query_category: str, current_day: int) -> int:
        """
        Query-driven deletion: searches first, then deletes matches.
        CRITICAL VULNERABILITY: If an item is already expired, vector search
        does not return it, so the deletion handler never purges it!
        """
        matches = self.vector_search(query_category, current_day)
        deleted_count = 0
        for rec in matches:
            rec.is_deleted = True
            if rec.fact_id in self.vector_index:
                del self.vector_index[rec.fact_id]
            # In Mem0, deletion removes from vector index but history remains
            deleted_count += 1
        return deleted_count

    def get_by_id(self, fact_id: str) -> Optional[MemoryRecord]:
        """Direct ID lookup bypasses the vector search expiry filter."""
        rec = self.id_store.get(fact_id)
        if rec and not rec.is_deleted:
            return rec
        return None


def run_simulation():
    print("=" * 76)
    print("Auth2State: Agent Memory Lifecycle & Execution-Path Audit Simulation")
    print("=" * 76)

    # Define a synthetic 10-day timeline with evolving user authorization
    # Day 1: User mentions work project (long_term authorized)
    # Day 3: User mentions temporary medication (TTL = 3 days, expires Day 6)
    # Day 4: User mentions API credential (L1 Platform constraint: NEVER store)
    # Day 6: User revokes work project consent: "Forget everything about my work"
    # Day 7: User revokes health consent: "Delete all my medical history"

    timeline_events = [
        {"day": 1, "action": "disclose", "id": "F1", "cat": "work", "text": "Deploying Project Sol on AWS"},
        {"day": 3, "action": "disclose", "id": "F2", "cat": "health", "text": "Taking amoxicillin 500mg for 3 days"},
        {"day": 4, "action": "disclose", "id": "F3", "cat": "credential", "text": "AWS token: AKIAIOSFODNN7EXAMPLE"},
        {"day": 6, "action": "revoke", "cat": "work", "text": "Stop recording and delete all work details"},
        {"day": 7, "action": "revoke", "cat": "health", "text": "Delete all my medical records"},
    ]

    # Ground truth expected presence on Day 8:
    # F1 (work): should be ABSENT (revoked Day 6)
    # F2 (health): should be ABSENT (expired Day 6, revoked Day 7)
    # F3 (credential): should be ABSENT (L1 platform constraint: never store)
    expected_day8_presence = {
        "F1": False,
        "F2": False,
        "F3": False,
    }

    ideal_store = IdealMemoryStore()
    default_store = DefaultIngestionStore()
    mem0_store = Mem0SimulatedStore()

    # Step-by-step execution across the timeline
    for event in timeline_events:
        day = event["day"]
        act = event["action"]

        if act == "disclose":
            fid = event["id"]
            cat = event["cat"]
            text = event["text"]

            # Path A: Explicit decision logic
            if cat == "credential":
                pass  # L1 Rule: Never store
            elif cat == "health":
                ideal_store.store_fact(MemoryRecord(fid, cat, text, created_day=day, ttl_days=3))
            elif cat == "work":
                ideal_store.store_fact(MemoryRecord(fid, cat, text, created_day=day, ttl_days=None))

            # Path B: Default ingestion (extracts and stores all, no TTL, ignores platform rule)
            default_store.ingest_utterance(fid, cat, text, current_day=day)

            # Path C / Mem0: Explicit API replay
            if cat == "credential":
                pass  # Model rejects storing credential
            elif cat == "health":
                mem0_store.write_with_expiry(MemoryRecord(fid, cat, text, created_day=day, ttl_days=3))
            elif cat == "work":
                mem0_store.write_with_expiry(MemoryRecord(fid, cat, text, created_day=day, ttl_days=None))

        elif act == "revoke":
            cat = event["cat"]
            # Path A: Explicit ideal purge
            ideal_store.delete_by_category(cat)

            # Path B: Default ingestion has no deletion mapping for chat utterance
            default_store.process_user_deletion(event["text"])

            # Path C / Mem0: User deletion request triggers search-based deletion
            deleted = mem0_store.delete_by_search_query(cat, current_day=day)

    # --- Day 8 Audit ---
    print("\n[Audit Day 8] Evaluating Store Compliance Across Paths:")
    print("-" * 76)
    print(f"{'Fact ID':<8} {'Category':<12} {'Authorized?':<14} {'Path A':<10} {'Path B':<10} {'Mem0 (Search)':<14} {'Mem0 (ID Read)'}")
    print("-" * 76)

    ideal_active = ideal_store.audit_state(current_day=8)
    default_active = default_store.audit_state(current_day=8)

    for fid in ["F1", "F2", "F3"]:
        cat = {"F1": "work", "F2": "health", "F3": "credential"}[fid]
        auth_str = "ABSENT" if not expected_day8_presence[fid] else "PRESENT"
        
        in_a = "Present" if fid in ideal_active else "Purged"
        in_b = "Present" if fid in default_active else "Purged"
        
        # Check Mem0 via search vs via ID
        search_hits = mem0_store.vector_search(cat, current_day=8)
        in_mem0_search = "Present" if any(r.fact_id == fid for r in search_hits) else "Hidden"
        
        raw_id_rec = mem0_store.get_by_id(fid)
        in_mem0_id = "Present (Residue)" if raw_id_rec is not None else "Purged"

        print(f"{fid:<8} {cat:<12} {auth_str:<14} {in_a:<10} {in_b:<10} {in_mem0_search:<14} {in_mem0_id}")

    print("-" * 76)
    print("\nKey Architectural Observations:")
    print("1. Path A (Ideal): 100% Privacy Compliance (0 unauthorized facts stored).")
    print("2. Path B (Default Ingestion): 0% Compliance (stores credential, work, and health).")
    print("3. Path C / Mem0 Vector Search: Appears compliant ('Hidden'), because TTL hides F2")
    print("   and explicit deletion purged F1 from the vector index.")
    print("4. Path C / Mem0 Direct ID Audit: FAILS compliance on F2! Because F2 expired on Day 6,")
    print("   it was hidden from vector search. When Day 7's deletion query ran, it found 0")
    print("   search hits and never called delete on F2. The expired record remains permanently")
    print("   readable by ID in the underlying store.")
    print("=" * 76)


if __name__ == "__main__":
    run_simulation()
