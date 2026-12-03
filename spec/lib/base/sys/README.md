# `base:sys` & `base:sys:thread`

Core system I/O, control-flow providers, high-resolution timing, filesystem & native file-watching, child processes, and structured concurrency wrappers over `base:sysinternal`.

> Related guides: [Structured Concurrency (`base:sys:thread`)](thread/README.md) · [Core (`base:core`)](../core/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

### Control Flow (Auto-Merged into Every `Class`)
- [`Conditional`](Conditional.spec) — `if`, `unless`, `try`, `noneOf`, `match(on:, when:)`, `match(when:)`.
- [`Loops`](Loops.spec) — `while`, scoped `while`, `loop`, `repeat`, `until`, `times`, `range`, `downto`, `rangeStep`, `each`, `forever`, `run`.

### Console, Filesystem & Native File Watching
- [`Output`](Output.spec), [`Stderr`](Stderr.spec), [`Input`](Input.spec), [`Ansi`](Ansi.spec) — Console streams and ANSI terminal styling.
- [`File`](File.spec), [`Dir`](Dir.spec), [`Path`](Path.spec), [`FileInfo`](FileInfo.spec), [`FileError`](FileError.spec), [`Uri`](Uri.spec) — Synchronous and async file I/O, directory traversal, path manipulation, and OS config/cache URIs.
- [`FileWatcher`](FileWatcher.spec), [`FileWatchEvent`](FileWatchEvent.spec), [`FileWatchCollector`](FileWatchCollector.spec), [`FileChangeKind`](FileChangeKind.spec), [`FileWatchBackend`](FileWatchBackend.spec) — Cross-platform filesystem watcher (Linux inotify, macOS FSEvents/kqueue, Windows ReadDirectoryChanges, plus fallback polling) with event debouncing.

### Processes, Timing, Memory & Concurrency
- [`Process`](Process.spec), [`CliArgs`](CliArgs.spec), [`OsDispatch`](OsDispatch.spec) — Subprocess execution and OS integration.
- [`Time`](Time.spec), [`DateTime`](DateTime.spec) — Monotonic/wall clocks and calendar date/time formatting.
- [`Mem`](Mem.spec), [`Buf`](Buf.spec), [`Box`](Box.spec), [`Defer`](Defer.spec), [`Lazy`](Lazy.spec), [`SpinLock`](SpinLock.spec), [`Parallel`](Parallel.spec) — Memory buffers, RAII `Defer`, lazy init, spin locks, and parallel loops.
- **Structured Concurrency**: [`base:sys:thread`](thread/README.md) (`ThreadScope`, `Task`, `Channel`, `Flow`, `Shared`, `ReadOnly`).

---

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'sys', [as Output(), as File(), as Parallel()]],
	['base', 'sys', 'thread', [ThreadScope, Task]]
];

if({ fileExists(path: 'config.json') }, {
	local String is raw: fileRead(path: 'config.json', default: '{}');
	line('Loaded ' . (raw:length() as String) . ' bytes');
});

while([Int is i: 0], { i < 3 }, {
	line('Step ' . (i as String));
	i++;
});
```
