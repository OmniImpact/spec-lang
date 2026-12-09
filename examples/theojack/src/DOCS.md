# `theojack` Symbol Guides

Composition root and screen-stack router for the TheoJack terminal Blackjack game.

<!-- @before theojack:TheoJack -->
`TheoJack` initializes `OptionsStorage`, `HomeCoordinator`, and `TheoScreen` with `HomeFrame`, wiring navigation between Play (`GameFrame`), Rules (`RulesFrame`), and Options (`OptionsFrame`) via first-class method references.
<!-- @after theojack:TheoJack -->
```bash
bin/specbuild examples/theojack/theojack.json
bin/theojack
```
<!-- @end -->
