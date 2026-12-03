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
