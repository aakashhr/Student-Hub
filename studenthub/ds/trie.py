"""Trie (prefix tree), written from scratch.

Every word of every student's name is inserted, and each node keeps the set of
roll numbers that pass through it. Typing "pri" finds every Priya, Prithvi and
Priyanka in O(length of the prefix), whatever the number of students.
"""


class TrieNode:
    __slots__ = ("children", "ids", "end")

    def __init__(self):
        self.children = {}
        self.ids = set()       # roll numbers of all words passing through this node
        self.end = 0           # how many words end here


class Trie:
    def __init__(self):
        self.root = TrieNode()
        self.node_count = 1
        self.word_count = 0

    @staticmethod
    def _norm(word):
        return "".join(ch for ch in word.lower() if ch.isalnum())

    def insert(self, word, ident):
        word = self._norm(word)
        if not word:
            return
        node = self.root
        node.ids.add(ident)
        for ch in word:
            if ch not in node.children:
                node.children[ch] = TrieNode()
                self.node_count += 1
            node = node.children[ch]
            node.ids.add(ident)
        node.end += 1
        self.word_count += 1

    def remove(self, word, ident):
        word = self._norm(word)
        if not word:
            return
        path = [self.root]
        node = self.root
        for ch in word:
            node = node.children.get(ch)
            if node is None:
                return
            path.append(node)
        node.end = max(0, node.end - 1)
        self.word_count = max(0, self.word_count - 1)
        for n in path:
            n.ids.discard(ident)
        # prune empty branches from the bottom up
        for i in range(len(word) - 1, -1, -1):
            child = path[i + 1]
            if not child.ids and not child.children:
                del path[i].children[word[i]]
                self.node_count -= 1
            else:
                break

    def ids_with_prefix(self, prefix):
        """Returns (set of ids, steps). O(len(prefix))."""
        prefix = self._norm(prefix)
        node, steps = self.root, 0
        for ch in prefix:
            steps += 1
            node = node.children.get(ch)
            if node is None:
                return set(), steps
        return set(node.ids), steps

    def words_with_prefix(self, prefix, limit=10):
        """Autocomplete: up to `limit` complete words that start with prefix (DFS)."""
        p = self._norm(prefix)
        node = self.root
        for ch in p:
            node = node.children.get(ch)
            if node is None:
                return []
        out, stack = [], [(node, p)]
        while stack and len(out) < limit:
            n, w = stack.pop()
            if n.end:
                out.append(w)
            for ch in sorted(n.children, reverse=True):
                stack.append((n.children[ch], w + ch))
        return out

    def clear(self):
        self.__init__()

    def stats(self):
        return {"nodes": self.node_count, "words": self.word_count,
                "first_letters": len(self.root.children)}
