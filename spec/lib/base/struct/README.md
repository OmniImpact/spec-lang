# `base:struct`

Generic, growable, never-null collections, trees, and sorting utilities.

## Key Types

- `List` (`[T]`) — lightweight growable list (`push`, `get`, `set`, `pop`, `length`, `clear`, `join`, `each`, `map`, `filter`, `fold`, plus `List of Byte` binary helpers `appendBytes`, `pushU16BE/U32BE/U32LE`, `readU16BE/U32BE/U32LE`).
- `Array` — dynamic array with `add`, `get(index:, default:)`, `set`, `removeAt`, `slice`, `pop(default:)`, `each(action:)`, `map(transform:)`, `filter(predicate:)`, `fold(initial:, accumulate:)`, `count(predicate:)`, `any(predicate:)`.
- `Map` — hash map (`[:]`, `['k': v]`) with typed `getString`/`getInt`/`getFloat`/`getBool`, `get(key:, default:)`, `set`, `has`, `remove`, `keys`, `each`, `filter`, `any`, `count`.
- `Deque`, `Stack`, `HashSet`, `PriorityQueue`, `Tree`, `TreeNode`, `TreeMap`, `TreeSet`, `Sort`.

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'struct', [Array, Map]]
];

local Array of Int is nums: [1, 2, 3, 4];
local Array of Int is evens: nums:filter(predicate: local Function of Boolean(Int is n){ n % 2 == 0 });
local Int is sum: evens:fold(initial: 0, accumulate: local Function of Int(Int is acc, Int is n){ acc + n });

local Map of String to Int is counts: ['apples': 2, 'oranges': 5];
local Int is apples: counts:getInt(key: 'apples', default: 0);
```
