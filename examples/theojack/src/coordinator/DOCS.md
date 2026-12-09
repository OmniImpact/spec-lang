# `theojack:coordinator` Symbol Guides

CIMV Coordinators managing TheoJack's home menu, Blackjack gameplay, options persistence, and rules loading.

<!-- @before theojack:coordinator:GameCoordinator -->
`GameCoordinator` wraps `BlackjackGame` state, betting/play actions (`betDown`, `betUp`, `deal`, `hit`, `stand`, `doubleDown`, `advanceFromResult`), and formatted status/score strings for `IGameCoordinator`.
<!-- @after theojack:coordinator:GameCoordinator -->
```spec
local GameCoordinator is gCoord: (startingAmount: 500, maxRounds: 10, cardStyle: CardStyle:BLACK);
gCoord:betUp();
gCoord:deal();
```
<!-- @end -->

<!-- @before theojack:coordinator:HomeCoordinator -->
`HomeCoordinator` manages hero card rotation (`onTick`), active `CardStyle` (`EnumEmitter`), About overlay visibility (`BoolEmitter`), and screen navigation callbacks.
<!-- @after theojack:coordinator:HomeCoordinator -->
```spec
local HomeCoordinator is hCoord: (initialStyle: CardStyle:WIREFRAME);
hCoord:openAbout();
```
<!-- @end -->

<!-- @before theojack:coordinator:OptionsCoordinator -->
`OptionsCoordinator` holds pending `CardStyle`, bankroll, and round-count emitters and persists updates via `OptionsStorage` on `save()`.
<!-- @after theojack:coordinator:OptionsCoordinator -->
```spec
local OptionsCoordinator is oCoord: (initialStyle: CardStyle:WIREFRAME, initialAmount: 500, initialRounds: 10);
oCoord:selectStyleByName(name: 'Metallic');
oCoord:save();
```
<!-- @end -->
