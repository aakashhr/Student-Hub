# Benchmark on 10,000 students

| Task | Simple way | Time (µs) | StudentHub way | Time (µs) | Faster |
|---|---|---:|---|---:|---:|
| Find one student by roll number | linear search (array) | 205.3 | hash table | 1.11 | 186× |
| Find one student by roll number | linear search (array) | 205.3 | binary search (sorted array) | 1.65 | 125× |
| Students with CGPA 8.0 to 8.5 | scan every record | 18,511.0 | AVL tree range query | 84.79 | 218× |
| Names starting with "pri" | scan every name | 2,708.3 | trie prefix lookup | 2.37 | 1,142× |
| Top 10 by CGPA | sort everyone (merge sort) | 651,556.5 | heap top-k | 56,533.05 | 12× |

## Sorting by CGPA

| Algorithm | n | Comparisons | Time (ms) | Complexity |
|---|---:|---:|---:|---|
| Merge sort | 10,000 | 120,447 | 695.3 | O(n log n) |
| Quick sort | 10,000 | 173,446 | 856.4 | O(n log n) avg, O(n²) worst |
| Heap sort | 10,000 | 235,362 | 1,401.3 | O(n log n) |
| Insertion sort | 2,000 | 976,396 | 5,246.2 | O(n²) |

Hash table: 16,384 buckets, load factor 0.61, longest chain 5. AVL tree height 16 for 10,000 nodes. Dynamic array capacity 16,384 after 12 resizes.

Insertion sort is O(n²), so it was run on the first 2,000 students only.
