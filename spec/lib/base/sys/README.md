# `base:sys` & `base:sys:thread`

Core system I/O, control-flow providers, timing, filesystem, processes, and structured concurrency wrappers over `base:sysinternal`.

## Key Types

- **Control Flow**: `Conditional` (`if`, `unless`, `try`, `noneOf`, `match(on:, when:)`, `match(when:)`), `Loops` (`while`, scoped `while`, `loop`, `repeat`, `until`, `times`, `range`, `downto`, `rangeStep`, `each`, `forever`, `run`).
- **Console & Files**: `Output`, `Stderr`, `Input`, `File`, `Dir`, `Path`, `FileWatcher`, `Uri`, `Ansi`.
- **Processes & Timing**: `Process`, `Time`, `DateTime`, `CliArgs`, `OsDispatch`, `Defer`, `Lazy`, `Mem`, `Buf`, `Box`, `SpinLock`.
- **Concurrency (`base:sys` & `base:sys:thread`)**: `Parallel` (`run`, `sync`, `syncWith`), `ThreadScope`, `Task`, `Channel`, `Flow`, `ThreadError`.
- **Graphics / Audio PAL Wrappers**: `Window`, `Font`, `OpenTypeGpos`, `Vulkan`, `AudioDevice`.

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'sys', as Output()],
	['base', 'sys', as File()],
	['base', 'sys', as Parallel()],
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
