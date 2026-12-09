# `suitshape3d:view` Symbol Guides

Pure CIMV `SuitView` classes for SuitShape3D.

<!-- @before suitshape3d:view:Shape3DView -->
`Shape3DView` composes `MenuBar`, `VulkanViewport`, `Bar`, and `AboutDialog` bound to `IShape3DCoordinator`, wiring all menu actions via first-class method references.
<!-- @after suitshape3d:view:Shape3DView -->
```spec
SuitApp(title: 'SuitShape3D'):setRootView(view: Shape3DView(coord: coord)):run();
```
<!-- @end -->
