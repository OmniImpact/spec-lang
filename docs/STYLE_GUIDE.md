# Spec Code Style & SpecDoc Documentation Guide

[Documentation](README.md) > **Code Style & SpecDoc Guide**

This document establishes the official code style conventions, architectural idioms, and the **SpecDoc** documentation standard for the Spec programming language.

---

## Table of Contents

1. [Core Design Principles](#1-core-design-principles)
2. [Code Formatting & Layout](#2-code-formatting--layout)
   - [Indentation: Tabs Exclusively](#indentation-tabs-exclusively)
   - [Brace Placement (OTBS)](#brace-placement-otbs)
   - [Whitespace & Blank Lines](#whitespace--blank-lines)
   - [Line Endings](#line-endings)
3. [Naming Conventions](#3-naming-conventions)
4. [Language Idioms & Syntax](#4-language-idioms--syntax)
   - [Method & Field Declarations](#method--field-declarations)
   - [Typed Function Signatures & Method References](#typed-function-signatures--method-references)
   - [String Interpolation & Concatenation](#string-interpolation--concatenation)
   - [The "Never Null" Principle](#the-never-null-principle)
   - [Modern Control Flow & Decoupled Iteration](#modern-control-flow--decoupled-iteration)
   - [Imports & Package Structure](#imports--package-structure)
   - [Architecture & API Design](#architecture--api-design)
5. [SpecDoc Documentation Standard](#5-specdoc-documentation-standard)
   - [Comment Delimiters (`##` and `#!`)](#comment-delimiters--and-)
   - [Doc Comment Structure](#doc-comment-structure)
   - [Standard SpecDoc Tags](#standard-specdoc-tags)
   - [Cross-Referencing](#cross-referencing)
   - [SpecDoc Example](#specdoc-example)
6. [Tooling & Linter Enforcement](#6-tooling--linter-enforcement)

---

## 1. Core Design Principles

1. **Minimalist Grammar**: Spec relies on only **9 keywords** (`local`, `contained`, `replace`, `merge`, `held`, `is`, `as`, `of`, `return`) and core primitive types (`Int`, `Int8`–`Int128`, `ISize`, `Byte`/`UInt8`–`UInt128`, `USize`, `Float`/`Float32`, `Boolean`, `Rune`, `RawPtr`, `Void`, `String`, `Function`, `Any`). Declaration headers (`Any`, `Object`, `Class`, `Partial`, `Interface`, `Enum`) are types enforced by the default `specobj` compiler plugin (`plugins/specobj/`), and control flow (`if`, `unless`, `match`, `while`, `repeat`, `until`, `times`, `range`, `downto`) is served as `as Function` library methods on standard providers (`Conditional`, `Loops`), inlined to zero-allocation native LLVM IR basic blocks by the compiler.
2. **Never Null**: Null does not exist in Spec grammar or runtime. Every potentially fallible lookup, query, or extraction accepts a caller-provided `default` fallback or returns an empty representation.
3. **Decoupled Iteration & Modern Control Flow**: Spec has no primitive `while`, `for`, `if`, or `break` keywords. Iteration and branching are provided by `Loops` and `Conditional` in `base:sys`, merged directly into scope with `as` (`['base', 'sys', as Loops()]`, `['base', 'sys', as Conditional()]`).
4. **Declarative & English-Like**: Code reads as explicit statements of intent: `local String is name: "Hero";`, `Function of Boolean is isAlive()`.

---

## 2. Code Formatting & Layout

### Indentation: Tabs Exclusively
* **Mandatory Rule**: All `.spec` files must use **hard tabs (`\t`)** for indentation.
* Exactly **one tab** per nesting level.
* Space-based indentation is rejected by the linter (`bin/speclint path/to/file.spec`).
* Keep lines at or under **160 characters** and methods at or under **120 lines** (enforced by `speclint`).

```spec
# Correct (Tabs)
Class is Player{
	local Int is health: 100;

	replace Function of Boolean is isAlive(){
		return health > 0;
	}
}
```

### Brace Placement (OTBS)
Spec follows the **One True Brace Style (OTBS)**:
* Opening braces `{` sit on the **same line** as the declaration, following the class name, method signature, or control structure:
  ```spec
  Class is Player{
  replace Function is takeDamage(Int is amount){
  if { amount > 0 } then {
  ```
* Closing braces `}` sit on their **own line**, aligned with the indentation of the enclosing construct.

### Whitespace & Blank Lines
* **Between Members**: Separate fields, methods, and nested classes with exactly **one blank line**.
* **Colon Spacing**:
  * In variable and field declarations, place a space after the colon: `local Int is count: 0;`
  * In assignments, place a space after the colon: `:count: count + 1;`
  * In method calls, place a space after argument colons: `parser:peekAhead(offset: 1);`
* **Parentheses & Brackets**: No space directly inside parentheses or brackets: `add(item: 42)`, `[1, 2, 3]`.

### Line Endings
* All files must use **LF (`\n`)** line endings. (Configured in `.gitattributes`).

---

## 3. Naming Conventions

| Entity | Casing | Examples | Notes |
|---|---|---|---|
| **Classes & Types** | `PascalCase` | `Player`, `SourceLocation`, `Conditional` | Distinct from primitive keywords |
| **Methods** | `camelCase` | `parseClass()`, `isAlive()`, `heldIndexOf()` | Action-oriented verbs |
| **Fields** | `camelCase` | `health`, `stringValue`, `params` | Direct nouns describing state |
| **Local Variables** | `camelCase` | `playerClass`, `numExpr`, `tokenList` | Clear, expressive names |
| **Parameters** | `camelCase` | `source`, `defaultVal`, `maxCount` | Required or named arguments |
| **Packages / Modules** | `lowercase` | `base:struct:Array`, `base:sys:Process` | Hierarchical namespace segments |
| **Enum / AST / Token Variants** | `UPPERCASE` or `PascalCase` | `TokenKind:KEYWORD`, `Statement:VarDecl` | Typed `Enum` variants |

---

## 4. Language Idioms & Syntax

### Method & Field Declarations
* Modifiers precede the type signature:
  ```spec
  # Void method (procedure)
  replace Function is init(String is name){
  	:name: name;
  }

  # Typed return method
  Function of String is getName(){
  	return name;
  }
  ```
* Omit a leading `:` on self-fields and self-methods unless shadowed by a local variable or parameter (`speclint` flags unnecessary leading `:`).
* Omit trivial `init` overrides that only assign parameters to same-named fields when the inherited `Class:init(Map[String, Any] is *args)` named-field constructor suffices.
* Prefer constructor shorthand (`Map()`, `Point(x: 1, y: 2)`) and target-typed shorthand (`local Map[String, Int] is m: ();`) over `Type:init(...)` calls.

### Typed Function Signatures & Method References
* Declare callback parameters, fields, and locals with explicit parameter signatures (`Function()`, `Function(InputEvent)`, `Function of Boolean(String, Int)`) rather than bare `Function` whenever the call signature is known. This enables compile-time arity/type checking and overload disambiguation.
* Prefer **first-class method references** (`vm:onAppInput`, `handleClick`, `Math:clamp`, `Point:init`) over redundant forwarding closures (`local Function(InputEvent is ev){ vm:onAppInput(ev: ev); }`).

### String Interpolation & Concatenation
* Prefer **double-quoted template strings (`"...{{expr}}..."`)** when combining text literals with expressions (enforced by `speclint`'s `TemplateStringRule`):
  ```spec
  line("Player {{name}} has {{health}} HP");
  ```
* Use the **dot operator (`.`)** when joining two dynamic string expressions (`prefix . suffix`).

### The "Never Null" Principle
Every API that retrieves an item by index, key, or path must require a fallback `default` argument. Optional values use union types (`MyType | Nothing`) and must be narrowed before accessing members or method references:
```spec
# Correct: Requires explicit fallback
local String is first: list:get(index: 0, default: "");
local String is host: config:getString(key: "host", default: "localhost");
local String is content: fileRead(path: "save.dat", default: "");
```

### Modern Control Flow & Decoupled Iteration
Control flow and iteration are provided by standard library providers merged into scope via `as`:
```spec
replace [[String]] is using: [
	['base', 'sys', as Conditional()],
	['base', 'sys', as Loops()]
];
```

#### Conditionals & Matching
* Prefer **infix notation** for `as Function` control flow (`if { cond } then { ... }`, `if { cond } then { ... } else if { ... } then { ... } else { ... }`, `unless { cond } then { ... }`, `try { ... } guard { (SpecError is err) ... }`).
* Prefer target-typed shorthand initializers (`Type is x: ()`, `Type is x: (k: v)`) over repeating the type name (`Type is x: Type(k: v)`).
* Prefer infix `match [ ... ]` over deeply nested if-else ladders:
  ```spec
  match [
  	{ score >= 90 }: { line("Grade A"); },
  	{ score >= 80 }: { line("Grade B"); },
  	else:            { line("Grade C or lower"); }
  ]
  ```
* For variant enums and value switching, use `match val when [ ... ]` (with optional `default { ... }`).

#### Iteration
* Use bare `while` for stateful iteration:
  ```spec
  local Int is i: 0;
  while { i < 10 } {
  	line("Count: {{i}}");
  	i++;
  }
  ```
* Use `repeat`, `times`, `range`, `downto`, `rangeStep`, `each`, and `forever` in infix form:
  ```spec
  repeat 10 {
  	line("Tick");
  }
  ```
* Complex asynchronous or decoupled loop lifecycles extend `base:iterator:Loop` and execute via `Loops:run(loop:, control:)`.

### Imports & Package Structure
* Declare `using` at the top of the primary class definition:
  ```spec
  Class is MyModule{

  	replace [[String]] is using: [
  		['base', 'sys', as Output()],
  		['base', 'struct', Array]
  	];

  	...
  }
  ```
  Each entry is pure package segments plus the class to load; an entry
  ending at the package imports the whole package.
* **One Primary Class Per File**: The primary class name must match the file name (e.g. `stdlib/src/base/sys/SourceLocation.spec` defines `Class is SourceLocation`). The declared namespace — not the directory — is what makes the file's package.

### Architecture & API Design
* Follow **[ARCHITECTURE-SPEC.md](../ARCHITECTURE-SPEC.md)** for all software architecture decisions:
  * **Applications** (GUI, TUI, CLI, services) follow **CIMV** (Coordinator–Interface–Model–View): hoist cohesive Interfaces into pure, logic-free Views and wire events/intents via `base:signal` emitters, `Result[T, E]`, and first-class method references.
  * **Libraries & Utilities** follow Sections 7–9 of [ARCHITECTURE-SPEC.md](../ARCHITECTURE-SPEC.md) (Pure Utilities & Data Libraries, Resource/I/O/Concurrency Libraries, and UI & Output Toolkits).
* **`Interface` vs. `Partial` vs. Concrete Base**:
  * Use `Interface` for behavioral contracts and extension points (`TaskWorker of R`, `ServiceWorker`, CIMV Coordinator interfaces).
  * Use `Partial` for shared abstract scaffolding with partial implementations.
  * Use concrete base-class inheritance (`Widget`) only when a default no-op implementation is genuinely valid.
* **`Enum`s Over Magic Values**: Model closed option sets, modes, priorities, and error kinds with `Enum`s (`ThreadPriority`, `ThreadError`, `BorderStyle`, `ScrollbarMode`) rather than magic strings or integers.
* **Shallow, One-Way Dependencies**: Keep package dependency graphs shallow and acyclic — lower-level packages (`base:sys`, `base:sys:thread`, `base:struct`) must never import UI or higher-level toolkits, and tools with light output needs should not pull in full TUI frameworks.

---

## 5. SpecDoc Documentation Standard

SpecDoc is Spec's standard for embedded API documentation.

### Comment Delimiters (`##` and `#!`)
* **`#!` (Module / File Doc Comment)**: Placed at the very top of a `.spec` file to document the package or module.
* **`##` (Item Doc Comment)**: Attached directly to the item it describes (`class`, field, method).
* **`#` (Internal Comment)**: Standard implementation comments ignored by documentation generators.

### Doc Comment Structure
A SpecDoc comment consists of:
1. A **concise summary sentence** ending with a period.
2. Optional **extended prose** in Markdown.
3. SpecDoc **tags** (`@param`, `@return`, `@fallback`, `@example`, `@see`).

### Standard SpecDoc Tags

```spec
## Short one-line summary.
##
## Detailed explanation of the item's role, constraints, and behavior.
##
## @param <name>: Description of the parameter.
## @return: Description of the return value.
## @fallback: Description of the default value returned when input is missing or out of bounds.
## @example:
## ```spec
## local String is val: obj:getValue(default: "");
## ```
## @see <path>: Related class or method reference.
## @notice: Important edge-case or performance note.
```

### Cross-Referencing
Enclosing an identifier in square brackets automatically generates cross-reference links in HTML / Markdown output:
* `[ClassName]`: Links to a class in scope.
* `[methodName]`: Links to a method on the current class.
* `[package:Class]`: Links to an external package class (e.g. `[base:struct:Array]`).

### Package Guides (`README.md` & `DOCS.md`)
Keep `.spec` docblocks concise (`#!` / `##`) and place longer narrative guides and multi-line runnable examples in companion Markdown files in the same package directory:
* **`README.md`**: Package-level overview, key types, and getting-started examples. Relative Markdown links from `README.md` and `DOCS.md` are followed by `spectoolkit` during indexing.
* **`DOCS.md`**: Symbol-level guides and examples interspersed with `.spec` API docs using Markdown-safe HTML comment anchors:

```markdown
<!-- @before base:data:Json:parseObjectText -->
Detailed notes shown immediately before `Json:parseObjectText`.
<!-- @after base:data:Json:parseObjectText -->
Extended runnable example shown immediately after `Json:parseObjectText`.
<!-- @end -->
```

### SpecDoc Example

```spec
#! Package base:sys
#! Provides system interaction, process execution, and execution frames.

## Encapsulates source file provenance, line numbers, and column offsets.
##
## Used across compiler diagnostics, tokens, and runtime stack frames.
Class is SourceLocation{

	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];

	## File path or module identifier.
	local String is file: "";

	## One-based line number in source.
	local Int is line: 1;

	## One-based column number in source.
	local Int is col: 1;

	## Initializes a source location with file, line, and column coordinates.
	##
	## @param file: The file path or URI of the source.
	## @param line: One-based line coordinate.
	## @param col: One-based column coordinate.
	replace Function is init(String is file, Int is line, Int is col){
		:file: file;
		:line: line;
		:col: col;
	}

	## Formats the location as a standardized coordinate string.
	##
	## @return: Formatted string in "file:line:col" or "line:col" format.
	## @example:
	## ```spec
	## local String is s: loc:toString(); # Returns "Player.spec:42:15"
	## ```
	replace Function of String is toString(){
		if { file:length() > 0 } then {
			return "{{file}}:{{line}}:{{col}}";
		}
		return "{{line}}:{{col}}";
	}
}
```

---

## 6. Tooling & Linter Enforcement

Run the standalone linter (`bin/speclint`, built from `utilities/speclint/` — see the [Tooling Guide](tooling/README.md#code-standards--built-in-linter)):
```bash
bin/speclint .                  # lint the entire repository
bin/speclint path/to/file.spec  # lint a single file or directory
```

The linter verifies:
* **Indentation**: Rejects spaces; requires hard tabs (`\t`).
* **Optional Arguments**: Emits notices for optional parameter usage and fallback conventions.
* **Allocation Idioms**: Warns on construction inside loop bodies (E10).
