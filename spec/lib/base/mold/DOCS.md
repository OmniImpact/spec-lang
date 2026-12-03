# `base:mold` Symbol Guides

<!-- @before base:mold:Mat4:perspective -->
Builds a 4x4 perspective projection matrix for Vulkan/3D viewports.
<!-- @after base:mold:Mat4:perspective -->
```spec
merge [[String]] is using: [
	['base', 'mold', Mat4]
];

local Mat4 is proj: Mat4():perspective(fovRad: 1.047, aspect: 1.777, nearZ: 0.1, farZ: 100.0);
local Mat4 is model: Mat4():translate(tx: 0.0, ty: 0.0, tz: -4.0);
local Mat4 is mvp: proj:mul(other: model);
```
<!-- @end -->
