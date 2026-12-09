# `suitshape3d:model` Symbol Guides

Pure domain model holding application metadata for SuitShape3D.

<!-- @before suitshape3d:model:Shape3DModel -->
`Shape3DModel` carries `appName`, `version`, and `description` with zero UI or I/O dependencies.
<!-- @after suitshape3d:model:Shape3DModel -->
```spec
local Shape3DModel is model: (appName: 'SuitShape3D', version: '0.1.0');
```
<!-- @end -->
