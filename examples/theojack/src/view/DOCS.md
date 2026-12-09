# `theojack:view` Symbol Guides

Pure CIMV `base:theo` frames and card widget for TheoJack.

<!-- @before theojack:view:HomeFrame -->
`HomeFrame` renders the rotating hero `CardView`, main menu buttons, and About overlay driven by `IHomeCoordinator`.
<!-- @after theojack:view:HomeFrame -->
```spec
local HomeFrame is home: (coord: homeCoord);
```
<!-- @end -->

<!-- @before theojack:view:GameFrame -->
`GameFrame` renders the status bar, dealer/player `CardView` rows, action buttons with tooltips, and round/match result overlay driven by `IGameCoordinator`.
<!-- @after theojack:view:GameFrame -->
```spec
local GameFrame is game: (coord: gameCoord);
```
<!-- @end -->
