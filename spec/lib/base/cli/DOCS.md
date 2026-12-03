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
