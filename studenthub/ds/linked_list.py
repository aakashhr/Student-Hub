"""Singly linked list, used as the chain of each bucket in the HashTable."""


class Node:
    __slots__ = ("key", "value", "next")

    def __init__(self, key, value, nxt=None):
        self.key = key
        self.value = value
        self.next = nxt


class LinkedList:
    def __init__(self):
        self.head = None
        self.size = 0

    def __len__(self):
        return self.size

    def __iter__(self):
        node = self.head
        while node:
            yield node
            node = node.next

    def find(self, key):
        """Returns (node, steps). O(length of the chain)."""
        steps = 0
        node = self.head
        while node:
            steps += 1
            if node.key == key:
                return node, steps
            node = node.next
        return None, steps

    def push_front(self, key, value):
        self.head = Node(key, value, self.head)
        self.size += 1

    def remove(self, key):
        prev, node = None, self.head
        while node:
            if node.key == key:
                if prev:
                    prev.next = node.next
                else:
                    self.head = node.next
                self.size -= 1
                return node
            prev, node = node, node.next
        return None

    def keys(self):
        return [n.key for n in self]
