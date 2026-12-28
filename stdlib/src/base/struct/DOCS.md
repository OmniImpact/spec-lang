# `base:struct` Symbol Guides

Detailed examples for `Array`, `Map`, `List`, `Deque`, and `HashSet`.

---

## `Array` Examples

<!-- @before base:struct:Array:filter -->
Returns a new `Array of T` containing only elements for which `predicate` returns `true`.
<!-- @after base:struct:Array:filter -->
```spec
merge [[String]] is using: [
	['base', 'struct', Array]
];

local Array of Int is nums: Array([1, 2, 3, 4, 5, 6]);
local Array of Int is evens: nums:filter(predicate: local Function of Boolean(Int is n){
	return (n % 2) == 0;
});
```

<!-- @before base:struct:Array:map -->
Transforms each element via `transform` into a new `Array`.
<!-- @after base:struct:Array:map -->
```spec
merge [[String]] is using: [
	['base', 'struct', Array]
];

local Array of Int is nums: Array([1, 2, 3]);
local Array of String is labels: nums:map(transform: local Function of String(Int is n){
	return 'item-' . (n as String);
});
```

<!-- @before base:struct:Array:fold -->
Reduces all elements from left to right starting from `initial` using `accumulate`.
<!-- @after base:struct:Array:fold -->
```spec
merge [[String]] is using: [
	['base', 'struct', Array]
];

local Array of Int is nums: Array([10, 20, 30]);
local Any is total: nums:fold(initial: 0, accumulate: local Function of Int(Int is acc, Int is n){
	return acc + n;
});
```

<!-- @before base:struct:Array:find -->
Returns the first element matching `predicate`, or `default` if none match.
<!-- @after base:struct:Array:find -->
```spec
merge [[String]] is using: [
	['base', 'struct', Array]
];

local Array of String is tags: Array(['alpha', 'beta', 'gamma']);
local String is found: tags:find(
	predicate: local Function of Boolean(String is s){ return s:sStartsWith(prefix: 'b'); },
	default: ''
);
```

---

## `Map` Examples

<!-- @before base:struct:Map:getString -->
Typed lookup returning `default` if `key` is absent or not a `String` — eliminates null checks.
<!-- @after base:struct:Map:getString -->
```spec
merge [[String]] is using: [
	['base', 'struct', Map]
];

local Map[String, Any] is cfg: (table: ['host': 'localhost', 'port': 8080]);
local String is host: cfg:getString(key: 'host', default: '127.0.0.1');
local Int is port: cfg:getInt(key: 'port', default: 80);
```

<!-- @before base:struct:Map:each -->
Iterates over every `(key, value)` entry in the map.
<!-- @after base:struct:Map:each -->
```spec
merge [[String]] is using: [
	['base', 'struct', Map],
	['base', 'sys', as Output()]
];

local Map[String, Int] is scores: (table: ['alice': 10, 'bob': 15]);
scores:each(action: { (String is k, Int is v)
	line("{{k}}: {{v}}");
});
```

---

## `List`, `Deque` & `HashSet` Examples

<!-- @before base:struct:List:pushU32BE -->
Appends an unsigned 32-bit big-endian integer to a `List of Byte` buffer (useful for network/binary framing).
<!-- @after base:struct:List:pushU32BE -->
```spec
merge [[String]] is using: [
	['base', 'struct', List]
];

local List of Byte is frame: List(byteMode: true);
frame:pushU32BE(v: 1024);
local Int is decoded: frame:readU32BE(offset: 0, default: 0);
```

<!-- @before base:struct:Deque:pushFront -->
Inserts an element at the front of the double-ended queue in O(1) amortized time.
<!-- @after base:struct:Deque:pushFront -->
```spec
merge [[String]] is using: [
	['base', 'struct', Deque]
];

local Deque of String is q: Deque();
q:pushBack(item: 'second');
q:pushFront(item: 'first');
local String is head: q:popFront(default: '');
```

<!-- @before base:struct:HashSet:union -->
Returns a new `HashSet` containing all elements present in either set.
<!-- @after base:struct:HashSet:union -->
```spec
merge [[String]] is using: [
	['base', 'struct', HashSet]
];

local HashSet of String is a: HashSet();
a:add(item: 'spec');
local HashSet of String is b: HashSet();
b:add(item: 'suit');
local HashSet of String is combined: a:union(other: b);
```
<!-- @end -->

<!-- @before base:struct:Array -->
`Array of T` is Spec's primary dynamically-sized contiguous sequence, supporting O(1) indexed access (`get`, `set`), appending (`add`), insertion/removal (`insertAt`, `removeAt`), and functional transforms (`map`, `filter`, `reduce`, `any`, `all`).

Use `Array` for almost all ordered collections in Spec; initialize literals with `Array([1, 2, 3])` or `Array()`.
<!-- @after base:struct:Array -->
```spec
local Array of Int is nums: Array([1, 2, 3]);
nums:add(item: 4);
local Int is total: nums:length();
```

<!-- @before base:struct:List -->
`List of T` is Spec's lower-level generic sequence backing `Array` and byte buffers (`byteMode: true` for `List of Byte`). Use `List of Byte` for binary network/socket/audio I/O, and `Array of T` for general application lists.
<!-- @after base:struct:List -->
```spec
local List of Int is xs: [10, 20, 30];
local Int is first: xs:get(index: 0);
```

<!-- @before base:struct:Map -->
`Map[K: String, V]` is Spec's full-featured associative map built over [`Table`](Table.spec) (`[K: V]`), mapping keys to values in amortized O(1) time with rich collection helpers (`sortedKeys`, `eachSorted`, `mapValues`, `getOrPut`, `filter`, `any`, `count`, `values`, typed getters). Construct via `Map()` or `Map(table: ['key': value])`.

Use `[K: V]` (`Table`) for lightweight key-value literals and hot lookups, `Map` for rich transformations/sorted iteration, or [TreeMap] when keys must stay continuously ordered.
<!-- @after base:struct:Map -->
```spec
local Map[String, Int] is ages: (table: ['alice': 30, 'bob': 25]);
ages:set(key: 'carol', value: 28);
if { ages:has(key: 'alice') } then {
	local Int is a: ages:get(key: 'alice', default: 0);
}
```

<!-- @before base:struct:HashSet -->
`HashSet of T` stores unique elements with amortized O(1) membership tests (`add`, `has`, `remove`) plus set algebra (`union`, `intersection`, `difference`). Use `HashSet` for deduplication and visited sets in graph/directory crawls.
<!-- @after base:struct:HashSet -->
```spec
local HashSet of String is seen: HashSet();
seen:add(item: 'Spec.spec');
local Boolean is dup: seen:has(item: 'Spec.spec');
```

<!-- @before base:struct:TreeMap -->
`TreeMap[K: String, V]` is an ordered balanced-tree map keeping keys in sorted order (`firstKey`, `lastKey`, ordered iteration). Use `TreeMap` when you need deterministic sorted key traversal or range queries instead of hash order.
<!-- @after base:struct:TreeMap -->
```spec
local TreeMap[String, Int] is tm: TreeMap();
tm:set(key: 'z', value: 1);
tm:set(key: 'a', value: 2);
```

<!-- @before base:struct:TreeSet -->
`TreeSet of T` maintains a sorted set of unique elements with O(log n) `add`, `has`, `remove`, `min`, and `max`. Use `TreeSet` when you need both uniqueness and sorted order.
<!-- @after base:struct:TreeSet -->
```spec
local TreeSet of Int is ts: TreeSet();
ts:add(item: 30);
ts:add(item: 10);
```

<!-- @before base:struct:Stack -->
`Stack of T` is a Last-In, First-Out (LIFO) container (`push`, `pop`, `peek`, `isEmpty`). Use `Stack` for undo/redo stacks, expression evaluation, and iterative depth-first traversal.
<!-- @after base:struct:Stack -->
```spec
local Stack of String is st: Stack();
st:push(item: 'page1');
local String is top: st:pop(default: '');
```

<!-- @before base:struct:Deque -->
`Deque of T` is a double-ended queue supporting O(1) push and pop at both the front (`pushFront`, `popFront`) and back (`pushBack`, `popBack`). Use `Deque` for BFS work queues, sliding windows, and bounded history buffers.
<!-- @after base:struct:Deque -->
```spec
local Deque of Int is dq: Deque();
dq:pushBack(item: 2);
dq:pushFront(item: 1);
local Int is front: dq:popFront(default: 0);
```

<!-- @before base:struct:PriorityQueue -->
`PriorityQueue of T` is a binary heap (`maxHeap: false` by default for min-heap) returning the smallest (or largest) element first. Use `PriorityQueue` for task schedulers, Dijkstra shortest paths, and top-K ranking.
<!-- @after base:struct:PriorityQueue -->
```spec
local PriorityQueue of Int is pq: PriorityQueue(maxHeap: false);
pq:push(item: 5);
pq:push(item: 1);
local Int is smallest: pq:pop(default: 0); # 1
```

<!-- @before base:struct:Sort -->
`Sort` provides in-place sorting helpers for `Array of Int` (`sortInts`, `sortIntsDesc`, `ints`) and `Array of String` (`sortStrings`, `strings`).
<!-- @after base:struct:Sort -->
```spec
local Array of Int is vals: Array([3, 1, 2]);
Sort():sortInts(values: vals);
```

<!-- @before base:struct:Tree -->
`Tree of T` models a rooted general tree built from [TreeNode]s (`root`, `isEmpty`, traversal helpers). Use `Tree` for ASTs, scene graphs, and hierarchical menus.
<!-- @after base:struct:Tree -->
```spec
local Tree of String is t: Tree(rootValue: 'root');
```

<!-- @before base:struct:TreeNode -->
`TreeNode of T` represents one node in a [Tree], holding a value (`getValue`, `setValue`) and child [TreeNode]s.
<!-- @after base:struct:TreeNode -->
```spec
local TreeNode of String is n: TreeNode(value: 'leaf');
n:setValue(value: 'updated');
```
<!-- @end -->
