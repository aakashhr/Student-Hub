"""Stack (linked nodes) and CircularQueue (fixed array ring buffer), from scratch.

* Stack - last in, first out. Used for Undo and Redo of add/update/delete.
* CircularQueue - first in, first out with a fixed capacity. Keeps the most
  recent activity; when full, the oldest entry is dropped (O(1), no shifting).
"""


class _StackNode:
    __slots__ = ("value", "below")

    def __init__(self, value, below):
        self.value = value
        self.below = below


class Stack:
    def __init__(self, limit=None):
        self._top = None
        self._size = 0
        self.limit = limit

    def __len__(self):
        return self._size

    def is_empty(self):
        return self._size == 0

    def push(self, value):
        self._top = _StackNode(value, self._top)
        self._size += 1
        if self.limit and self._size > self.limit:      # drop the oldest (bottom) item
            node = self._top
            for _ in range(self.limit - 1):
                node = node.below
            node.below = None
            self._size = self.limit

    def pop(self):
        if self._top is None:
            raise IndexError("pop from empty stack")
        node = self._top
        self._top = node.below
        self._size -= 1
        return node.value

    def peek(self):
        return self._top.value if self._top else None

    def clear(self):
        self._top = None
        self._size = 0

    def to_list(self):
        """Top first."""
        out, node = [], self._top
        while node:
            out.append(node.value)
            node = node.below
        return out


class CircularQueue:
    def __init__(self, capacity=25):
        self._data = [None] * capacity
        self._head = 0          # index of the oldest item
        self._size = 0
        self.capacity = capacity
        self.dropped = 0

    def __len__(self):
        return self._size

    def is_full(self):
        return self._size == self.capacity

    def enqueue(self, value):
        if self.is_full():                 # overwrite the oldest item
            self._head = (self._head + 1) % self.capacity
            self._size -= 1
            self.dropped += 1
        tail = (self._head + self._size) % self.capacity
        self._data[tail] = value
        self._size += 1

    def dequeue(self):
        if self._size == 0:
            raise IndexError("dequeue from empty queue")
        value = self._data[self._head]
        self._data[self._head] = None
        self._head = (self._head + 1) % self.capacity
        self._size -= 1
        return value

    def peek(self):
        return self._data[self._head] if self._size else None

    def to_list(self, newest_first=True):
        items = [self._data[(self._head + i) % self.capacity] for i in range(self._size)]
        return items[::-1] if newest_first else items

    def state(self):
        return {"capacity": self.capacity, "size": self._size, "head": self._head,
                "tail": (self._head + self._size) % self.capacity, "dropped": self.dropped}
