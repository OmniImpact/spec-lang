# `cleodbg:view` Symbol Guides

Pure CIMV `Cleo` terminal view for CleoDbg.

<!-- @before cleodbg:view:CleoDbgView:renderSnapshot -->
Constructs a framed `Cleo` layout containing **Status**, **Backtrace**, **Locals**, and **Output** sections from `ICleoDbgCoordinator` and flushes it to the terminal.
<!-- @after cleodbg:view:CleoDbgView:renderSnapshot -->
```spec
local CleoDbgView is view: (coord: coord);
view:renderSnapshot();
```
<!-- @end -->
