# TheoJack (`examples/theojack`)

Terminal Blackjack game built on `base:theo` with bundled JSON rules, persisted options, and custom ASCII/Unicode card rendering.

## Architecture (CIMV)

- **Composition Root ([src/TheoJack.spec](src/TheoJack.spec)):** Parses CLI flags (`cli.json`) and routes `TheoScreen` navigation across the four screens.
- **Model ([src/model/](src/model/)):** `BlackjackGame`, `Deck`, `Hand`, `Card`, `RuleItem`, and `Enum`s (`Suit`, `Rank`, `CardStyle`, `GamePhase`, `RuleKind`).
- **Interfaces ([src/coordinator/interfaces/](src/coordinator/interfaces/)):** `IHomeCoordinator`, `IGameCoordinator`, `IOptionsCoordinator`, `IRulesCoordinator` hoisted into their respective frames.
- **Coordinators ([src/coordinator/](src/coordinator/)):** `HomeCoordinator`, `GameCoordinator`, `OptionsCoordinator`, `RulesCoordinator`.
- **Views ([src/view/](src/view/)):** `HomeFrame`, `GameFrame`, `OptionsFrame`, `RulesFrame`, and `CardView`.
- **Utilities ([src/util/](src/util/)):** `HomeStrings` (`held` constants), `OptionsStorage` (`~/.config/theojack/options.json`), and `RulesLoader` (bundled `rules.json`).

## Build & Test

```bash
bin/specbuild examples/theojack/theojack.json
bin/specunit -t examples/theojack/tests
bin/speclint -t examples/theojack/src -t examples/theojack/tests
```

## Usage & Controls

```bash
bin/theojack
bin/theojack --help
```

### Home Screen
- **Arrow keys / Tab:** Move focus between `Play`, `Rules`, `Options`, `About`, and `Quit`
- **`Ctrl+P` / `Ctrl+R` / `Ctrl+O` / `Ctrl+A`:** Open Play, Rules, Options, or About
- **`Esc` / `q` / `Ctrl+Q`:** Quit

### Gameplay Screen
- **Betting phase:** `-$10`, `+$10`, and `Deal` (`Ctrl+D`)
- **Player turn:** `Hit` (`Ctrl+H`), `Stand` (`Ctrl+S`), and `Double` (`Ctrl+B`, when eligible)
- **`Esc` / `Ctrl+Q`:** Return to Home screen

### Options & Rules
- **Options:** Choose `Card Style` (`Wireframe`, `Black`, `White`, `Metallic`), `Starting Bankroll`, and `Rounds` (`5`, `10`, `20`, `50`); `Ctrl+S` saves, `Ctrl+C` / `Esc` cancels.
- **Rules:** Scroll with arrow keys; `d` / `Ctrl+D` / `Esc` returns Home.
