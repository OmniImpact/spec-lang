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

local Map of String to Any is cfg: ['host': 'localhost', 'port': 8080];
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

local Map of String to Int is scores: ['alice': 10, 'bob': 15];
scores:each(action: local Function(String is k, Int is v){
	line(k . ': ' . (v as String));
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
