# TheoJack

Terminal Blackjack game built on `base:theo` with bundled JSON rules, persisted options, and custom ASCII/Unicode card rendering.

## Highlights

- Enums (`Suit`, `Rank`, `CardStyle`, `GamePhase`, `RuleKind`) and `match ... when [ ... ]` dispatch.
- Full MVVM across 4 screens (`HomeFrame`, `GameFrame`, `OptionsFrame`, `RulesFrame`).

## Build, Run & Test

```bash
bin/specbuild examples/theojack/theojack.json
bin/theojack
bin/specunit --spec=bin/spec --tests=examples/theojack/tests
```
