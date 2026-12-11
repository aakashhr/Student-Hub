"""HashTable with separate chaining, written from scratch.

Maps a roll number to its student record so that search by roll number is
O(1) on average instead of O(n). Uses the polynomial rolling hash (base 31,
like Java's String.hashCode) so the bucket index is the same on every run,
and doubles the bucket array when the load factor passes 0.75.
"""
from .linked_list import LinkedList


def poly_hash(key):
    h = 0
    for ch in str(key):
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h


class HashTable:
    MAX_LOAD = 0.75

    def __init__(self, capacity=16):
        self._buckets = [LinkedList() for _ in range(capacity)]
        self._size = 0
        self.resize_count = 0
        self.collisions = 0          # inserts that landed in a non-empty bucket
        self.last_probe = 0          # nodes visited by the last lookup

    def __len__(self):
        return self._size

    def __contains__(self, key):
        return self.get(key) is not None

    @property
    def capacity(self):
        return len(self._buckets)

    def bucket_index(self, key):
        return poly_hash(key) % len(self._buckets)

    def _grow(self):
        old = self._buckets
        self._buckets = [LinkedList() for _ in range(2 * len(old))]
        self._size = 0
        self.collisions = 0
        for chain in old:
            for node in chain:
                self._insert(node.key, node.value)
        self.resize_count += 1

    def _insert(self, key, value):
        chain = self._buckets[self.bucket_index(key)]
        node, _ = chain.find(key)
        if node:
            node.value = value
            return False
        if chain.size:
            self.collisions += 1
        chain.push_front(key, value)
        self._size += 1
        return True

    def put(self, key, value):
        """Insert or replace. O(1) average."""
        added = self._insert(key, value)
        if self._size / len(self._buckets) > self.MAX_LOAD:
            self._grow()
        return added

    def get(self, key, default=None):
        node, steps = self._buckets[self.bucket_index(key)].find(key)
        self.last_probe = steps
        return node.value if node else default

    def remove(self, key):
        node = self._buckets[self.bucket_index(key)].remove(key)
        if node:
            self._size -= 1
            return node.value
        return None

    def keys(self):
        for chain in self._buckets:
            for node in chain:
                yield node.key

    def values(self):
        for chain in self._buckets:
            for node in chain:
                yield node.value

    def clear(self):
        self.__init__(16)

    def probe(self, key):
        """Explains a lookup for the DS Lab page."""
        idx = self.bucket_index(key)
        chain = self._buckets[idx]
        node, steps = chain.find(key)
        return {"key": key, "hash": poly_hash(key), "bucket": idx, "chain": chain.keys(),
                "found": node is not None, "steps": steps}

    def stats(self):
        lengths = [len(c) for c in self._buckets]
        hist = {}
        for n in lengths:
            hist[n] = hist.get(n, 0) + 1
        used = sum(1 for n in lengths if n)
        return {
            "size": self._size,
            "buckets": len(self._buckets),
            "load_factor": round(self._size / len(self._buckets), 3),
            "used_buckets": used,
            "longest_chain": max(lengths) if lengths else 0,
            "avg_chain_used": round(self._size / used, 2) if used else 0,
            "collisions": self.collisions,
            "resizes": self.resize_count,
            "chain_histogram": dict(sorted(hist.items())),
            "bucket_lengths": lengths[:64],
        }
