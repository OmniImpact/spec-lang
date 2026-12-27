# `base:tooling` — Spec Developer Tooling Standard Library

Pure-Spec backing APIs for building, installing, scaffolding, linting, testing, debugging, and analyzing Spec projects. The utilities in `utilities/` (`specbuild`, `specinit`, `specinstaller`, `specinstall-helper`, `speclint`, `specunit`, `speclsp`, `specdbg`, `spechook`, `spectoolkit`, and `specifide`) are frontends over these libraries (`specinstaller`, `spectoolkit`, and `specifide` are Suit GUI apps).

---

## Subpackages

| Package | Purpose | Primary Classes |
| :--- | :--- | :--- |
| `base:tooling:analysis` | Shared cross-file class/inheritance indexing | `ProjectSourceResolver`, `WorkspaceIndex` |
| `base:tooling:build` | Manifest loading, compilation, `SPECBNDL` packing, and clean | `BuildManifest`, `BuildRunner`, `BuildResult` |
| `base:tooling:init` | Application & library project scaffolding | `ProjectScaffolder`, `ScaffoldResult` |
| `base:tooling:install` | Cross-platform install/uninstall & elevated IPC helper engine | Used by `specinstaller` and `specinstall-helper` |
| `base:tooling:lint` | AST/source code-standards linter engine | `LintRunner`, `Linter`, `LintReport`, `LintFileResult`, `LintIssue`, `SourceMasker`, `FixApplier` |
| `base:tooling:lint:rules` | Built-in reflection-discovered lint rules (51 rules) | `CimvBoundaryRule`, `PureLayerCapabilityRule`, `UnwindGuardMismatchRule`, `TabIndentationRule`, `TemplateStringRule`, etc. |
| `base:tooling:unit` | Parallel test discovery & batch execution | `SpecUnitBatchRunner`, `SpecUnitBatchListener`, `SpecUnitSuiteWork`, `SpecUnitSuiteOutcome` |
| `base:tooling:lsp` | In-process diagnostics, hover, go-to-definition, completions & JSON-RPC server | `SpecLanguageService`, `LspProtocol`, `SpecLspServer` |
| `base:tooling:debug` | Pure-Spec DAP client driving `gdb -i dap` / `lldb-dap` (zero Python) | `DapClient`, `DapTransport`, `SpecValueFormatter`, `DapFrame`, `DapVariable`, `DapStopEvent` |

---

## Examples

### 1. Scaffold a Project (`base:tooling:init`)
```spec
local ScaffoldResult is res: ProjectScaffolder():scaffold(
	targetPath: '/tmp/my_app',
	isLib: false,
	force: false
);
if { res:ok } then {
	Output:line("Created {{res:manifestPath}}");
}
```

### 2. Build a Manifest (`base:tooling:build`)
```spec
local BuildResult is res: BuildRunner():build(
	manifestPath: 'examples/helloworld/helloworld.json',
	debug: false,
	quiet: true
);
if { res:ok } then {
	Output:line("Built {{res:outputPath}} ({{res:bundledCount}} bundled)");
}
```

### 3. Lint a Directory (`base:tooling:lint`)
```spec
local LintReport is report: LintRunner():lintDirectory(dir: 'examples/specterm/src');
Output:line("Warnings: {{report:totalWarnings()}}, Notices: {{report:totalNotices()}}");
```

### 4. Run Unit Test Suites (`base:tooling:unit`)
```spec
local SpecUnitBatchRunner is runner: ();
local Array of SpecUnitSuiteWork is suites: runner:discoverDefaultDirs(root: 'examples/specterm');
```

### 5. In-Process Semantic Analysis (`base:tooling:lsp`)
```spec
local SpecLanguageService is svc: ();
svc:workspaceRoot: '/path/to/repo';
local Array of String is diags: svc:openDocument(uri: 'file:///path/to/Main.spec', text: src);
local String is hoverMd: svc:hoverAt(uri: 'file:///path/to/Main.spec', line0: 10, char0: 14);
local Array of String is items: svc:completionsAt(uri: 'file:///path/to/Main.spec', line0: 10, char0: 15);
```

### 6. Debug a `--debug` Binary via DAP (`base:tooling:debug`)
```spec
local DapClient is client: ();
client:start();
client:initialize();
client:launch(program: '/tmp/app_dbg', args: Array());
client:setBreakpoints(file: 'src/Main.spec', lines: Array([15]));
client:configurationDone();
local DapStopEvent is ev: client:waitForStop(timeoutMs: 8000);
if { ev:stopped } then {
	local Array of DapFrame is frames: client:stackTrace(threadId: ev:threadId);
	Output:line("Stopped at {{frames:get(index: 0):file}}:{{frames:get(index: 0):line}}");
}
client:close();
```
