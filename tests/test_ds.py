"""Tests for every data structure, checked against Python's built-ins on random data."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from studenthub.ds import (DynamicArray, LinkedList, HashTable, AVLTree, Trie, Stack, CircularQueue,
                           BinaryHeap, top_k, ALGORITHMS, linear_search, binary_search, lower_bound)


class TestDynamicArray(unittest.TestCase):
    def test_append_grows_by_doubling(self):
        a = DynamicArray()
        for i in range(100):
            a.append(i)
        self.assertEqual(len(a), 100)
        self.assertEqual(a.capacity, 128)
        self.assertEqual(a.to_list(), list(range(100)))
        self.assertEqual(a.history[:6], [4, 8, 16, 32, 64, 128])

    def test_insert_pop_match_list(self):
        rng = random.Random(1)
        a, ref = DynamicArray(), []
        for _ in range(2000):
            op = rng.random()
            if op < 0.5 or not ref:
                i = rng.randint(0, len(ref)); v = rng.randint(0, 999)
                a.insert(i, v); ref.insert(i, v)
            elif op < 0.8:
                i = rng.randrange(len(ref))
                self.assertEqual(a.pop(i), ref.pop(i))
            else:
                i = rng.randrange(len(ref)); v = rng.randint(0, 999)
                a[i] = v; ref[i] = v
            self.assertEqual(len(a), len(ref))
        self.assertEqual(a.to_list(), ref)

    def test_shrinks_and_bounds(self):
        a = DynamicArray()
        for i in range(64):
            a.append(i)
        while len(a) > 3:
            a.pop()
        self.assertLessEqual(a.capacity, 16)
        with self.assertRaises(IndexError):
            a[10]
        self.assertEqual(a[-1], 2)


class TestLinkedListAndHash(unittest.TestCase):
    def test_linked_list(self):
        ll = LinkedList()
        for k in "abc":
            ll.push_front(k, k.upper())
        self.assertEqual(ll.keys(), ["c", "b", "a"])
        self.assertEqual(ll.find("a")[0].value, "A")
        self.assertIsNotNone(ll.remove("b"))
        self.assertEqual(ll.keys(), ["c", "a"])

    def test_hash_table_matches_dict(self):
        rng = random.Random(2)
        h, ref = HashTable(), {}
        for _ in range(5000):
            k = f"2023CSE{rng.randint(0, 800):03d}"
            if rng.random() < 0.7:
                v = rng.random(); h.put(k, v); ref[k] = v
            else:
                self.assertEqual(h.remove(k), ref.pop(k, None))
        self.assertEqual(len(h), len(ref))
        for k, v in ref.items():
            self.assertEqual(h.get(k), v)
        self.assertEqual(sorted(h.keys()), sorted(ref))
        self.assertLessEqual(h.stats()["load_factor"], 0.75)
        self.assertGreater(h.resize_count, 0)

    def test_probe_explains_lookup(self):
        h = HashTable()
        h.put("2024ECE010", 1)
        p = h.probe("2024ECE010")
        self.assertTrue(p["found"])
        self.assertIn("2024ECE010", p["chain"])


class TestAVL(unittest.TestCase):
    def test_random_insert_delete_stays_balanced(self):
        rng = random.Random(3)
        t, ref = AVLTree(), set()
        for _ in range(3000):
            k = rng.randint(0, 1000)
            if rng.random() < 0.6:
                t.insert(k, str(k)); ref.add(k)
            else:
                self.assertEqual(t.delete(k), k in ref); ref.discard(k)
        self.assertTrue(t.is_balanced())
        self.assertEqual([k for k, _ in t.inorder()], sorted(ref))
        self.assertEqual([k for k, _ in t.inorder(reverse=True)], sorted(ref, reverse=True))
        self.assertEqual(len(t), len(ref))

    def test_height_is_logarithmic(self):
        t = AVLTree()
        for i in range(1023):                 # sorted input would make a plain BST a linked list
            t.insert(i, i)
        self.assertLessEqual(t.height, 11)
        self.assertGreater(t.rotations, 0)

    def test_range_min_max_find(self):
        t = AVLTree()
        for k in [5, 1, 9, 3, 7, 8, 2]:
            t.insert(k, k * 10)
        self.assertEqual(t.range(3, 8), [30, 50, 70, 80])
        self.assertEqual((t.min(), t.max()), (10, 90))
        self.assertEqual(t.find(7), 70)
        self.assertIsNone(t.find(4))


class TestTrie(unittest.TestCase):
    def test_prefix_and_remove(self):
        tr = Trie()
        for ident, name in enumerate(["Priya", "Prithvi", "Pranav", "Rahul", "priyanka"]):
            tr.insert(name, ident)
        self.assertEqual(tr.ids_with_prefix("pri")[0], {0, 1, 4})
        self.assertEqual(tr.ids_with_prefix("PRIYA")[0], {0, 4})
        self.assertEqual(tr.words_with_prefix("pr"), ["pranav", "prithvi", "priya", "priyanka"])
        nodes = tr.node_count
        tr.remove("priyanka", 4)
        self.assertEqual(tr.ids_with_prefix("priy")[0], {0})
        self.assertLess(tr.node_count, nodes)
        self.assertEqual(tr.ids_with_prefix("zz")[0], set())


class TestStackQueue(unittest.TestCase):
    def test_stack_lifo_and_limit(self):
        s = Stack(limit=3)
        for i in range(5):
            s.push(i)
        self.assertEqual(s.to_list(), [4, 3, 2])
        self.assertEqual(s.pop(), 4)
        self.assertEqual(len(s), 2)
        s.clear()
        with self.assertRaises(IndexError):
            s.pop()

    def test_circular_queue_overwrites_oldest(self):
        q = CircularQueue(3)
        for i in range(5):
            q.enqueue(i)
        self.assertEqual(q.to_list(newest_first=False), [2, 3, 4])
        self.assertEqual(q.dropped, 2)
        self.assertEqual(q.dequeue(), 2)
        q.enqueue(9)
        self.assertEqual(q.to_list(), [9, 4, 3])


class TestHeapAndSorting(unittest.TestCase):
    def test_heap_sorts(self):
        rng = random.Random(4)
        data = [rng.randint(0, 100) for _ in range(500)]
        h = BinaryHeap()
        for x in data:
            h.push(x)
        self.assertEqual([h.pop() for _ in range(len(data))], sorted(data))
        h2 = BinaryHeap.heapify(data)
        self.assertEqual(h2.peek(), min(data))

    def test_top_k(self):
        data = list(range(100))
        random.Random(5).shuffle(data)
        self.assertEqual(top_k(data, 5, score=lambda x: x), [99, 98, 97, 96, 95])
        self.assertEqual(top_k(data, 0, score=lambda x: x), [])

    def test_all_sorts_match_sorted(self):
        rng = random.Random(6)
        for n in (0, 1, 2, 7, 100, 333):
            data = [(rng.randint(0, 20), i) for i in range(n)]
            for name, fn in ALGORITHMS.items():
                for rev in (False, True):
                    out, st = fn(data, key=lambda x: x[0], reverse=rev)
                    self.assertEqual([x[0] for x in out], sorted([x[0] for x in data], reverse=rev), name)
                    if st["stable"]:           # equal keys keep their original order
                        self.assertEqual(out, sorted(data, key=lambda x: x[0], reverse=rev), name)

    def test_searches(self):
        data = list(range(0, 200, 2))
        self.assertEqual(linear_search(data, 50), (25, 26))
        idx, steps = binary_search(data, 50)
        self.assertEqual(idx, 25)
        self.assertLessEqual(steps, 7)
        self.assertEqual(binary_search(data, 51)[0], -1)
        self.assertEqual(lower_bound(data, 51), 26)


if __name__ == "__main__":
    unittest.main()
