# `base:cli`

Declarative command-line flag, option, and positional argument parsing.

## Key Types

- `Cli` — parses `CliArgs` into typed options (`getInt`, `getString`, `hasFlag`) and `positionals()`.
- `CliOption` — option specification.

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'cli', Cli]
];

local Cli is cli: Cli():parseOrExit();
local Int is port: cli:getInt(name: 'port', default: 8080);
local Array of String is files: cli:positionals();
```
