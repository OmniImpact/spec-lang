# `base:struct`

Generic, growable, never-null collections, trees, and sorting utilities. All containers use explicit default fallbacks or [`Result`](../core/Result.spec) rather than returning `null`, and stay lock-free on their owning thread — wrap in `||T||` (e.g. `||Array of T||`, `||[T]||`, `||Map[K, V]||`) for cross-thread mutable sharing or `<<T>>` for concurrent read-only sharing.

> Related guides: [Language Guide: Collections](../../../../docs/language/README.md) · [Core Types (`base:core`)](../core/README.md) · [Data Serialization (`base:data`)](../data/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Sequence & Associative Collections

- [`List`](List.spec) (`[T]`) — Lightweight growable list (`push`, `get`, `set`, `pop`, `length`, `clear`, `each`), plus `List of Byte` binary helpers (`appendBytes`, `pushU16BE` / `pushU32BE` / `pushU32LE`, `readU16BE` / `readU32BE` / `readU32LE`).
- [`Array`](Array.spec) — Dynamic generic array (`[a, b, c]`) with `add`, `get(index:, default:)`, `set`, `removeAt`, `slice`, `pop(default:)`, `each`, `map`, `filter`, `fold`, `count`, `any`, `all`, `none`, `find`, `take`, `drop`, `reverse`.
- [`Table`](Table.spec) (`[K: V]`) — Lean open-addressing hash table (`['k': v]`, `Table()`, `t['k']`, `get`, `getChecked`, `set`, `update`, `has`, `remove`, `keys() -> [K]`, `each`, `merge`, `clear`, `freeze`).
- [`Map`](Map.spec) (`Map[K: String, V]`) — Full-featured associative map composed over `Table` (`Map()`, `Map(table: ['k': v])`, `toTable()`, `m['k']`) with typed fallbacks (`getString`, `getInt`, `getFloat`, `getBool`), `getOrPut`, `sortedKeys`, `eachSorted`, `mapValues`, `values`, `filter`, `any`, `count`.

## Queues, Sets, Trees & Sorting

- [`Deque`](Deque.spec) — Double-ended queue with fast `pushFront`/`pushBack`/`popFront`/`popBack`.
- [`Stack`](Stack.spec) — Last-in, first-out stack (`push`, `pop`, `peek`).
- [`HashSet`](HashSet.spec) — Hash-backed unique element set (`add`, `has`, `remove`, `values`).
- [`PriorityQueue`](PriorityQueue.spec) — Binary heap priority queue with custom comparator.
- [`Tree`](Tree.spec), [`TreeNode`](TreeNode.spec), [`TreeMap`](TreeMap.spec), [`TreeSet`](TreeSet.spec) — Ordered tree containers for sorted iteration and range queries.
- [`Sort`](Sort.spec) — Generic in-place sorting utilities (`sort`, custom comparators).

---

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'struct', [Array, Map, HashSet]]
];

local Array of Int is nums: Array([1, 2, 3, 4, 5, 6]);
local Array of Int is evens: nums:filter(predicate: { (Int is n) of Boolean n % 2 == 0 });
local Int is sum: evens:fold(initial: 0, accumulate: { (Int is acc, Int is n) of Int acc + n });

local [String: Int] is counts: ['apples': 2, 'oranges': 5];
local Map[String, Int] is richCounts: (table: counts);
local Int is apples: richCounts:getInt(key: 'apples', default: 0);
```
