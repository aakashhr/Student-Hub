"""Binary heap (array-based priority queue), written from scratch.

Used for the rank list: the top-k students by CGPA are found with a min-heap
of size k in O(n log k), which is faster than sorting everybody when k is small.
"""


class BinaryHeap:
    """Min-heap by key(item). Use key=lambda x: -score for a max-heap."""

    def __init__(self, key=lambda x: x):
        self._a = []
        self._key = key
        self.swaps = 0

    def __len__(self):
        return len(self._a)

    def _less(self, i, j):
        return self._key(self._a[i]) < self._key(self._a[j])

    def _swap(self, i, j):
        self._a[i], self._a[j] = self._a[j], self._a[i]
        self.swaps += 1

    def _sift_up(self, i):
        while i > 0:
            parent = (i - 1) // 2
            if self._less(i, parent):
                self._swap(i, parent)
                i = parent
            else:
                break

    def _sift_down(self, i):
        n = len(self._a)
        while True:
            left, right, small = 2 * i + 1, 2 * i + 2, i
            if left < n and self._less(left, small):
                small = left
            if right < n and self._less(right, small):
                small = right
            if small == i:
                return
            self._swap(i, small)
            i = small

    def push(self, item):
        self._a.append(item)
        self._sift_up(len(self._a) - 1)

    def pop(self):
        if not self._a:
            raise IndexError("pop from empty heap")
        last = self._a.pop()
        if not self._a:
            return last
        top, self._a[0] = self._a[0], last
        self._sift_down(0)
        return top

    def peek(self):
        return self._a[0] if self._a else None

    def replace_top(self, item):
        top, self._a[0] = self._a[0], item
        self._sift_down(0)
        return top

    @classmethod
    def heapify(cls, items, key=lambda x: x):
        """Builds a heap in O(n) (Floyd's method)."""
        h = cls(key)
        h._a = list(items)
        for i in range(len(h._a) // 2 - 1, -1, -1):
            h._sift_down(i)
        return h

    def as_array(self):
        return list(self._a)


def top_k(items, k, score):
    """The k items with the highest score, best first. O(n log k)."""
    if k <= 0:
        return []
    heap = BinaryHeap(key=score)          # min-heap: weakest of the current top-k on top
    for it in items:
        if len(heap) < k:
            heap.push(it)
        elif score(it) > score(heap.peek()):
            heap.replace_top(it)
    out = []
    while len(heap):
        out.append(heap.pop())
    return out[::-1]
