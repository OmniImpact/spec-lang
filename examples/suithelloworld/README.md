# Suit Hello World

Minimal Suit2 GUI "Hello World" example structured with clean MVVM (`model` -> `viewmodel` -> `view` -> composition root), a bundled SVG app icon, and a `specunit` test suite.

## Features

- Opens a Suit2 window (`SuitApp`) with a bundled SVG icon (`resources/icons/app-icon.svg`).
- Centers a `Button` reading `"You have Clicked me 0 times."` and increments the counter on each click via reactive `TextEmitter` binding.
- Supports `--duration-ms <ms>` for headless/automated smoke runs.

## Build & Run

```bash
bin/specbuild examples/suithelloworld/suithelloworld.json
bin/suithelloworld
```

## Test

```bash
bin/specunit --spec=bin/spec --tests=examples/suithelloworld/tests
```
