# `base:cli` Symbol Guides

<!-- @before base:cli:Cli:parseOrExit -->
Parses command-line arguments against `cli.json` (or an inline schema) and exits cleanly with formatted `--help` output on invalid flags.
<!-- @after base:cli:Cli:parseOrExit -->
```spec
merge [[String]] is using: [
	['base', 'cli', Cli]
];

local Cli is cli: Cli():parseOrExit();
local String is dir: cli:getString(name: 'dir', default: '.');
local Int is limit: cli:getInt(name: 'limit', default: 50);
local Boolean is verbose: cli:getBool(name: 'verbose');
```
<!-- @end -->

<!-- @before base:cli:Cli:loadSchema -->
Loads a JSON CLI option schema at runtime, parses command-line arguments, and queries typed flags via `has`, `getString`, and `getInt`.
<!-- @after base:cli:Cli:loadSchema -->
```spec
local Cli is cli: Cli();
cli:loadSchema(jsonText: '{"name":"demo","options":[{"name":"port","short":"p","type":"int","default":"8080"}]}');
if({ cli:parse(rawArgs: Array(['--port', '9000'])) }, {
	local Int is port: cli:getInt(name: 'port', default: 8080);
});
```

<!-- @before base:cli:Cli:formatHelp -->
Renders the formatted `--help` usage banner and option table from the loaded CLI schema.
<!-- @after base:cli:Cli:formatHelp -->
```spec
local Cli is cli: Cli();
local String is helpText: cli:formatHelp();
```
<!-- @end -->

<!-- @before base:cli:Cli -->
`Cli` loads a declarative `cli.json` schema (`loadSchema`), parses process arguments (`parse`, `parseOrExit`), prints `--help` / `--version`, and provides typed flag accessors (`has`, `getString`, `getInt`).
<!-- @after base:cli:Cli -->
```spec
local Cli is cli: Cli();
```

<!-- @before base:cli:CliOption -->
`CliOption` models a single declared flag or positional option in a [Cli] schema (`name`, `short`, `type`, `default`, `canonicalKey()`).
<!-- @after base:cli:CliOption -->
```spec
local CliOption is opt: CliOption();
```
<!-- @end -->
