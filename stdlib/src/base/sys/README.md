# `base:sys` & `base:sys:thread`

Core system I/O, control-flow providers, high-resolution timing, filesystem & native file-watching, child processes, and structured concurrency wrappers over `base:sysinternal`.

> Related guides: [Structured Concurrency (`base:sys:thread`)](thread/README.md) · [Core (`base:core`)](../core/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

### Control Flow (Auto-Merged into Every `Class`)
- [`Conditional`](Conditional.spec) — `if` (with `else if` / `else` / `finally`), `unless`, `try ... guard`, `noneOf`, `match val when [ ... ]`, `match [ ... ]`.
- [`Loops`](Loops.spec) — `while`, `repeat`, `until`, `times`, `range`, `downto`, `rangeStep`, `each`, `forever`, `run`.

### Console, Filesystem & Native File Watching
- [`Output`](Output.spec), [`Stderr`](Stderr.spec), [`Input`](Input.spec), [`Ansi`](Ansi.spec) — Console streams and ANSI terminal styling.
- [`File`](File.spec), [`Dir`](Dir.spec), [`Path`](Path.spec), [`FileInfo`](FileInfo.spec), [`FileError`](FileError.spec), [`Uri`](Uri.spec) — Synchronous and async file I/O, directory traversal, path manipulation, and OS config/cache URIs.
- [`FileWatcher`](FileWatcher.spec), [`FileWatchEvent`](FileWatchEvent.spec), [`FileWatchCollector`](FileWatchCollector.spec), [`FileChangeKind`](FileChangeKind.spec), [`FileWatchBackend`](FileWatchBackend.spec) — Cross-platform filesystem watcher (Linux inotify, macOS FSEvents/kqueue, Windows ReadDirectoryChanges, plus fallback polling) with event debouncing.

### Processes, Timing, Memory, Platform & Concurrency
- [`Loadable`](Loadable.spec), [`AudioError`](AudioError.spec), [`AudioDevice`](AudioDevice.spec) — Package-loading contract and native audio device/error types.
- [`Process`](Process.spec), [`ProcessPipe`](ProcessPipe.spec), [`Pty`](Pty.spec), [`CliArgs`](CliArgs.spec), [`OsDispatch`](OsDispatch.spec), [`Bundle`](Bundle.spec), [`Cpu`](Cpu.spec), [`Logger`](Logger.spec) — Subprocess execution, pipes/PTYs, CPU/bundle helpers, and OS integration.
- [`Time`](Time.spec), [`DateTime`](DateTime.spec) — Monotonic/wall clocks and calendar date/time formatting.
- [`Mem`](Mem.spec), [`Buf`](Buf.spec), [`Box`](Box.spec), [`FileStream`](FileStream.spec), [`Defer`](Defer.spec), [`Lazy`](Lazy.spec), [`SpinLock`](SpinLock.spec), [`SyncQueue`](SyncQueue.spec), [`Locked`](Locked.spec), [`Parallel`](Parallel.spec), [`Thread`](Thread.spec), [`Simd`](Simd.spec) — Memory buffers, streaming I/O, automatic cleanup (`Defer`), lazy initialization, locks, `>>T<<`/`||T||` runtimes, threads, and vector math helpers.
- [`Reflection`](Reflection.spec), [`Introspection`](Introspection.spec), [`SourceLocation`](SourceLocation.spec), [`StackFrame`](StackFrame.spec) — Runtime type metadata and stack traces.
- [`Window`](Window.spec), [`Font`](Font.spec), [`OpenTypeGpos`](OpenTypeGpos.spec), [`Vulkan`](Vulkan.spec) — Native windowing, pure-Spec TrueType/emoji font engine (`base:sys:font` on Linux and Windows; CoreText on macOS), and Vulkan surface/device wrappers.
- **Structured Concurrency**: [`base:sys:thread`](thread/README.md) (`ThreadScope`, `Task`, `TaskWorker`, `ServiceWorker`, `ServiceHandle`, `ThreadControl`, `ThreadPool`, `Mutex`, `RowSlice`, `ThreadError`).

---

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'sys', as Output()],
	['base', 'sys', as File()],
	['base', 'sys', as Parallel()],
	['base', 'sys', 'thread', [ThreadScope, Task]]
];

if { fileExists(path: 'config.json') } then {
	local String is raw: fileRead(path: 'config.json', default: '{}');
	line("Loaded {{raw:length()}} bytes");
}

local Int is i: 0;
while { i < 3 } {
	line("Step {{i}}");
	i++;
}
```
