"""DynamicArray - a resizable array written from scratch.

The array is the main store of student records (the brief asks for records
"using arrays"). It keeps a fixed-size block of slots and doubles the block
when it is full, so append is O(1) amortised. Python's list is used here only
as a raw block of memory of a fixed length (like malloc in C); every operation
(append, insert, remove, grow, shrink) is done by hand.
"""


class DynamicArray:
    MIN_CAPACITY = 4

    def __init__(self, capacity=MIN_CAPACITY):
        self._capacity = max(self.MIN_CAPACITY, int(capacity))
        self._data = [None] * self._capacity      # fixed block of slots
        self._size = 0
        self.resize_count = 0                     # statistics for the DS Lab page
        self.shift_count = 0                      # elements moved by insert/remove
        self.history = [self._capacity]           # capacities over time

    # ------------------------------------------------------------ basic info
    def __len__(self):
        return self._size

    @property
    def capacity(self):
        return self._capacity

    def is_empty(self):
        return self._size == 0

    def _check(self, index):
        if not 0 <= index < self._size:
            raise IndexError(f"index {index} out of range for size {self._size}")

    # ------------------------------------------------------------ resize
    def _resize(self, new_capacity):
        new_capacity = max(self.MIN_CAPACITY, new_capacity)
        block = [None] * new_capacity
        for i in range(self._size):               # copy element by element: O(n)
            block[i] = self._data[i]
        self._data = block
        self._capacity = new_capacity
        self.resize_count += 1
        self.history.append(new_capacity)

    # ------------------------------------------------------------ access
    def __getitem__(self, index):
        if index < 0:
            index += self._size
        self._check(index)
        return self._data[index]

    def __setitem__(self, index, value):
        if index < 0:
            index += self._size
        self._check(index)
        self._data[index] = value

    def __iter__(self):
        for i in range(self._size):
            yield self._data[i]

    # ------------------------------------------------------------ insert
    def append(self, value):
        """O(1) amortised: doubles the block when full."""
        if self._size == self._capacity:
            self._resize(2 * self._capacity)
        self._data[self._size] = value
        self._size += 1

    def insert(self, index, value):
        """O(n): shifts the tail one slot to the right."""
        if not 0 <= index <= self._size:
            raise IndexError(f"insert index {index} out of range")
        if self._size == self._capacity:
            self._resize(2 * self._capacity)
        for i in range(self._size, index, -1):
            self._data[i] = self._data[i - 1]
            self.shift_count += 1
        self._data[index] = value
        self._size += 1

    # ------------------------------------------------------------ remove
    def pop(self, index=None):
        """Removes and returns the item at index (last by default). O(n) in general."""
        if self._size == 0:
            raise IndexError("pop from empty array")
        if index is None:
            index = self._size - 1
        if index < 0:
            index += self._size
        self._check(index)
        value = self._data[index]
        for i in range(index, self._size - 1):    # shift left
            self._data[i] = self._data[i + 1]
            self.shift_count += 1
        self._data[self._size - 1] = None
        self._size -= 1
        # shrink when only a quarter is used (avoids thrashing at the half mark)
        if self._capacity > self.MIN_CAPACITY and self._size <= self._capacity // 4:
            self._resize(self._capacity // 2)
        return value

    def index_of(self, predicate):
        """Linear search: returns the first index whose item matches, or -1. O(n)."""
        for i in range(self._size):
            if predicate(self._data[i]):
                return i
        return -1

    def remove_where(self, predicate):
        i = self.index_of(predicate)
        if i < 0:
            return None
        return self.pop(i)

    def clear(self):
        self._data = [None] * self.MIN_CAPACITY
        self._capacity = self.MIN_CAPACITY
        self._size = 0
        self.history.append(self._capacity)

    def to_list(self):
        return [self._data[i] for i in range(self._size)]

    def stats(self):
        return {
            "size": self._size,
            "capacity": self._capacity,
            "load": round(self._size / self._capacity, 3),
            "resizes": self.resize_count,
            "shifts": self.shift_count,
            "history": self.history[-12:],
        }

    def __repr__(self):
        return f"DynamicArray(size={self._size}, capacity={self._capacity})"
