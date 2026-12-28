# `base:sys` Symbol Guides

Comprehensive examples for `Loops`, `Conditional`, `File`, `Dir`, `Path`, `Process`, and `FileWatcher`.

---

## `Loops` Examples

<!-- @before base:sys:Loops:while -->
Executes `iteration` repeatedly as long as `evaluate` returns `true`.
<!-- @after base:sys:Loops:while -->
```spec
local Int is n: 3;
while { n > 0 } {
	line("Countdown: {{n}}");
	n--;
}
```

<!-- @before base:sys:Loops:repeat -->
Executes `worker` exactly `count` times with no index parameter; returning `false` from `worker` breaks early.
<!-- @after base:sys:Loops:repeat -->
```spec
repeat 3 {
	line('Tick');
}
```

<!-- @before base:sys:Loops:times -->
Runs `worker` up to `count` times, passing the 0-based `Int` index; returning `false` from `worker` breaks early.
<!-- @after base:sys:Loops:times -->
```spec
times 5 { (Int is idx) of Boolean
	if { idx == 3 } then { return false; }
	line("Iteration {{idx}}");
	return true;
}
```

<!-- @before base:sys:Loops:until -->
Executes `iteration` at least once, continuing until `evaluate` returns `true`.
<!-- @after base:sys:Loops:until -->
```spec
local Int is attempts: 0;
until { attempts >= 3 } {
	attempts++;
}
```

<!-- @before base:sys:Loops:range -->
Iterates `i` from `start` (inclusive) up to `end` (exclusive).
<!-- @after base:sys:Loops:range -->
```spec
range 0 4 { (Int is i)
	line("i = {{i}}");
}
```

<!-- @before base:sys:Loops:downto -->
Counts downward from `start` (inclusive) down to `end` (inclusive).
<!-- @after base:sys:Loops:downto -->
```spec
downto 3 1 { (Int is i)
	line("T-{{i}}");
}
```

<!-- @before base:sys:Loops:rangeStep -->
Iterates from `start` to `end` advancing by `step` (positive or negative).
<!-- @after base:sys:Loops:rangeStep -->
```spec
rangeStep 0 10 2 { (Int is i)
	line("Even: {{i}}");
}
```

<!-- @before base:sys:Loops:each -->
Iterates over each element in a list, passing each item to `action`.
<!-- @after base:sys:Loops:each -->
```spec
each ['alpha', 'beta', 'gamma'] { (String is item)
	line(item);
}
```

<!-- @before base:sys:Loops:forever -->
Loops until `worker` returns `false`, useful for event or polling loops.
<!-- @after base:sys:Loops:forever -->
```spec
local Int is ticks: 0;
forever { () of Boolean
	ticks++;
	return ticks < 3;
}
```

<!-- @before base:sys:Loops:run -->
Drives a custom `Loop` provider with explicit `LoopControl` (supporting `halt()`).
<!-- @after base:sys:Loops:run -->
```spec
# Custom Loop providers implement evaluate() and iteration(control:)
# and execute through Loops:run(loop:, control:).
```

---

## `Conditional` Examples

<!-- @before base:sys:Conditional:unless -->
Inverse of `if`: runs `then` only when `check` evaluates to `false`.
<!-- @after base:sys:Conditional:unless -->
```spec
local Boolean is cached: false;
unless { cached } then {
	line('Cache miss — rebuilding index');
}
```

<!-- @before base:sys:Conditional:match -->
Pattern-matches `on` against a table of `when` branches (supports enum variants with payload destructuring).
<!-- @after base:sys:Conditional:match -->
```spec
Enum is Status { OK, RETRY, FAIL }

local Status is st: Status:OK;
match st when [
	Status:OK:    { line('Succeeded'); },
	Status:RETRY: { line('Retrying'); },
	Status:FAIL:  { line('Failed'); }
]
```

---

## Filesystem, Process & `FileWatcher` Examples

<!-- @before base:sys:File:fileRead -->
Reads a UTF-8 or binary-safe file into a `String`, returning `default` if the file cannot be read.
<!-- @after base:sys:File:fileRead -->
```spec
merge [[String]] is using: [
	['base', 'sys', as File()]
];

local String is text: fileRead(
	path: 'README.md',
	default: '',
	onSuccess: local Function(String is _s){},
	onError: local Function(Any is _err){}
);
```

<!-- @before base:sys:File:fileWrite -->
Writes `content` to `path` (creating or truncating the file) and invokes `onSuccess` or `onError`.
<!-- @after base:sys:File:fileWrite -->
```spec
merge [[String]] is using: [
	['base', 'sys', as File()]
];

fileWrite(
	path: '/tmp/hello.txt',
	content: 'Hello from Spec!',
	onSuccess: local Function(Int is _bytes){},
	onError: local Function(Any is _err){}
);
```

<!-- @before base:sys:Dir:dirList -->
`Dir:dirList` returns entry names (not full paths); combine with `Path:join` when walking directories recursively.
<!-- @after base:sys:Dir:dirList -->
```spec
merge [[String]] is using: [
	['base', 'sys', [as Dir(), as Path()]]
];

local Array of String is names: dirList(path: 'stdlib/src/base');
local Int is i: 0;
while { i < names:length() } {
	local String is full: join(a: 'stdlib/src/base', b: names:get(index: i));
	i: i + 1;
}
```

<!-- @before base:sys:Process:execute -->
Runs a subprocess with `command` and `args`, returning its integer exit status.
<!-- @after base:sys:Process:execute -->
```spec
merge [[String]] is using: [
	['base', 'sys', as Process()],
	['base', 'struct', Array]
];

local Int is code: execute(command: 'echo', args: Array(['hello', 'spec']));
```

<!-- @before base:sys:FileWatcher:start -->
`FileWatcher` selects the native OS backend (Linux inotify, macOS FSEvents/kqueue, Windows ReadDirectoryChanges) and falls back to mtime/size polling when needed.
<!-- @after base:sys:FileWatcher:start -->
```spec
merge [[String]] is using: [
	['base', 'sys', [FileWatcher, FileWatchEvent]]
];

local FileWatcher is watcher: FileWatcher(rootPath: 'spec', debounceMs: 120);
watcher:subscribe(handler: local Function(FileWatchEvent is ev){
	# Inspect ev:path and ev:kind
});
watcher:start();
```

<!-- @before base:sys:FileWatcher:pollOnce -->
Call `pollOnce(timeoutMs: 0)` from your UI or event loop to drain coalesced events without blocking.
<!-- @end -->

<!-- @before base:sys:Thread:mutexCreate -->
Creates an OS mutex handle (restricted by the compiler to `base:sys`). Outside `base:sys`, use [`base:sys:thread:Mutex`](thread/Mutex.spec) (`withLock`) or language-level `||T||` ([`Locked`](Locked.spec)).
<!-- @after base:sys:Thread:mutexCreate -->
```spec
local Mutex is mu: ();
mu:withLock(body: local Function(){
	# Critical section (automatically unlocked on exit or unwind)
});
```

<!-- @before base:sys:Thread:condCreate -->
Creates an OS condition variable handle for waiting (`condWait`), waking one waiter (`condSignal`), or waking all waiters (`condBroadcast`) under a locked [`Mutex`](thread/Mutex.spec) (`rawHandle()`).
<!-- @after base:sys:Thread:condCreate -->
```spec
local Mutex is mu: ();
local Int is cv: Thread:condCreate();
mu:lock();
Thread:condSignal(cond: cv);
mu:unlock();
Thread:condDestroy(handle: cv);
```

<!-- @before base:sys:Thread:currentId -->
Returns the OS thread identifier of the calling thread.
<!-- @after base:sys:Thread:currentId -->
```spec
local Int is tid: Thread():currentId();
```
<!-- @end -->

<!-- @before base:sys:Mem -->
`Mem` provides low-level manual memory management (`alloc`, `realloc`, `free`, `copy`, `set`) and typed pointer loads/stores (`loadI32`, `storeI32`, `loadByte`, `storeByte`, `objToAddr`).

Use `Mem` only for interop with native C/OS handles, SIMD buffers, pixel canvases, or binary codecs; always pair `alloc` with `free` (or [Defer]) to avoid leaks.
<!-- @after base:sys:Mem -->
```spec
local Int is ptr: Mem:alloc(bytes: 16);
Mem:storeI32(ptr: ptr, byteOffset: 0, val: 42);
local Int is v: Mem:loadI32(ptr: ptr, byteOffset: 0);
Mem:free(ptr: ptr);
```

<!-- @before base:sys:Buf -->
`Buf` is Spec's mutable raw byte buffer underlying [Str] and [String]. It provides fast byte-level indexing and capacity management for binary protocols and text assembly.
<!-- @after base:sys:Buf -->
```spec
local Buf is b: 'abc':toBuf();
local Int is n: b:byteLength();
```

<!-- @before base:sys:Box -->
`Box of T` wraps a value (including primitives like `Int` or `Boolean`) on the heap so multiple closures or callbacks can share and mutate the same cell across frames.
<!-- @after base:sys:Box -->
```spec
local Box of Int is counter: Box(value: 0);
counter:set(value: counter:get() + 1);
```

<!-- @before base:sys:DateTime -->
`DateTime` represents calendar dates and wall-clock timestamps (`now()`, `utcNow()`, `isLeap`, `daysInMonth`, formatting, and arithmetic). Use `DateTime` for timestamps, log headers, and UI date pickers, and [Time] for monotonic durations.
<!-- @after base:sys:DateTime -->
```spec
local DateTime is now: DateTime():now();
local Boolean is leap: DateTime():isLeap(y: 2024);
```

<!-- @before base:sys:Time -->
`Time` provides high-resolution monotonic clocks (`monotonicNs`, `monotonicUs`, `monotonicMs`) and sleep helpers (`sleepMs`, `sleepUs`). Unlike [DateTime], `Time` never jumps backwards on NTP/DST adjustments, making it the right choice for frame timing, animations, and benchmarks.
<!-- @after base:sys:Time -->
```spec
local Int is t0: Time:monotonicMs();
Time:sleepMs(ms: 5);
local Int is elapsed: Time:monotonicMs() - t0;
```

<!-- @before base:sys:File -->
`File` provides synchronous and asynchronous (`fileReadAsync`, `fileWriteAsync`) file I/O (`fileRead`, `fileWrite`, `fileExists`, `fileSize`). Use `fileRead` / `fileWrite` for config and small files, or `fileReadAsync` inside a [ThreadScope] for non-blocking UI reads.
<!-- @after base:sys:File -->
```spec
if({ fileExists(path: 'README.md') }, {
	local String is text: fileRead(path: 'README.md', default: '', onSuccess: {}, onError: {});
});
```

<!-- @before base:sys:FileStream -->
`FileStream` is a handle-based streaming file reader/writer (`open`, `read`, `write`, `seek`, `close`, `destroy`) for large files or incremental binary/text streaming where loading the whole file into memory is undesirable.
<!-- @after base:sys:FileStream -->
```spec
local FileStream is fs: FileStream();
if({ fs:open(path: 'README.md', mode: 'rb') }, {
	fs:close();
});
fs:destroy();
```

<!-- @before base:sys:FileInfo -->
`FileInfo` inspects file metadata (existence, size, timestamps, directory status) for a filesystem path without opening or reading its contents.
<!-- @after base:sys:FileInfo -->
```spec
local FileInfo is info: FileInfo(path: 'README.md');
```

<!-- @before base:sys:Dir -->
`Dir` exposes directory traversal and creation (`dirList`, `makeDirAll`, `isDir`), executable discovery (`exeDir`, `exePath`), and current-working-directory queries.
<!-- @after base:sys:Dir -->
```spec
local String is exe: Dir():exeDir();
local Array of String is entries: Dir():dirList(path: '.');
```

<!-- @before base:sys:Path -->
`Path` provides cross-platform path manipulation (`join`, `normalize`, `dirname`, `basename`, `stem`, `isAbsolute`) without touching the filesystem.
<!-- @after base:sys:Path -->
```spec
local String is full: normalize(path: join(a: 'examples/specedit', b: 'src/SpecEdit.spec'));
local String is name: stem(path: full); # 'SpecEdit'
```

<!-- @before base:sys:Uri -->
`Uri` parses and normalizes URIs, file URLs, and platform standard directories (`configDir`, `appConfigDir`, `dataDir`, `cacheDir`). Use `Uri` when persisting user settings or resolving `file://` links.
<!-- @after base:sys:Uri -->
```spec
local String is cfgDir: Uri():appConfigDir(appName: 'spectoolkit');
```

<!-- @before base:sys:Bundle -->
`Bundle` reads assets embedded into the compiled executable (`SPECBNDL` trailer) via `readText(path:)` or `readBytes(path:)`, and packs assets during `specbuild` via `pack(...)`.
<!-- @after base:sys:Bundle -->
```spec
local Bundle is b: Bundle();
local String is svg: b:readText(path: 'resources/icons/app-icon.svg', default: '');
```

<!-- @before base:sys:FileWatcher -->
`FileWatcher` monitors a directory tree for file additions, modifications, and deletions using native OS backends (inotify on Linux) with automatic fallback polling, firing [FileWatchEvent] notifications.
<!-- @after base:sys:FileWatcher -->
```spec
local FileWatcher is fw: FileWatcher(rootPath: 'spec', debounceMs: 120);
fw:subscribe(handler: local Function(FileWatchEvent is ev){
	# React to ev:path and ev:kind
});
fw:start();
```

<!-- @before base:sys:FileWatchEvent -->
`FileWatchEvent` describes a single filesystem change delivered by [FileWatcher], including `path`, `kind` (`FileChangeKind`), `backend` (`FileWatchBackend`), and `info` ([FileInfo]).
<!-- @after base:sys:FileWatchEvent -->
```spec
local FileWatchEvent is ev: FileWatchEvent(path: 'README.md');
```

<!-- @before base:sys:FileWatchCollector -->
`FileWatchCollector` adapts a callback function to collect [FileWatchEvent] signals emitted by [FileWatcher].
<!-- @after base:sys:FileWatchCollector -->
```spec
local FileWatchCollector is col: FileWatchCollector(handler: local Function(FileWatchEvent is ev){});
```

<!-- @before base:sys:Process -->
`Process` spawns external OS commands (`execute`, `measure`), reads command-line arguments (`rawArgs`), and captures exit codes and stdout/stderr output.
<!-- @after base:sys:Process -->
```spec
local Array of String is args: Process:rawArgs();
```

<!-- @before base:sys:CliArgs -->
`CliArgs` parses raw process `(argc, argv)` globals into structured argument lists and key-value maps for CLI tools (also used internally by `base:cli:Cli`).
<!-- @after base:sys:CliArgs -->
```spec
local Array of String is raw: CliArgs:rawArgsFromGlobals();
```

<!-- @before base:sys:Conditional -->
`Conditional` provides Spec's expression-based control flow (`if`, `try`, `match`) and exception-style unwinding guards. Every class inherits `Conditional` helpers for `if({ cond }, { ... }, { ... })`.
<!-- @after base:sys:Conditional -->
```spec
local String is label: if({ 2 > 1 }, { 'yes' }, { 'no' });
```

<!-- @before base:sys:Loops -->
`Loops` provides Spec's `while({ cond }, { body })` and `loop(vars:, evaluate:, iterate:)` runtime runners backing [Loop] and iteration control.
<!-- @after base:sys:Loops -->
```spec
local Int is i: 0;
while({ i < 3 }, { i: i + 1; });
```

<!-- @before base:sys:Defer -->
`Defer` registers cleanup callbacks (`push(action:)`) that execute in LIFO order when the enclosing scope exits, ensuring native handles and allocations are released even on early return.
<!-- @after base:sys:Defer -->
```spec
local Int is buf: Mem:alloc(bytes: 64);
Defer:push(action: local Function(){ Mem:free(ptr: buf); });
```

<!-- @before base:sys:Thread -->
`Thread` is the thin Spec wrapper over OS threads, mutexes (`mutexCreate`, `mutexLock`, `mutexUnlock`, `mutexDestroy`), condition variables (`condCreate`, `condWait`, `condSignal`, `condBroadcast`), and scheduler yielding (`yield`).

Direct thread spawning (`threadSpawn` / `threadJoin`) is compiler-restricted to `base:sys:thread`, and raw mutex handle calls (`mutexCreate` / `mutexDestroy` / `mutexLock` / `mutexUnlock`) are restricted to `base:sys`. User code should use `ThreadScope`, `||T||`, `|Scalar|`, `>>T<<`, or `base:sys:thread:Mutex`, calling `Thread` directly only for `currentId()`, `yield()`, or condition variables.
<!-- @after base:sys:Thread -->
```spec
local Int is tid: Thread:currentId();
Thread:yield();
```

<!-- @before base:sys:SpinLock -->
`SpinLock` is a lightweight mutual-exclusion lock (`lock()`, `unlock()`, `withLock(body:)`) with bounded spin + `Thread:yield()` backoff for tiny, short-held critical sections shared between OS threads. Prefer `withLock(body:)` so `Defer` guarantees unlock on exit or unwind, and never hold a `SpinLock` across I/O or blocking calls (use `Mutex` or `||T||` instead).
<!-- @after base:sys:SpinLock -->
```spec
local SpinLock is lk: ();
lk:withLock(body: local Function(){
	# Brief shared-state update
});
```

<!-- @before base:sys:Locked -->
`Locked` is the ARC-managed mutex wrapper backing Spec's language-level `||T||` shared mutable object type. Exposes `with(action:)` (guaranteed `Defer` unlock) and `set(value:)`.
<!-- @after base:sys:Locked -->
```spec
local ||Array of String|| is shared: Array();
shared:with(action: local Function(Array of String is arr){
	arr:add(item: 'ready');
});
```

<!-- @before base:sys:Parallel -->
`Parallel` provides low-level parallel loop execution (`run`, `runScoped`) across worker threads and `sync(...)` barriers; higher-level code should usually prefer `base:sys:thread:ThreadPool`.
<!-- @after base:sys:Parallel -->
```spec
Parallel:runScoped(threads: 4, iterations: 16, worker: local Function(Int is i){
	# Process iteration i
});
```

<!-- @before base:sys:Simd -->
`Simd` exposes vectorized 4-lane float/int memory operations (`fill4`, `add4`, `sub4`) for pixel blending, audio mixing, and numeric kernels.
<!-- @after base:sys:Simd -->
```spec
local Boolean is ok: Cpu:hasSimd();
```

<!-- @before base:sys:Cpu -->
`Cpu` queries host processor capabilities (`hasSimd()`, `hasAvx2()`, core count) at runtime so compute kernels can choose optimal code paths.
<!-- @after base:sys:Cpu -->
```spec
local Boolean is avx: Cpu:hasAvx2();
```

<!-- @before base:sys:Window -->
`Window` is the low-level OS windowing handle (`open`, `pollEventRaw`, `present`, `setClipboard`, `getClipboard`, `close`). UI applications should normally use `base:suit:SuitWindow` and `base:suit:SuitApp` rather than calling `Window` directly.
<!-- @after base:sys:Window -->
```spec
# Prefer base:suit:SuitApp and base:suit:SuitWindow for application windows.
```

<!-- @before base:sys:Font -->
`Font` loads TrueType/OpenType fonts (`load`, `loadMemory`, `loadDefault`) and rasterizes/measures glyphs for `base:fabric:DrawContext` and `base:suit`.
<!-- @after base:sys:Font -->
```spec
local Font is f: Font:loadDefault();
```

<!-- @before base:sys:OpenTypeGpos -->
`OpenTypeGpos` parses OpenType `GPOS` kerning and positioning tables from raw font bytes so text renderers apply accurate glyph pair kerning.
<!-- @after base:sys:OpenTypeGpos -->
```spec
local OpenTypeGpos is gpos: OpenTypeGpos();
gpos:destroy();
```

<!-- @before base:sys:Vulkan -->
`Vulkan` wraps offscreen and windowed Vulkan GPU device/pipeline setup (`create`, `createOffscreen`, `setMesh`, `render`) used by `base:mold` and `VulkanViewport`.
<!-- @after base:sys:Vulkan -->
```spec
# See base:scrap:VulkanViewport or base:mold:SpirvBuilder for high-level GPU usage.
```

<!-- @before base:sys:AudioDevice -->
`AudioDevice` is the low-level OS PCM playback floor (`open`, `write`, `drain`, `close`); prefer `base:audio:Audio` in application code.
<!-- @after base:sys:AudioDevice -->
```spec
# Prefer base:audio:Audio:open(...) for application audio output.
```

<!-- @before base:sys:Ansi -->
`Ansi` emits ANSI/VT terminal escape sequences (`esc()`, cursor movement, SGR colors) and queries `terminalWidth()` / `terminalHeight()` for CLI tools like `base:cleo`.
<!-- @after base:sys:Ansi -->
```spec
local Int is cols: Ansi:terminalWidth();
```

<!-- @before base:sys:Output -->
`Output` writes formatted lines to standard output (`line(text:)`, `consOut(text:)`) for CLI applications and tests.
<!-- @after base:sys:Output -->
```spec
Output:line(text: 'Build complete.');
```

<!-- @before base:sys:Stderr -->
`Stderr` writes diagnostic lines to standard error (`line(text:)`) so errors and warnings stay separate from piped stdout data.
<!-- @after base:sys:Stderr -->
```spec
Stderr:line(text: 'Warning: fallback mode active.');
```

<!-- @before base:sys:Input -->
`Input` reads lines or raw bytes from standard input (`readLine`, `readBytes`, `consIn`) for interactive terminal programs.
<!-- @after base:sys:Input -->
```spec
# Input():readLine(onLine: local Function(String is line){});
```

<!-- @before base:sys:InputHandler -->
`InputHandler` is the callback interface (`onInput(action:)`) used by `Input:consIn` to receive terminal input events.
<!-- @after base:sys:InputHandler -->
```spec
# Subclass InputHandler and override onInput(String is action).
```

<!-- @before base:sys:Logger -->
`Logger` provides leveled (`DEBUG`..`ERROR`) tagged logging (`log`, `formatLine`) to stderr and/or a log file.
<!-- @after base:sys:Logger -->
```spec
local Logger is log: Logger(tag: 'server', minLevel: 1);
log:log(level: 1, message: 'Listening on :8080');
```

<!-- @before base:sys:Introspection -->
`Introspection` provides runtime object identity and reference-count diagnostics (`objectHash`, `sameRef`, `heldCount`) used by collections, caches, and tests.
<!-- @after base:sys:Introspection -->
```spec
local Boolean is same: Introspection:sameRef(a: obj1, b: obj2);
```

<!-- @before base:sys:Reflection -->
`Reflection` queries compile-time source location metadata (`class()`, `method()`, `file()`) for error reporting (`SpecError`) and logging.
<!-- @after base:sys:Reflection -->
```spec
local String is clsName: Reflection:class();
```

<!-- @before base:sys:SourceLocation -->
`SourceLocation` is a `Form` value type storing a source file path (`file`), one-based `line` and `col`, and span `length` for stack traces and compiler/test diagnostics.
<!-- @after base:sys:SourceLocation -->
```spec
local SourceLocation is loc: (file: 'Main.spec', line: 10, col: 4);
local Int is ln: loc:line;
```

<!-- @before base:sys:StackFrame -->
`StackFrame` is a `Form` value type pairing a [SourceLocation] (`location`) with `className` and `methodName` to represent one frame in a call stack or error trace.
<!-- @after base:sys:StackFrame -->
```spec
local StackFrame is frame: (location: SourceLocation(file: 'Main.spec', line: 1, col: 1), className: 'Main', methodName: 'run');
local String is method: frame:methodName;
```

<!-- @before base:sys:Lazy -->
`Lazy` defers evaluating an expensive initializer (`lazy(init:)`) until its value is first requested, caching the result thereafter.
<!-- @after base:sys:Lazy -->
```spec
# Use Lazy:lazy(init: { ... }) for deferred one-time initialization.
```

<!-- @before base:sys:OsDispatch -->
`OsDispatch` runs platform-specific closures (`linux()`, `macos()`, `windows()`) cleanly without scattering raw OS checks across application code.
<!-- @after base:sys:OsDispatch -->
```spec
OsDispatch():linux(action: { Output:line(text: 'Running on Linux'); });
```
<!-- @end -->
