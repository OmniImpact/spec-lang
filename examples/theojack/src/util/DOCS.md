# `theojack:util` Symbol Guides

Centralized UI strings, bundled `rules.json` loader, and persisted `options.json` storage adapter.

<!-- @before theojack:util:OptionsStorage -->
`OptionsStorage` reads and writes user preferences (`cardStyle`, `startingAmount`, `numRounds`) in `~/.config/theojack/options.json` (or a custom `filePath` in tests).
<!-- @after theojack:util:OptionsStorage -->
```spec
local OptionsStorage is storage: ();
storage:save(style: CardStyle:METALLIC, startingAmount: 1000, numRounds: 20);
```
<!-- @end -->
