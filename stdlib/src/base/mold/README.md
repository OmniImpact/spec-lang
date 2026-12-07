# `base:mold`

Pure-Spec SPIR-V shader assembler, 3D matrix math, and procedural mesh generators for Vulkan rendering.

## Components

- [SpirvBuilder](SpirvBuilder.spec): Emits binary SPIR-V shader words and opcodes (`emitWord`, `emitOp`, `emitOp1`..`emitOp5`).
- [Mat4](Mat4.spec): 4x4 column-major transform matrices (`identity`, `perspective`, `lookAt`, `rotateY`, `mul`, `mulInto`).
- [SphereMesh](SphereMesh.spec) & [CubeMesh](CubeMesh.spec): Indexed 3D vertex/index mesh generators for `Vulkan` and `VulkanViewport`.

## Example

```spec
merge [[String]] is using: [
	['base', 'mold', [Mat4, CubeMesh]]
];

local Mat4 is model: Mat4():identity();
local Mat4 is view: Mat4():identity();
local Mat4 is mvp: model:mul(other: view);
mvp:destroy();
view:destroy();
model:destroy();
```
