# `base:mold`

3D linear algebra, procedural meshes, and SPIR-V shader builder helpers for Vulkan rendering in [`VulkanViewport`](../scrap/VulkanViewport.spec).

> Related guides: [Math (`base:math`)](../math/README.md) · [Suit2 (`base:suit`)](../suit/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Mat4`](Mat4.spec) — 4x4 column-major transform matrix (`identity`, `translate`, `rotateX`/`Y`/`Z`, `perspective`, `mul`, `packF32`).
- [`CubeMesh`](CubeMesh.spec) & [`SphereMesh`](SphereMesh.spec) — Procedural 3D vertex/index mesh generators.
- [`SpirvBuilder`](SpirvBuilder.spec) — Programmatic SPIR-V shader module assembler.
