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

<!-- @before base:mold:SpirvBuilder:emitOp -->
Emits SPIR-V words and typed opcodes (`emitWord`, `emitOp`, `emitOp1`..`emitOp5`) into an executable compute/graphics shader module.
<!-- @after base:mold:SpirvBuilder:emitOp -->
```spec
local SpirvBuilder is spv: SpirvBuilder();
spv:emitOp2(op: 17, a: 1, b: 0); # OpCapability Shader
```

<!-- @before base:mold:Mat4:mul -->
Multiplies two 4x4 column-major matrices (`mul` or zero-allocation `mulInto`) and frees native storage via `destroy()`.
<!-- @after base:mold:Mat4:mul -->
```spec
local Mat4 is a: Mat4():identity();
local Mat4 is b: Mat4():identity();
local Mat4 is prod: a:mul(other: b);
prod:destroy();
a:destroy();
b:destroy();
```
<!-- @end -->

<!-- @before base:mold:SpirvBuilder -->
`SpirvBuilder` emits binary SPIR-V shader modules word-by-word (`emitWord`, `emitOp`, `emitOp1`..`emitOp5`) directly in Spec for `Vulkan` / `VulkanViewport`.
<!-- @after base:mold:SpirvBuilder -->
```spec
local SpirvBuilder is sb: SpirvBuilder();
```

<!-- @before base:mold:Mat4 -->
`Mat4` is a 4x4 column-major 3D transform matrix (`identity`, `perspective`, `lookAt`, `rotateY`, `mul`, `mulInto`) for GPU uniforms. Call `destroy()` when done.
<!-- @after base:mold:Mat4 -->
```spec
local Mat4 is m: Mat4():identity();
m:destroy();
```

<!-- @before base:mold:SphereMesh -->
`SphereMesh` procedurally generates indexed UV-sphere vertex and index buffers for 3D Vulkan demos and `VulkanViewport`.
<!-- @after base:mold:SphereMesh -->
```spec
local SphereMesh is sph: SphereMesh();
```

<!-- @before base:mold:CubeMesh -->
`CubeMesh` procedurally generates indexed unit-cube vertex and index buffers with normals for 3D Vulkan rendering.
<!-- @after base:mold:CubeMesh -->
```spec
local CubeMesh is cube: CubeMesh();
```
<!-- @end -->
