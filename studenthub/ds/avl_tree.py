"""AVL tree (self-balancing binary search tree), written from scratch.

Keeps students ordered by a key such as (CGPA, roll number). Because the tree
stays balanced (heights of the two subtrees differ by at most 1), insert,
delete and search are O(log n), and a range query such as "CGPA between 8 and
9" costs O(log n + k) for k results.
"""


class AVLNode:
    __slots__ = ("key", "value", "left", "right", "height")

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.left = None
        self.right = None
        self.height = 1


def _h(node):
    return node.height if node else 0


def _update(node):
    node.height = 1 + max(_h(node.left), _h(node.right))


def _balance(node):
    return _h(node.left) - _h(node.right) if node else 0


class AVLTree:
    def __init__(self):
        self.root = None
        self._size = 0
        self.rotations = 0
        self.last_steps = 0

    def __len__(self):
        return self._size

    @property
    def height(self):
        return _h(self.root)

    # ------------------------------------------------------------ rotations
    def _rotate_right(self, y):
        x = y.left
        y.left = x.right
        x.right = y
        _update(y)
        _update(x)
        self.rotations += 1
        return x

    def _rotate_left(self, x):
        y = x.right
        x.right = y.left
        y.left = x
        _update(x)
        _update(y)
        self.rotations += 1
        return y

    def _rebalance(self, node):
        _update(node)
        b = _balance(node)
        if b > 1:                                   # left heavy
            if _balance(node.left) < 0:             # left-right case
                node.left = self._rotate_left(node.left)
            return self._rotate_right(node)
        if b < -1:                                  # right heavy
            if _balance(node.right) > 0:            # right-left case
                node.right = self._rotate_right(node.right)
            return self._rotate_left(node)
        return node

    # ------------------------------------------------------------ insert
    def insert(self, key, value):
        self.root = self._insert(self.root, key, value)

    def _insert(self, node, key, value):
        if node is None:
            self._size += 1
            return AVLNode(key, value)
        if key < node.key:
            node.left = self._insert(node.left, key, value)
        elif key > node.key:
            node.right = self._insert(node.right, key, value)
        else:
            node.value = value
            return node
        return self._rebalance(node)

    # ------------------------------------------------------------ delete
    def delete(self, key):
        before = self._size
        self.root = self._delete(self.root, key)
        return self._size < before

    def _delete(self, node, key):
        if node is None:
            return None
        if key < node.key:
            node.left = self._delete(node.left, key)
        elif key > node.key:
            node.right = self._delete(node.right, key)
        else:
            if node.left is None or node.right is None:
                self._size -= 1
                return node.left or node.right
            succ = node.right                       # in-order successor
            while succ.left:
                succ = succ.left
            node.key, node.value = succ.key, succ.value
            node.right = self._delete(node.right, succ.key)
        return self._rebalance(node)

    # ------------------------------------------------------------ search
    def find(self, key):
        node, steps = self.root, 0
        while node:
            steps += 1
            if key == node.key:
                self.last_steps = steps
                return node.value
            node = node.left if key < node.key else node.right
        self.last_steps = steps
        return None

    def inorder(self, reverse=False):
        """Yields (key, value) in sorted order without recursion (explicit stack)."""
        stack, node = [], self.root
        first, second = ("right", "left") if reverse else ("left", "right")
        while stack or node:
            while node:
                stack.append(node)
                node = getattr(node, first)
            node = stack.pop()
            yield node.key, node.value
            node = getattr(node, second)

    def range(self, lo, hi):
        """All values with lo <= key <= hi, in order. O(log n + k)."""
        out = []
        self._range(self.root, lo, hi, out)
        return out

    def _range(self, node, lo, hi, out):
        if node is None:
            return
        if lo < node.key:
            self._range(node.left, lo, hi, out)
        if lo <= node.key <= hi:
            out.append(node.value)
        if node.key < hi:
            self._range(node.right, lo, hi, out)

    def min(self):
        node = self.root
        while node and node.left:
            node = node.left
        return node.value if node else None

    def max(self):
        node = self.root
        while node and node.right:
            node = node.right
        return node.value if node else None

    def clear(self):
        self.root = None
        self._size = 0

    # ------------------------------------------------------------ checks / display
    def is_balanced(self):
        def check(node, lo, hi):
            if node is None:
                return 0
            if (lo is not None and node.key <= lo) or (hi is not None and node.key >= hi):
                raise ValueError("BST order broken")
            lh = check(node.left, lo, node.key)
            rh = check(node.right, node.key, hi)
            if abs(lh - rh) > 1 or node.height != 1 + max(lh, rh):
                raise ValueError("AVL balance broken")
            return 1 + max(lh, rh)
        try:
            check(self.root, None, None)
            return True
        except ValueError:
            return False

    def snapshot(self, depth=4, label=lambda k, v: str(k)):
        """Top levels of the tree as nested dicts, for drawing on the DS Lab page."""
        def walk(node, d):
            if node is None or d == 0:
                return None
            return {"label": label(node.key, node.value), "height": node.height, "balance": _balance(node),
                    "left": walk(node.left, d - 1), "right": walk(node.right, d - 1)}
        return walk(self.root, depth)

    def stats(self):
        import math
        n = self._size
        return {"nodes": n, "height": self.height, "rotations": self.rotations,
                "min_possible_height": math.ceil(math.log2(n + 1)) if n else 0,
                "avl_height_bound": round(1.44 * math.log2(n + 2), 1) if n else 0,
                "balanced": self.is_balanced()}
