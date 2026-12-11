"""Sorting and searching algorithms written from scratch, with comparison counters.

Every sort takes a key function and returns (sorted_list, stats) so the web
page can show how many comparisons each algorithm needed on the real data.
"""
import time


class Counter:
    def __init__(self):
        self.comparisons = 0
        self.moves = 0


def _cmp_key(key, reverse, c):
    def less(a, b):
        c.comparisons += 1
        ka, kb = key(a), key(b)
        return ka > kb if reverse else ka < kb
    return less


# ------------------------------------------------------------ merge sort  O(n log n), stable
def merge_sort(items, key=lambda x: x, reverse=False):
    c = Counter()
    less = _cmp_key(key, reverse, c)

    def sort(a):
        if len(a) <= 1:
            return a
        mid = len(a) // 2
        left, right = sort(a[:mid]), sort(a[mid:])
        out, i, j = [], 0, 0
        while i < len(left) and j < len(right):
            if less(right[j], left[i]):        # take right only if strictly smaller -> stable
                out.append(right[j]); j += 1
            else:
                out.append(left[i]); i += 1
            c.moves += 1
        out.extend(left[i:]); out.extend(right[j:])
        c.moves += len(left) - i + len(right) - j
        return out
    return _timed(lambda: sort(list(items)), c, "Merge sort", "O(n log n)", True)


# ------------------------------------------------------------ quick sort  O(n log n) average
def quick_sort(items, key=lambda x: x, reverse=False):
    c = Counter()
    less = _cmp_key(key, reverse, c)

    def run():
        a = list(items)
        stack = [(0, len(a) - 1)]                 # iterative to avoid deep recursion
        while stack:
            lo, hi = stack.pop()
            if lo >= hi:
                continue
            mid = (lo + hi) // 2                  # median-of-three pivot
            if less(a[mid], a[lo]): a[lo], a[mid] = a[mid], a[lo]
            if less(a[hi], a[lo]): a[lo], a[hi] = a[hi], a[lo]
            if less(a[hi], a[mid]): a[mid], a[hi] = a[hi], a[mid]
            pivot = a[mid]
            i, j = lo, hi
            while i <= j:                         # Hoare-style partition
                while less(a[i], pivot): i += 1
                while less(pivot, a[j]): j -= 1
                if i <= j:
                    a[i], a[j] = a[j], a[i]
                    c.moves += 1
                    i += 1; j -= 1
            stack.append((lo, j)); stack.append((i, hi))
        return a
    return _timed(run, c, "Quick sort", "O(n log n) avg, O(n²) worst", False)


# ------------------------------------------------------------ heap sort  O(n log n), in place
def heap_sort(items, key=lambda x: x, reverse=False):
    c = Counter()
    less = _cmp_key(key, reverse, c)

    def run():
        a = list(items)
        n = len(a)

        def sift(i, size):
            while True:
                l, r, big = 2 * i + 1, 2 * i + 2, i
                if l < size and less(a[big], a[l]): big = l
                if r < size and less(a[big], a[r]): big = r
                if big == i:
                    return
                a[i], a[big] = a[big], a[i]
                c.moves += 1
                i = big
        for i in range(n // 2 - 1, -1, -1):
            sift(i, n)
        for end in range(n - 1, 0, -1):
            a[0], a[end] = a[end], a[0]
            c.moves += 1
            sift(0, end)
        return a
    return _timed(run, c, "Heap sort", "O(n log n)", False)


# ------------------------------------------------------------ insertion sort  O(n²)
def insertion_sort(items, key=lambda x: x, reverse=False):
    c = Counter()
    less = _cmp_key(key, reverse, c)

    def run():
        a = list(items)
        for i in range(1, len(a)):
            cur, j = a[i], i - 1
            while j >= 0 and less(cur, a[j]):
                a[j + 1] = a[j]
                c.moves += 1
                j -= 1
            a[j + 1] = cur
        return a
    return _timed(run, c, "Insertion sort", "O(n²)", True)


def _timed(fn, c, name, big_o, stable):
    t = time.perf_counter()
    result = fn()
    ms = (time.perf_counter() - t) * 1000
    return result, {"algorithm": name, "complexity": big_o, "stable": stable,
                    "comparisons": c.comparisons, "moves": c.moves, "ms": round(ms, 3), "n": len(result)}


ALGORITHMS = {"merge": merge_sort, "quick": quick_sort, "heap": heap_sort, "insertion": insertion_sort}


# ------------------------------------------------------------ searching
def linear_search(items, target, key=lambda x: x):
    """Returns (index, comparisons). O(n)."""
    for i, it in enumerate(items):
        if key(it) == target:
            return i, i + 1
    return -1, len(items)


def binary_search(sorted_items, target, key=lambda x: x):
    """Returns (index, comparisons) on a list sorted by key. O(log n)."""
    lo, hi, steps = 0, len(sorted_items) - 1, 0
    while lo <= hi:
        mid = (lo + hi) // 2
        steps += 1
        k = key(sorted_items[mid])
        if k == target:
            return mid, steps
        if k < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, steps


def lower_bound(sorted_items, target, key=lambda x: x):
    """First index whose key >= target."""
    lo, hi = 0, len(sorted_items)
    while lo < hi:
        mid = (lo + hi) // 2
        if key(sorted_items[mid]) < target:
            lo = mid + 1
        else:
            hi = mid
    return lo
