# `base:math` Symbol Guides

Detailed examples for `Math` scalar, trigonometric, interpolation, and vector/matrix helpers.

<!-- @before base:math:Math:clamp -->
Clamps `val` into `[minVal, maxVal]` without manual branching.
<!-- @after base:math:Math:clamp -->
```spec
merge [[String]] is using: [
	['base', 'math', as Math()]
];

local Int is bounded: clamp(val: 140, minVal: 0, maxVal: 100);
local Float is unit: clamp01(val: 1.25);
```

<!-- @before base:math:Math:lerp -->
Linearly interpolates between `a` and `b` at normalized `t` in `[0.0, 1.0]`.
<!-- @after base:math:Math:lerp -->
```spec
merge [[String]] is using: [
	['base', 'math', as Math()]
];

local Float is mid: lerp(a: 10.0, b: 20.0, t: 0.5);
```

<!-- @before base:math:Math:atan2 -->
Computes the 2-argument arctangent in radians for `(y, x)`, handling all quadrants safely.
<!-- @after base:math:Math:atan2 -->
```spec
merge [[String]] is using: [
	['base', 'math', as Math()]
];

local Float is angleRad: atan2(y: 1.0, x: 1.0);
local Float is angleDeg: radToDeg(rad: angleRad);
local Float is dist: hypot(x: 3.0, y: 4.0);
```
<!-- @end -->

<!-- @before base:math:Vector:add -->
Performs element-wise vector operations (`add`, `sub`, `mul`, `scale`, `fma`) writing into a preallocated `out` `Vector`.
<!-- @after base:math:Vector:add -->
```spec
local Vector is a: Vector(length: 3, initial: 2.0);
local Vector is b: Vector(length: 3, initial: 5.0);
local Vector is out: Vector(length: 3, initial: 0.0);
a:add(other: b, out: out);
local Float is first: out:get(index: 0); # 7.0
a:destroy();
b:destroy();
out:destroy();
```

<!-- @before base:math:Matrix:identity -->
Constructs an `n x n` identity `Matrix` or loads row-major `Float` values via `Matrix:fromArray`.
<!-- @after base:math:Matrix:identity -->
```spec
local Matrix is id: Matrix:identity(size: 3);
local Float is diag: id:get(row: 1, col: 1); # 1.0
id:destroy();
```

<!-- @before base:math:Stats:average -->
Computes summary statistics (`sum`, `average`, `min`, `max`, `median`, `variance`, `stdDev`) over `Array of Int` or `Vector`.
<!-- @after base:math:Stats:average -->
```spec
local Stats is st: Stats();
local Array of Int is samples: Array([10, 20, 30, 40]);
local Float is avg: st:average(values: samples); # 25.0
local Float is sd: st:stdDev(values: samples);
```
<!-- @end -->

<!-- @before base:math:Math -->
`Math` provides scalar math functions (`sqrt`, `cbrt`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan2`, `floor`, `ceil`, `round`, `clamp`, `lerp`, `pow`, `log`) and conversions (`toInt`, `toFloat`).
<!-- @after base:math:Math -->
```spec
local Float is hyp: sqrt(value: 9.0 + 16.0); # 5.0
local Float is mid: lerp(a: 0.0, b: 100.0, t: 0.25);
```

<!-- @before base:math:Vector -->
`Vector` is a manually-backed contiguous `Float` vector (`length`, `get`, `set`, `fill`, `add`, `sub`, `mul`, `scale`, `fma`, `dot`) suitable for SIMD-accelerated linear algebra. Call `destroy()` when finished.
<!-- @after base:math:Vector -->
```spec
local Vector is v: Vector(length: 4, initial: 1.0);
v:set(index: 0, value: 3.0);
v:destroy();
```

<!-- @before base:math:Matrix -->
`Matrix` is a row-major `rows x cols` floating-point matrix (`Matrix:zeros`, `Matrix:identity`, `Matrix:fromArray`, `get`, `set`, `mul`). Call `destroy()` to release native storage.
<!-- @after base:math:Matrix -->
```spec
local Matrix is m: Matrix:zeros(rows: 2, cols: 2);
m:setIdentity();
m:destroy();
```

<!-- @before base:math:Stats -->
`Stats` computes descriptive statistics (`sum`, `average`, `min`, `max`, `median`, `variance`, `stdDev`) over `Array of Int` or [Vector] datasets.
<!-- @after base:math:Stats -->
```spec
local Float is m: Stats():median(values: Array([3, 1, 9, 5]));
```
<!-- @end -->
