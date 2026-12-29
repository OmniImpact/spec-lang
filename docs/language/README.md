[Documentation](../README.md) > **Language Guide**

# Spec Language Guide

**Spec** is an object-oriented, statically typed programming language built around readable syntax, safe concurrency, and explicit value safety.

---

## Table of Contents
1. [Language Syntax & Structure](#language-syntax--structure)
   - [Classes & Entry Point](#classes--entry-point)
   - [Inline Value Types (`Form`)](#inline-value-types-form)
   - [User-Defined Generic Classes](#user-defined-generic-classes)
   - [Variables & Declarations](#variables--declarations)
   - [Functions & Methods](#functions--methods)
   - [Default Parameter Values & Named-Argument Reordering](#default-parameter-values--named-argument-reordering)
   - [First-Class Capturing Closures & Direct Invocation](#first-class-capturing-closures--direct-invocation)
   - [Enums (`Enum`, `Enum of Type`, & Tagged Unions)](#enums)
   - [Held Members (Class-Scoped State)](#held-members)
   - [Imports & `using`](#imports--using)
2. [Types & Literals](#types--literals)
   - [Primitives](#primitives)
   - [String Literals](#string-literals)
   - [Generic Collections, Table Literals, & Self-Scope Types (`:`)](#generic-collections)
   - [The `Function` Type](#the-function-type)
   - [The `Enum` Type](#the-enum-type)
   - [The `Any` Type](#the-any-type)
3. [The "Never Null" Standard](#the-never-null-standard)
4. [Operators & Expressions](#operators--expressions)
   - [Arithmetic Operators](#arithmetic-operators)
   - [String Concatenation](#string-concatenation)
   - [Member Access & Method Calls](#member-access--method-calls)
   - [Bracket Indexing & Assignment (`arr[i]`, `map[k]`)](#bracket-indexing--assignment)
   - [Value-Yielding Branch Calls](#value-yielding-branch-calls)
   - [String Inspection Primitives](#string-inspection-primitives)
5. [Control Flow & Branching](#control-flow--branching)
   - [Conditionals & Matching (`if`, `match`)](#conditionals--matching)
   - [Payload Destructuring in Match Arms](#payload-destructuring-in-match-arms)
6. [Compiler Error Recovery & Multi-File Provenance](#compiler-error-recovery--multi-file-provenance)
7. [Unblockable Concurrency & Iteration Model](#unblockable-concurrency--iteration-model)
   - [Pure Loop Decoupling (`Loop`, `Loops:run`)](#pure-loop-decoupling)
   - [The `Loops` Provider (`while`, `repeat`, `until`)](#the-loops-provider)
   - [Scoped Region Desugaring (`as`)](#scoped-region-desugaring-as)
   - [Terminating Iterations (No `break` Keyword)](#terminating-iterations-no-break-keyword)
   - [Event-Driven Non-Blocking Input](#event-driven-non-blocking-input)
8. [Thread-Safe Types & Isolated Anonymous Classes](#thread-safe-types--isolated-anonymous-classes)
   - [Deeply Read-Only Types (`<<T>>`)](#deeply-read-only-types-t)
   - [Thread-Safe FIFO Queues (`>>T<<`)](#thread-safe-fifo-queues-t)
   - [Lock-Free Atomic Scalars (`|Scalar|`)](#lock-free-atomic-scalars-scalar)
   - [Mutex-Guarded Shared Objects (`||T||`)](#mutex-guarded-shared-objects-t)
   - [Isolated Anonymous Classes](#isolated-anonymous-classes)

---

## Language Syntax & Structure

### Classes & Entry Point
Every program is organized into classes. The runtime instantiates the class containing an `init` function as the application entry point:

```spec
Class is HelloWorld{

	replace [[String]] is using: [
		['base', 'struct', Map],
		['base', 'sys', as Output()]
	];

	replace Function is init(Map[String, String] is args){
		line("Hello, World!");
	}

}
```

### User-Defined Generic Classes
Classes can declare one or more generic type parameters using `of <Type>` for a single parameter or bracketed `Class is Name[T1, T2, ...]` (with optional default type arguments) for arbitrary-length type parameter lists:

```spec
Class is Box of T{
	local T is val;

	replace Function is init(T is val){
		:val: val;
	}

	Function of T is get(){
		return val;
	}

	Function is set(T is newVal){
		val: newVal;
	}
}

Class is Pair[A, B: String]{
	local A is first;
	local B is second;

	replace Function is init(A is first, B is second){
		:first: first;
		:second: second;
	}

	Function of A is getFirst(){
		return first;
	}

	Function of B is getSecond(){
		return second;
	}
}
```

#### Instantiation & Type Inference
Generic classes are instantiated with explicit type annotations:
```spec
local Box of String is strBox: Box:init(val: "Hello Generics");
local String is msg: strBox:get();

local Box of Int is intBox: Box:init(val: 42);
local Int is num: intBox:get();

local Pair[String, Int] is pair: Pair:init(first: "port", second: 8080);
local String is key: pair:getFirst();
local Int is val: pair:getSecond();

# Default type argument for B (defaults to String)
local Pair[Int] is tagged: Pair:init(first: 1, second: 'ok');
```
The compiler automatically substitutes generic type parameters across field storage and method return signatures.

### Inheritance & Ambiguous Implementations
Method dispatch is virtual: the most-derived override runs regardless of the
static type of the reference. When two unrelated parents provide concrete
implementations of the same method and the class does not declare it itself,
this is a compile error — declare the method (`replace` or `merge`) to resolve
the conflict. Abstract declarations never conflict: unimplemented methods and
valueless fields compose into interface contracts. A shared base reached via
multiple paths counts once (diamond sharing is not a conflict).

### The Root Classes (`Any`, `Object`, and `Class`)
`Any` (`Any is Any{}`) is the universal top type for heterogeneous containers (`Map of Any`). `Object` (`Any of Stringable is Object`) introduces the `Stringable` contract, and every class without explicit parents implicitly extends `Class` (`Object of Loadable is Class`), which supplies:
- `toString()` — default rendering returning `TypeName@hash` (override with `replace`)
- `init()` — default constructor with named-argument field assignment
- `raiseError()` and `SpecErrorHandler` support
- the `using` and `namespace` declaration slots (inherited via `Stringable -> Loadable`)

`typeName()` on any instance reports its runtime class. Even `Any`-typed references still dispatch shared root methods (like `toString`) to the object's actual override. The default `specobj` plugin provides the full hierarchy: `Any → Object → {Class, Partial, Interface, Enum, Form}`.

### Copy-by-Value Data (`Form`)
`Form` defines a simple, flat data type whose values copy on assignment instead of sharing a heap reference:

```spec
Form is Point{
	Int is x: 0;
	Int is y: 0;

	replace Function of String is toString(){ "({{x}}, {{y}})" }
}

local Point is a: Point(x: 3, y: 4);
local Point is b: a;             # copies the value
b:x: 10;                         # updates copy 'b'; 'a' stays (3, 4)
local Boolean is same: a == b;   # compares fields (false)
```

Key guarantees:
- **Copy-by-value**: assigning or passing a `Form` copies its fields rather than sharing a mutable object.
- **Read-only methods**: methods on a `Form` cannot modify its fields outside `init`, keeping helper logic predictable.
- **Safe local updates**: you can edit fields directly on a local variable (`b:x: 10;`), while editing temporary values or read-only `<<T>>` references is a compile error.
- **Value comparison**: `==` and `!=` automatically compare fields, including nested `Form`s and `Str`/`String` values.
- **Safe fields only**: fields may hold scalars, simple enums, other `Form`s, read-only `<<T>>` references, or immutable classes (like `Str`/`String`). Prefer plain public fields over unnecessary getters or boilerplate `init` methods.

### Member Visibility
Members are **public by default** — overridable and callable from anywhere.

| Modifier | Overridable | Accessible from |
|---|---|---|
| *(none)* — public | yes (`replace`/`merge`) | everywhere |
| `local` | no | the declaring class only |
| `contained` | no | the declaring class and its subclasses |
| `held` | no (single copy) | everywhere — through the class-name prefix only |

Declaring a member with the same name as a `local` or `contained` ancestor member
is a compile error: private members cannot be shadowed — rename, or make the
ancestor public and use `replace`/`merge`. See [Held Members](#held-members-class-scoped-state) for the held specifics.

### Declaring Classes (`Class is Name`)
Classes are declared with the same binder grammar as enums and variables — `Type is Name`:

```spec
Class is Greeter{
	...
}
```

Parent classes use the pre-name `of` slot, and generic parameters use the post-name `of` slot:

```spec
Class of Greeter is EnglishGreeter{ ... }
Class is Box of T{ ... }
```

Because declarations are type-level constructs, the compiler's AST descriptor type is `base:compiler:ast:ClassInfo` (and runtime reflection lives in `base:sys:Reflection` / `Introspection`); the lowercase `class` keyword has been retired and files using it receive a pointed syntax error.

### Variables & Declarations
Variables are declared using `<Modifiers> <Type> is <name>: <initial_value>;`:

```spec
local Int is score: 100;
local Float is ratio: 0.75;
local String is greeting: "Welcome";
```

### Functions & Methods
Methods and functions declare their signatures using the `Function` type:
- **Void / Default return**: `Function is <name>(<Params>)` (e.g. `replace Function is init(...)`).
- **Typed return**: `Function of <ReturnType> is <name>(<Params>)` (e.g. `Function of Int is add(...)`).
- Modifiers include `local` (scoped to class), `replace` (overriding an inherited member), and `merge` (data-structure-aware override for fields).
- **`merge`** is the data-structure-aware counterpart of `replace`: valid on fields whose type supports merging (currently `Array`), it folds the ancestor's constant array literal and the child's into one — parent items first, then child items — satisfying the override requirement without `replace`:

```spec
Class of MergeBase is MergeChild{
	merge local [[String]] is using: [['base', 'struct', Array]];
	merge local Array of String is tags: ["extended"];
}
```

`merge` is folded during type checking (the merge ceases to exist before code generation); it is rejected on non-mergeable types.

#### Function Merge (Delegation)

`merge` on a method composes with the parent's *behavior*: the method must contain a
**forward statement** — a bare argument list — that delegates to the nearest parent
implementation. Arguments may be constants or derived from the method's parameters:

```spec
Class of LoggerBase is ChildLogger{
	merge local Function of Int is add(Int is a, Int is b){
		local Int is bumped: a + 100;
		(bumped, b);
	}
}
```

- The forward's value is returned implicitly for value-returning parents.
- **Partial forwards** (fewer arguments than the parent's parameters) must name each
  argument; omitted parameters fall back to their declared defaults: `(n: n);`
- The parent must be concrete (an abstract parent method is a compile error).
- Delegation chains compose: each `merge` forwards to the nearest parent implementation.
- `merge` also chains constructors: `merge local Function is init(String is tag){ (tag); }`
- Merge overrides dispatch **virtually**: calling through a base-typed reference
  reaches the forward exactly like a subclass-typed call.

```spec
# Explicit return type
Function of Int is add(Int is a, Int is b){
	return a + b;
}

# Void return type
Function is logMessage(String is msg){
	line(msg);
}
```

#### Field Initialization & Default `init`
Every class inherits `Class:init(Map of Any is *args)`, which automatically assigns any named argument whose name and type match an instance field. For plain data classes, omit `init` completely:

```spec
Class is Issue{
	Int is line;
	Boolean is isWarning;
	String is message;
}

local Issue is issue: Issue(line: 42, isWarning: false, message: 'Tab indentation required');
```

To keep `Class:init`'s named-argument auto-assignment while adding post-initialization logic, use `merge Function is init(Map of Any is *args)` and forward `(args);`:

```spec
Class is Issue{
	merge [[String]] is using: [
		['base', 'struct', Map]
	];

	Int is line: 0;
	Boolean is isWarning: false;
	String is message: '';
	Boolean is validated: false;

	merge Function is init(Map of Any is *args){
		(args);
		:validated: true;
	}
}
```

When strict positional/named parameter typing or blocking the default initializer is needed, override with `replace Function is init(...)` and assign shadowed fields explicitly via the `:` receiver shorthand:

```spec
Class is Issue{
	Int is line;
	Boolean is isWarning;
	String is message;

	replace Function is init(Int is line, Boolean is isWarning, String is message){
		:line: line;
		:isWarning: isWarning;
		:message: message;
	}
}
```

#### Anonymous Function Literals & Block-Parameter Shorthand
Functions can be passed inline as first-class expressions either with `local Function ...` or using the concise **block-parameter shorthand** `{ (Type is param, ...) [of ReturnType] ... }`:

```spec
# Block-parameter shorthand (preferred for inline callbacks and combinators)
words:each(action: { (String is word)
	line(word);
});

# Block-parameter shorthand with explicit return type
local Boolean is hasMatch: words:any(predicate: { (String is word) of Boolean
	return word is "target";
});

# Explicit Function literal syntax (also supported)
local Function of Boolean is checker: local Function of Boolean(String is word){
	return word is "target";
};
```

#### `as Function` Infix Calls
Methods declared with `as Function` (such as `Conditional:if`, `Conditional:unless`, `Loops:while`, `Loops:until`, `Loops:repeat`, `Loops:times`, `Loops:range`, `Loops:downto`, or user-defined DSL methods) can be called in **infix notation** as well as standard parenthesized syntax:

```spec
# Infix form (preferred)
if { score >= 90 } then {
	line("Excellent!");
} else {
	line("Keep going");
}

times 5 { (Int is i)
	line("Step {{i}}");
}

# Custom user-defined infix DSL method
as Function is withFallback(Boolean is ok, Function is primary, Function is fallback){ ... }

withFallback ok {
	primaryAction();
} fallback {
	fallbackAction();
}
```

At an infix call site, positional arguments are passed space-separated after the method name, and named parameters act as inline continuation labels (`then`, `else`, `finally`, `fallback`, etc.).

#### Default Parameter Values & Named-Argument Reordering
Method and function parameters can declare default fallback values using `: <default_expr>` syntax:

```spec
replace Function of String is greet(String is name, String is prefix: "Hello", String is suffix: "!"){
	return prefix . ", " . name . suffix;
}

replace Function of Int is calculate(Int is a, Int is b: 10, Int is c: 100){
	return (a * b) + c;
}
```

At call sites:
- **Defaults can be omitted**: Any parameter with a default value is optional.
- **Named arguments can be passed in any order**:
  ```spec
  # All defaults used for prefix and suffix
  local String is g1: greet(name: "Spec"); # "Hello, Spec!"

  # Override suffix only, keeping prefix default
  local String is g2: greet(name: "World", suffix: "."); # "Hello, World."

  # Arbitrary named argument ordering
  local String is g3: greet(suffix: "!!!", prefix: "Welcome", name: "Daniel"); # "Welcome, Daniel!!!"

  # Numeric defaults with arbitrary ordering
  local Int is res1: calculate(a: 5); # (5 * 10) + 100 = 150
  local Int is res2: calculate(c: 200, a: 3); # (3 * 10) + 200 = 230
  ```

#### First-Class Capturing Closures & Direct Invocation
Standalone `Function` variables can store anonymous functions that capture outer local variables and `self` automatically. Furthermore, any `Function` variable can be invoked directly like a standard function call:

```spec
local Int is factor: 10;
local Int is baseline: 5;

# Closure captures outer variables 'factor' and 'baseline'
local Function of Int is compute: local Function of Int(Int is x){
	return (x * factor) + baseline;
};

# Direct invocation of Function variable
local Int is r1: compute(x: 3); # (3 * 10) + 5 = 35
local Int is r2: compute(x: 7); # (7 * 10) + 5 = 75

local String is tag: "[INFO]";
local Function of String is logMsg: local Function of String(String is text){
	return tag . " " . text;
};
local String is formatted: logMsg(text: "Ready"); # "[INFO] Ready"
```

### Enums
The `Enum` sugar declares a closed set of named variants. Every enum **desugars to a class**: value variants become held members holding shared instances; tagged (payload) variants become nested subclasses with real payload fields. The compact syntax survives; the class model carries everything.

#### Discrete Enum
```spec
Enum is TokenKind {
	KEYWORD,
	IDENTIFIER,
	NUMBER,
	STRING,
	EOF
}
```

#### Backed Enum (`Enum of Type is Name`)
```spec
Enum of Int is HttpStatus {
	OK: 200,
	CREATED: 201,
	NOT_FOUND: 404,
	SERVER_ERROR: 500
}

Enum of String is LogLevel {
	DEBUG: "DBG",
	INFO: "INF",
	WARN: "WRN",
	ERROR: "ERR"
}
```

#### Enum Reflection & Methods
Every enum comes with built-in inspection and lookup helpers:
- Inherited from `Enum` (`stdlib/src/base/core/Enum.spec`):
  - `instance:name() -> String`: The variant's identifier name (e.g. `"NOT_FOUND"`).
  - `instance:ordinal() -> Int`: Its 0-based position in the enum declaration.
- Generated automatically for each enum:
  - `Enum:values() -> Array of Name`: All variants in declaration order.
  - `Name:of(value) -> Name`: Looks up a variant by its backing value (falling back to the first variant if none match).
  - `instance:value() -> Value`: The backing value (or the ordinal integer if unbacked).
  - `instance:toString() -> String`: Renders the variant's name.

Tagged enums (variants with fields) automatically supply matching `name()` and `ordinal()` implementations.

#### Tagged Enums (Variants with Data)
Variants with parameters become nested subclasses carrying real payload fields:

```spec
Enum is Result {
	Ok(String is data),
	Err(Int is code, String is msg),
	Pending
}

Enum is Option {
	Some(Int is value),
	None
}
```

##### Constructing Variants
Payload variants construct through the nested-class construction shorthand — a class-name receiver naming a nested class constructs it:
```spec
local Result is r1: Result:Ok(data: "Payload verified");
local Result is r2: Result:Err(code: 404, msg: "Endpoint not found");
local Result is r3: Result:Pending;

local Option is opt1: Option:Some(value: 42);
local Option is opt2: Option:None;
```

Payload variants are matched and destructured with `match` (see [Payload Destructuring in Match Arms](#payload-destructuring-in-match-arms)).

#### The Resolution Hook (`resolveHeld`)
A class declaring `held Function of <T> is resolveHeld(String is name, Function of <T> is missing)` admits ANY undeclared name through its class-name prefix: the runtime resolves it on first access and caches it (pointer identity forever). The second parameter is the runtime-provided safe failure branch — the default panics with context; the resolver invokes it when it gives up. Declared members always win; without the hook, an undeclared name stays a compile error:

```spec
held Function of HeldEntry is resolveHeld(String is name, Function of HeldEntry is missing){
	if { name == 'phantom' } then {
		return missing();
	}
	return HeldEntry:init(n: name);
}
```

### Held Members (Class-Scoped State)
The `held` modifier declares a member the CLASS holds — one copy, class-scoped lifetime — in contrast to the instance members each object carries. The resolution rule is strict: **a class-name prefix reaches exactly the held members; an instance reference reaches exactly the instance members.**

```spec
Class is HeldRegistry{
	held String is appName: 'HeldApp';        # one shared copy, lazily constructed
	held contained Int is family: 5;          # held composes with local/contained
	held Function of Int is triple(Int is n){ # held functions: receiver-free
		return n * HeldRegistry:scale;
	}
	held Int is scale: 3;
}
```

- **Thread-safe lazy initialization**: a held field is created once on first access and reused everywhere after that. Cross-class references in held initializers are safe; same-class references are rejected to avoid deadlocks.
- **Read-only**: assignment through the class-name prefix is a compile error.
- **Inheritance**: held members resolve up the lattice, nearest declaration wins; a subclass name reaches the ancestors' held members.
- **Held functions** are receiver-free (no `self`, no vtable) and dispatched by the class-name prefix; they cannot be root-contract members and do not overload.
- **Held + visibility**: `held local` is class-private, `held contained` admits subclasses, `held` alone is public. `held` + `replace`/`merge` is rejected (single-copy cannot be overridden).

### Imports & `using`
Packages are imported via the class `using` property. Each entry names the
package segments plus the class to load; an entry ending at the package
imports the whole package (the wildcard). A trailing **`as ClassName()`**
instance-imports the class — its members answer to the class-name prefix
and, where the name is unambiguous in scope, **bare**: `as Output()`
serves `line(...)` and `consOut(...)`, `as Conditional()` serves `if(...)`
and `match(...)`, `as Loops()` serves the loop constructs, `as Math()`
serves `round(...)`:
```spec
replace [[String]] is using: [
	['base', 'struct', Array],
	['base', 'math', as Math()],
	['base', 'sys', as Output()],
	['base', 'sys', as Process()],
	['base', 'sys', as Loops()]
];
```
Imports map directly to `.spec` files in the standard library (`stdlib/src/`) or project directory.

**The call model:** members are callable only through instances. A plain
entry (`['pkg', X]`) is a *type import* — `X` works in type positions and
for `X:init(...)` construction only. The instance form (`as X(args)`)
constructs the instance for you (literal arguments; field-less classes
allocate nothing); prefix calls (`X:member(...)`) dispatch on it, and bare
calls resolve when the name has exactly one provider in scope — a name
provided by two imports, or by the class and an import, must be qualified.
Methods may be **overloaded** — same name, distinct signatures (arity,
parameter names, or types); resolution is exact (arity → named-argument
set → type), and ambiguous or partial calls are compile errors.

### Multiple Inheritance (Multi-Parent Assembly)

Classes can compose behavior across multiple files and modules using **multiple inheritance** (`Class of ParentA, ParentB is Child`):

```spec
Class of Reader, Writer is ReadWriter{
	merge [[String]] is using: [
		['my', 'pkg', [Reader, Writer]]
	];

	replace Function is init(){
		# Inherits members from both Reader and Writer
	}
}
```

Rules enforced by the compiler:
- The child inherits all public and `contained` members from every declared parent.
- If two parents provide conflicting concrete implementations of the same member and the child does not resolve the conflict with an explicit `replace` override, the compiler emits a compile-time diamond ambiguity error.
- `merge [[String]] is using:` combines the child's imports with its parents' imports.

---

## Types & Literals

### Primitives & Reference Types
- **Scalar primitives (unboxed)**: `Int` (64-bit signed), `Int8`/`Int16`/`Int32`/`Int128`, `ISize`, `Byte`/`UInt8`, `UInt16`/`UInt32`/`UInt64`/`UInt128`, `USize`, `Float` (64-bit IEEE), `Float32`, `Boolean`, `Rune`, `RawPtr`, `Void`.
- **Core reference types**: `Str` and `String` (both implement `Equatable of Str` and `Comparable of Str`), `Function`, `Any`, `[T]` (`List of T`), classes, interfaces, and enums.
- **Value aggregates**: `Form` (copy-by-value, structural `==`/`!=`).

### String Literals
- **Double-Quoted (`"..."`)**: Interprets escape sequences:
  - `\n` (Newline), `\t` (Tab), `\r` (Carriage Return), `\\` (Backslash), `\"` (Quote).
- **Single-Quoted (`'...'`)**: Raw literals where backslashes are preserved literally.
- **Triple-Single-Quoted Heredoc (`'''...'''`)**: Raw multiline heredoc strings preserving newlines and backslashes literally.
- **Triple-Backtick Heredoc (```` ```...{{expr}}...``` ````)**: Escape-processed multiline heredoc strings supporting inline `{{expr}}` expression interpolation.

```spec
local String is formatted: "Line 1\tTabbed\nLine 2";
local String is rawPath: 'C:\Windows\System32';
local String is banner: ```Hello, {{name}}!```;
```

### Numeric Base Literals
Integer literals accept `0x` (hex), `0b` (binary), and `0o` (octal) prefixes, with
underscore separators in any base. A bare leading zero stays **decimal** (Spec has
no C-style octal footgun); all literals normalize to decimal before code generation.

```spec
local Int is mask: 0xFF00;
local Int is flags: 0b1010_0011;
local Int is perm: 0o755;
local Int is big: 1_000_000;
```

### Base Conversion
- `n:toBase(base: Int, digits: Int) -> String` — formats an Int in base 2..36
  (lowercase digits), zero-padded to `digits` width when provided.
- `s:parseInt(base: Int, default: Int) -> Int` — parses digits in the given base
  (default 10); a `0x`/`0b`/`0o` prefix overrides the base; underscores are
  tolerated; invalid input yields `default:`.

```spec
local String is hex: 65516:toBase(base: 16);
local Int is port: "1F90":parseInt(base: 16, default: 0);
```

### Generic Collections & Table Literals
Spec separates lean, literal-backed data structures (`List` and `Table`) from full-featured collection classes (`Array` and `Map`):
- `[<ElementType>]` (`List of <ElementType>`): Lean growable list initialized via `[elem1, elem2, ...]` or `[]`.
- `Array of <ElementType>`: Full-featured array constructed via `Array()` or `Array([elem1, elem2, ...])`.
- `[<KeyType>: <ValueType>]` (`Table[<KeyType>, <ValueType>]`): Lean hash table initialized via `["key1": val1, "key2": val2, ...]` or `Table()` (shorthand `()`).
- `Map[<KeyType>, <ValueType>]` (or `Map of <ValueType>` when `KeyType` defaults to `String`): Full-featured hash map constructed via `Map()` or `Map(table: ["key1": val1, ...])`.

```spec
# List and Array
local [String] is fruits: ["Apple", "Banana", "Cherry"];
local [Int] is emptyList: [];
local Array of String is fruitArr: Array(items: fruits);

# Table ([K: V]) and Map
local [String: Int] is scores: ["alice": 95, "bob": 88];
local [String: String] is config: [
	"host": "localhost",
	"port": "8080"
];
local [String: Int] is emptyTable: ();
local Map[String, Int] is emptyMap: Map();
local Map[String, Int] is richScores: (table: scores);
```

### Self Scope Type (`:`)
In type position, `:` refers to the enclosing (or concrete specialized) type — for example `Function of : is clone()`, `Function of [:] is values()`, or `Function of Boolean is isEqual(: is other)`. Base classes and `Object` roots (such as `Enum`) can also use `each :variants()` and `each :fields()` for bounded compile-time specialization onto concrete subclasses with zero runtime reflection.

### The `Function` Type
`Function` is a first-class type in Spec. It is used both for declaring method signatures and for storing and passing callables, event handlers, and callbacks as parameters or variables:
- `Function`: Represents a void or generic callable.
- `Function of ReturnType`: Callable returning a value of type `ReturnType`.
- `Function[ParamType, ReturnType]`: Callable accepting `ParamType` and returning `ReturnType`.

```spec
# Storing a callback or predicate in a variable
local Function[String, Boolean] is validator;

# Passing a function as a parameter
replace Function is execute(Function is callback){
	line("Executing callback...");
}
```

### The `Any` Type
`Any` represents an arbitrary typed pointer or reference, used in generic containers and event callbacks.

---

## The "Never Null" Standard

Spec eliminates null reference bugs by making `null` nonexistent as a runtime value:
1. **Concrete Values Required**: You cannot assign or pass null. Code attempting to use null values will not compile.
2. **Empty Collections**: Items can have no elements (`[]`, length 0).
3. **Deferred Initialization**: Class fields may be declared without inline values provided they are initialized in `init(...)` before any read access.
4. **Required Defaults for Fallible Reads**: Any read operation from an optionally empty source requires an explicit default argument:
   ```spec
   local String is val: map:getString(key: "username", default: "Guest");
   local String is popped: array:pop(default: "EMPTY");
   local String is char: text:charAt(index: 5, default: " ");
   local String is fileText: fileRead(path: "config.cfg", default: "{}");
   ```
5. **No Null Return Keyword or Type**: Void methods are declared simply as `Function is <name>(...)` without any `of null` clause.

---

## Operators & Expressions

### Type Casts (`as`)
The `as` operator treats a value as another type — classes, numerics, and the base
pseudo-types `Hex`, `Bin`, and `Oct` share one syntax. It binds tighter than every
binary operator; chaining (`x as A as B`) is a syntax error.

```spec
local Animal is a: dog as Animal;       # class upcast (virtual dispatch preserved)
local Dog is d: a as Dog;               # downcast (unchecked, C semantics)
local Int is n: 3.9 as Int;             # numeric truncation (== Math:toInt)
local Float is f: 7 as Float;           # widening (== Math:toFloat)
local String is h: 65516 as Hex;        # format: "ffec" (Bin, Oct too; width: `as Bin(8)`)
local Int is back: "ffec" as Hex;       # parse: 65516 (invalid input yields 0)
```

`as Int` on a String parses base 10 (fallback 0); `parseInt(default:)` remains the
explicit form for fallible parsing. Casting between unrelated classes is a compile
error; enum types are classes (an upcast to the enum root is an ordinary class cast).

### String Rendering
Concatenation, `as String`, and direct 0-arg `:toString()` calls on non-`Void` scalar
primitives render canonical text (enum variants by name). Class instances inherit
`Class:toString()`, which returns `TypeName@hash` (a user-defined `toString` method
overrides it and requires `replace`).

### Bitwise Operators
Bitwise operations follow C precedence: `~` (complement), `<<` / `>>` (shifts, looser
than `+`/`-`), `&`, `^`, `|` (tightest to loosest, all between equality and `&&`).
All require `Int` operands and yield `Int`; non-Int operands are compile errors.

```spec
local Int is flags: 0b0000_0100 | 0b0000_0011;
local Int is cleared: flags & ~(0b0000_0011);
local Int is byte: (value >> 8) & 0xFF;
```

Shifts are arithmetic on signed 64-bit integers.

### Arithmetic Operators
`+`, `-`, `*`, `/`, `%` with standard precedence and parentheses grouping:
```spec
local Int is total: (10 + 2) * 3 - (8 / 2);
```

### Increment & Decrement Operators
`++` and `--` are supported as both postfix and prefix operators on `Int` variables and fields:
```spec
local Int is count: 0;
count++;                  # postfix statement: count becomes 1
count--;                  # postfix statement: count becomes 0
++count;                  # prefix statement: count becomes 1
--count;                  # prefix statement: count becomes 0

local Int is a: count++;  # expression: 'a' receives 0, 'count' becomes 1
local Int is b: ++count;  # expression: 'count' becomes 2, 'b' receives 2
```

### String Concatenation
The dot operator (`.`) concatenates strings and automatically formats numeric primitives:
```spec
line("Total score: " . score . " points");
```

### Member Access & Method Calls
The colon (`:`) invokes methods and traverses namespaces:
```spec
line("Log text");
local Float is r: Math:round(value: 3.7);
```

### Bracket Indexing & Assignment
Spec provides bracket indexing syntax for both `Array` and `Map` collections:
- **R-Value Indexing (`collection[index]`)**:
  - `array[index]`: Zero-based element access (e.g. `fruits[0]`).
  - `table[key]` / `map[key]`: Hash table or map key lookup (e.g. `scores["alice"]`, `config["host"]`).
- **L-Value Index Assignment (`collection[index]: value;`)**:
  - `array[index]: val;`: Replaces element at position `index`.
  - `table[key]: val;` / `map[key]: val;`: Sets or updates the entry for `key`.

```spec
# Table indexing and assignment
local [String: Int] is scores: ["alice": 95, "bob": 88];
local Int is aScore: scores["alice"]; # 95
scores["charlie"]: 100; # Insert new key
scores["alice"]: 98;   # Update existing key

# List indexing and assignment
local [String] is languages: ["C", "Java", "Spec"];
local String is first: languages[0]; # "C"
languages[1]: "Spec C11"; # Replaces "Java"
```

### Value-Yielding Branch Calls
The `if` call doubles as the conditional expression: both branches are required (upholding Spec's "Never Null" standard), the arms' yields unify into the call's type, and nested branch calls type in context:

```spec
replace [[String]] is using: [
	['base', 'sys', as Conditional()]
];

local String is status: if { isReady } then { 'Ready' } else { 'Pending' };

# Multi-branch expressions are cleanly written with `else if` or infix `match [ ... ]`
local String is grade: match [
	{ score >= 90 }: { 'A' },
	{ score >= 80 }: { 'B' },
	else:            { 'C' }
];
```

### String Inspection Primitives
- `str:length() -> Int`
- `str:charAt(index: Int, default: String) -> String`
- `str:substring(start: Int, end: Int) -> String`
- `str:indexOf(search: String, default: Int) -> Int`
- `str:isDigit() -> Boolean`
- `str:isAlpha() -> Boolean`
- `str:isWhitespace() -> Boolean`

---

## Control Flow & Branching

### Conditionals & Matching
Conditionals are calls to the `Conditional` provider — no `if`/`else` keywords. Served bare via the as-import (`['base', 'sys', as Conditional()]`), `if` accepts shorthand positional closures or named arguments. The check closure returns `Boolean`; the branch closures may read and mutate the enclosing scope. Comparisons (`==`, `is`, `!=`, `<`, `<=`, `>`, `>=`) and logical operators (`&&`, `||`, `!`) work as expected, and the `is` keyword reads as equality for expressive checks:

```spec
replace [[String]] is using: [
	['base', 'sys', as Output()],
	['base', 'sys', as Conditional()]
];

if { score is 21 } then {
	line("Blackjack!");
} else if { score > 21 } then {
	line("Bust!");
} else {
	line("Continue play");
}

# The value form: both branches yield, and the call's type is the unified yield.
local String is grade: if { score >= 90 } then { 'A' } else { 'B' };
```

#### Matching with `match`
`match` is the pattern matching construct — a member of the `Conditional` provider (`base:sys`), served bare through the as-import (`['base', 'sys', as Conditional()]`). The arm table is a **table literal (`[Any: Any]`) whose keys are held-member references and whose values are closures**. There is no fallthrough; the compiler inlines the table into a comparison chain with zero closure allocation. That lowering is the fast path — and the only path that can bind payload arms and match identity/array keys. A table that is NOT a literal (a `Table` built with `set()`) flows to the runtime dispatch — the wrapper's held scan: string keys against String subjects, `else` as the fallback arm, first match wins.

##### The Predicate Table (`match [ ... ]`)
Omitting the subject turns the keys into **closures** — a self-contained predicate per arm, the first that holds runs its arm. This is the else-if ladder without the pyramid, sharing the arm-table contract (first match wins, `else` is the fallback, the value form's yields unify):

```spec
replace [[String]] is using: [
	['base', 'sys', as Output()],
	['base', 'sys', as Conditional()]
];

local String is grade: match [
	{ score >= 90 }: { 'A' },
	{ score >= 80 }: { 'B' },
	{ score >= 70 }: { 'C' },
	else: { 'F' }
];

match [
	{ x > 10 }: { line('big'); },
	{ x > 5 }:  { line('mid'); },
	else:       { line('small'); }
]
```

The keys coerce to Boolean before their bodies check, and the whole table compiles directly into a flat `if`/`else if` chain with no extra allocations. The value form requires `else` (so it always produces a value); the statement form skips safely when nothing matches. Because predicate tables depend on compile-time order and conditions, a dynamically built runtime map cannot be used here and is rejected by the compiler.

```spec
replace [[String]] is using: [
	['base', 'sys', as Conditional()]
];

local String is label: match state when [
	idle:   { 'waiting' },
	MachineState:running: {
		ticks: ticks + 1;
		"running ({{ticks}})"
	},
	[idle, failed]: { 'not-going' },        # array key = several cases, one body
	else:   { '?' }
];
```

The rules:
- **Keys resolve against the subject's class**: bare keys for enum variants, qualified keys (`Machine:idle:`) always legal, string-literal keys for `String` subjects. A key naming a member of another class is a compile error.
- **Match is identity dispatch over class instances**: class-typed held members compare by pointer (the lazy singletons make pointer equality the identity); enum variants compare their tags.
- **Values are closures** — statement bodies mutate the enclosing scope; a closure's last expression is the arm's value (the value form unifies the arms' types).
- **`else` is a plain identifier key** and closes the table (arms after it are unreachable — a compile error).
- **Exhaustiveness keys on the Enum root**: an enum-rooted subject requires full coverage of its variants or an `else` arm in both value-yielding and statement forms (redundant `else` when all variants are already covered is also a compile error). A value-yielding match over any other class requires `else`.

#### Payload Destructuring in Match Arms
An arm closure with parameters binds the tagged variant's payload fields — the parameters pair by index with the variant's declared payload fields:

```spec
replace [[String]] is using: [
	['base', 'sys', as Output()],
	['base', 'sys', as Conditional()]
];

local String is statusSummary: match res when [
	Result:Ok: { (String is data) of String return "Done: {{data}}"; },
	Result:Err: { (Int is code, String is msg) of String return "Failed ({{code}}): {{msg}}"; },
	Result:Pending: { 'In Progress' }
];

match res when [
	Result:Ok: { (String is data)
		line("Success: {{data}}");
	},
	Result:Err: { (Int is code, String is msg)
		line("Error code {{code}}: {{msg}}");
	},
	Result:Pending: {
		line('Operation pending...');
	}
]
```

---

## Compiler Error Recovery & Multi-File Provenance

The Spec compiler coordinates multi-file compilation with precise diagnostics:
- **Syntax Error Coordinates**: Syntax errors report precise file, line, and column coordinates:
  ```text
  [SyntaxError] [examples/program.spec:42:15] Expected ')', found '}'
  ```
- **Clean Synchronization**: The parser records syntax errors, synchronizes at statement boundaries, and cleanly halts without cascading crashes.
- **Semantic Type Provenance**: The semantic type checker annotates diagnostics with source file provenance:
  ```text
  [stdlib/src/base/struct/Array.spec] Incompatible assignment type
  ```

---

## Unblockable Concurrency & Iteration Model

Spec's looping is decoupled into explicit state-machine lifecycle contracts driven by the `Loops` provider (`base:sys`), served bare through the as-import like `Conditional`.

### Pure Loop Decoupling
Loops in Spec are non-blocking, decoupled state machines:
```spec
Class of Loop is CounterLoop{
	replace [[String]] is using: [
		['base', 'sys', as Output()]
	];

	local Int is count: 0;

	replace Function of Boolean is evaluate(){
		return count < 5;
	}

	replace Function of Boolean is iteration(LoopControl is control){
		count: count + 1;
		line("Step: " . count);
		return true;
	}
}

Loops:run(loop: CounterLoop(), control: LoopControl());
```

### The `Loops` Provider
One as-import (`['base', 'sys', as Loops()]`) brings all loop constructs into scope. They are ordinary library functions in `base:sys:Loops`; when you pass inline `{ ... }` blocks, the compiler compiles them straight into tight native loops with zero closure allocation. If you pass a function variable instead, it simply calls the loop function normally:
- `while { cond } { ... }` — repeats while `cond` is `true` (compiled to a tight native loop for inline blocks).
- `repeat n { ... }` — repeats a block `n` times.
- `until { cond } { ... }` — runs the body first, then repeats until `cond` becomes `true`.
- `times n { (Int is i) ... }`, `range start end { (Int is i) ... }`, `downto start end { (Int is i) ... }`, `rangeStep start end step { (Int is i) ... }` — indexed integer loops.
- `each list { (String is s) ... }` — iterates over `[String]` elements.
- `forever { () of Boolean ... }` — repeats until the block returns `false`.
- `Loops:run(loop:, control:)` — drives the `Loop` protocol directly.

Inline blocks share your function's local variables directly (so loop counters work naturally with no extra allocations). Function variables passed at runtime can also share local variables automatically when captured.

```spec
replace [[String]] is using: [
	['base', 'sys', as Output()],
	['base', 'sys', as Loops()]
];

# Predicate while loop
local Int is i: 0;
while { i < 5 } {
	line("step: {{i}}");
	i++;
}

# Counting repetition
repeat 10 {
	line('tick');
}
```

- **Zero Overhead**: Inline loop blocks compile straight into tight native loops with no heap allocations or wrapper overhead.
- **Function Block Shorthand**: `{ ... }` acts as an anonymous function argument, automatically returning single-expression bodies like `{ i < max }`.

### Scoped Cleanup & Linear Pipelines (`as`)
An `as` statement turns the rest of its enclosing block into a callback passed to the target call, letting you acquire resources or chain callbacks without nested indentation:

```spec
replace [[String]] is using: [
	['base', 'sys', as Output()]
];

# Parameterless: acquires resource, runs remainder of block, cleans up
as: withResource("data.txt", log: log);
log:add("reading line 1");
log:add("reading line 2");

# With parameter bindings: typed or untyped
as (String is text): readFile("config.json");
line("Loaded: " . text);

# Linear nested pipelines without rightward drift:
as (Int is a): stepOne();
as (Int is b): stepTwo(a);
as (Int is c): stepThree(b);
line("Final result: " . c);

# Returning results from scoped regions:
return as of Int: computeWith(base: 2);
return 5; # Returns 5 * 2 = 10 from computeWith and the enclosing method
```

- **Zero Rightward Drift**: Flattens nested callbacks and resource scopes into clean, sequential, unindented lines.
- **LIFO Unwinding**: Multiple nested `as` resource blocks naturally execute and unwind in reverse order upon block exit.
- **Zero New Keywords**: Reuses `as` at statement start unambiguously.

### Terminating Iterations (No `break` Keyword)
Because loops are evaluated explicitly per iteration:
- **Returning `false`**: Immediately terminates the loop without needing a `break` keyword.
- **`control:stop()`**: Halts iteration from within a callback or helper.

```spec
# With ['base', 'sys', as Conditional()]:
replace Function of Boolean is iteration(LoopControl is control){
	count: count + 1;
	if { count == 5 } then {
		return false; # Halts loop execution cleanly
	}
	return true;
}
```

### Event-Driven Non-Blocking Input
Interactive console I/O delegates to event handlers rather than freezing thread execution:
```spec
Class of InputHandler is ActionHandler{
	replace Function is onInput(String is action){
		line("User chose: {{action}}");
	}
}

consIn(ActionHandler());
```

---

## Thread-Safe Types & Isolated Anonymous Classes

Spec builds concurrency safety directly into the type system via four thread-safe type forms and isolated anonymous classes, powering the structured concurrency package [`base:sys:thread`](../../stdlib/src/base/sys/thread/README.md).

### Deeply Read-Only Types (`<<T>>`)
Surrounding a type with `<<...>>` marks a reference deeply read-only:
- Reassigning a `<<T>>` variable or mutating any field/element fails at compile time.
- Field reads and collection indexing on `<<T>>` recursively yield `<<...>>` for non-immutable types.
- Calling a method on `<<T>>` is permitted only when the compiler's structural purity check confirms the method does not mutate `self` fields.
- **Sound creation & temporary borrows**: binding a mutable local to a `<<T>>` variable or field (or passing it to an escaping `<<T>>` parameter) permanently moves an unaliased local into `<<T>>` so no mutable alias can survive alongside it. Passing a mutable value to a non-escaping `<<T>>` parameter creates a temporary read-only borrow for the duration of that call, after which mutable use resumes.

```spec
local <<Config>> is cfg: Config(label: 'prod', workers: 4);
local String is lbl: cfg:label; # OK: read-only access
# cfg:workers: 8;               # Compile error: cannot mutate <<Config>>
```

### Local Aliasing, Callback Re-entrancy, and Must-Use `Result`
Spec catches common single-thread lifetime and error-handling bugs at compile time without requiring explicit lifetime annotations:
- **Must-use `Result`**: a `Result[T, E]` returned by a call cannot be silently dropped as a standalone statement. Handle it (`match`, `:try()`, `:unwrapOr()`, `:isOk()`) or explicitly opt out with `expr as Void;`.
- **No re-entrant mutation during iteration**: modifying a collection or object inside a synchronous callback passed to that same object (such as `each xs { xs:push(...); }` or `t:each { t:remove(...); }`) is rejected at compile time.
- **No overlapping mutable arguments**: passing the same mutable object as both receiver and argument to a mutating call (`t:merge(other: t)`) or to two arguments where at least one is mutated is rejected at compile time; pure read-only comparisons (`a:isEqual(other: a)`) remain allowed.

### Thread-Safe FIFO Queues (`>>T<<`)
Surrounding a type with `>>...<<` declares a thread-safe buffered FIFO message queue backed by `base:sys:SyncQueue`:
- Construct with target-typed shorthand: `local >>String<< is q: ();` or seed initial items directly: `local >>String<< is q: ('a', 'b');`.
- Methods: `push(item:)`, `pop(default:)` (non-blocking), `take(default:)` (blocking until an item arrives or the queue closes), `tryPop(action:)` / `tryTake(action:)` (consume without a dummy default), `drain(action:)`, `close()`, `isClosed()`, `isEmpty()`, `length()`.
- Supports first-class bound method references (`q:push`, `q:close`).

```spec
local >>String<< is events: ();
events:push(item: 'started');
events:transfer(item: msg); # moves unaliased mutable local; later use is a compile error
local String is first: events:pop(default: '');
events:close();
```

By default the queue resizes automatically as needed; if you set a power-of-2 capacity on an empty queue with `setCapacity(limit:)`, it switches to a fast lock-free fixed-size ring buffer. Unaliased local variables can also be moved directly into `ThreadScope:spawn` / `spawnTyped` or `q:transfer(item:)` — the compiler prevents using them again until you reassign them.

### Lock-Free Atomic Scalars (`|Scalar|`)
Surrounding a scalar type (`Int`, `Float`, `Boolean`, `Byte`, fixed-width integers) with `|...|` declares a lock-free atomic cell backed by inline LLVM atomic instructions:
- Methods: `get()`, `set(value:)`, `add(delta:)`, `sub(delta:)`, `cas(expected:, desired:)`.
- Direct assignment (`hits: 5;`) fails at compile time — use `hits:set(value: 5);`.

```spec
local |Int| is hits: 0;
hits:add(delta: 1);
local Boolean is swapped: hits:cas(expected: 1, desired: 2);
```

### Mutex-Guarded Shared Objects (`||T||`)
Surrounding a non-scalar type (`Array of T`, `[T]`, `Map[K, V]`, or a domain `Class`) with `||...||` declares a mutex-guarded shared mutable object backed by `base:sys:Locked`:
- Methods: `with(action:)` (acquires the lock, invokes `action` with the inner `T`, unconditionally unlocks on normal return or `SpecError` unwind, and returns `action`'s return value `R` directly — `Void` or any value type), and `set(value:)` (atomically swaps the guarded object under lock).
- **Compile-time escape checking**: `with(action:)` accepts inline blocks or methods that the compiler can verify won't store or return a reference to the locked object outside the block. Inherently safe values (scalars, `String`/`Str`, simple enums, copy-by-value `Form`s, `>>T<<`, `|Scalar|`, `||U||`) and newly created unaliased objects can be returned freely; returning a `<<T>>` view derived from the locked object is rejected because the lock could still be mutated later.
- Scalar types (`Int`, `Float`, `Boolean`, etc.) are rejected inside `||...||` — use lock-free `|Scalar|` instead. Direct assignment (`shared: newVal;`) fails at compile time — use `shared:set(value: newVal);`.
- Plain containers (`[T]`, `Array of T`, `Map[K, V]`) are lock-free on their owning thread; wrap them in `||T||` when sharing mutable containers across threads.

```spec
local ||Map[String, Int]|| is counts: Map();
counts:with(action: local Function(Map[String, Int] is m){
	m:set(key: 'hits', value: m:get(key: 'hits', default: 0) + 1);
});
local Int is hits: counts:with(action: { (Map[String, Int] is m) m:get(key: 'hits', default: 0) });
```

### Isolated Anonymous Classes
An anonymous class expression declares and instantiates an unnamed class inline:

```spec
Class [of Parent1, Parent2] {
	[(Type is fieldName: outerExpr, ...)]
	member*
}
```

- **Strict isolation**: Anonymous classes cannot implicitly capture outer locals or `self`. Any outer state must be passed explicitly through the optional header `(Type is field: outerExpr, ...)`.
- **Thread-safe by default**: Every header input must be thread-safe (`<<T>>`, `>>T<<`, `|Scalar|`, `||T||`, scalars, or `base:sys:thread` handles), making anonymous classes directly dispatchable to `ThreadScope:spawn`, `ThreadScope:spawnService`, `ThreadPool:forEach`, and `ThreadPool:map`.
- **Hidden from reflection**: Anonymous classes are omitted from the runtime class registry.

```spec
local Task of Int is t: scope:spawn(
	priority: ThreadPriority:HIGH,
	worker: Class of TaskWorker of Int {
		(<<Config>> is cfg: cfg, >>String<< is logs: events, |Int| is hits: hits)
		replace Function of Int is run(){
			logs:push(item: cfg:label);
			hits:add(delta: 1);
			return cfg:workers * 2;
		}
	}
);
```

---

## Quick Navigation

| Target | Description | Path |
|---|---|---|
| 🏠 **Repository Root** | Project home & overview | [README.md](../../README.md) |
| 📚 **Documentation Portal** | Docs index | [docs/README.md](../README.md) |
| 📦 **Standard Packages** | Standard library API reference | [docs/packages/README.md](../packages/README.md) |
| 🛠️ **Tooling Guide** | Compiler CLI, linter, editor plugins | [docs/tooling/README.md](../tooling/README.md) |
| 📂 **Examples** | Demo programs | [examples/](../../examples) |
| 🧪 **Tests** | Compiler and stdlib test suites | [compiler/tests/](../../compiler/tests), [stdlib/tests/](../../stdlib/tests) |

