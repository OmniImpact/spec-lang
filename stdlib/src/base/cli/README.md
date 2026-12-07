# `base:cli`

Schema-driven command-line argument parser, help formatter, and flag accessor for Spec CLI tools.

## Components

- [Cli](Cli.spec): Loads a declarative `cli.json` schema (`loadSchema` or bundled `bundlePath`), parses `Process:rawArgs()` (`parse` / `parseOrExit`), formats `--help` (`formatHelp` / `printHelp`), and exposes typed getters (`has`, `getString`, `getInt`).
- [CliOption](CliOption.spec): Models an individual flag or positional parameter definition.

## Example

```spec
merge [[String]] is using: [
	['base', 'cli', Cli]
];

local Cli is cli: Cli();
cli:loadSchema(jsonText: '{"name":"mytool","options":[{"name":"verbose","short":"v","type":"bool"}]}');
if({ cli:parse(rawArgs: Array(['--verbose'])) }, {
	local Boolean is verbose: cli:has(name: 'verbose');
});
```
