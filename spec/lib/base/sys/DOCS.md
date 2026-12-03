# `base:sys` Symbol Guides

Comprehensive examples for `Loops`, `Conditional`, `File`, `Dir`, `Path`, `Process`, and `FileWatcher`.

---

## `Loops` Examples

<!-- @before base:sys:Loops:while -->
Executes `iteration` repeatedly as long as `evaluate` returns `true`.
<!-- @after base:sys:Loops:while -->
```spec
local Int is n: 3;
while({ n > 0 }, {
	line('Countdown: ' . (n as String));
	n: n - 1;
});
```

<!-- @before base:sys:Loops:loop -->
Scoped `while` loop that declares loop-local state (`vars`) initialized once before the first `evaluate` check.
<!-- @after base:sys:Loops:loop -->
```spec
loop([Int is i: 0, Int is sum: 0], { i < 5 }, {
	sum: sum + i;
	i: i + 1;
});
```

<!-- @before base:sys:Loops:repeat -->
Runs `worker` up to `count` times, passing the 0-based index; returning `false` from `worker` breaks early.
<!-- @after base:sys:Loops:repeat -->
```spec
repeat(count: 5, worker: local Function of Boolean(Int is idx){
	if({ idx == 3 }, { return false; });
	line('Iteration ' . (idx as String));
	return true;
});
```

<!-- @before base:sys:Loops:times -->
Executes `worker` exactly `count` times with no index parameter.
<!-- @after base:sys:Loops:times -->
```spec
times(count: 3, worker: {
	line('Tick');
});
```

<!-- @before base:sys:Loops:until -->
Executes `iteration` at least once, continuing until `evaluate` returns `true`.
<!-- @after base:sys:Loops:until -->
```spec
local Int is attempts: 0;
until({ attempts >= 3 }, {
	attempts: attempts + 1;
});
```

<!-- @before base:sys:Loops:range -->
Iterates `i` from `start` (inclusive) up to `end` (exclusive).
<!-- @after base:sys:Loops:range -->
```spec
range(start: 0, end: 4, worker: local Function(Int is i){
	line('i = ' . (i as String));
});
```

<!-- @before base:sys:Loops:downto -->
Counts downward from `start` (inclusive) down to `end` (inclusive).
<!-- @after base:sys:Loops:downto -->
```spec
downto(start: 3, end: 1, worker: local Function(Int is i){
	line('T-' . (i as String));
});
```

<!-- @before base:sys:Loops:rangeStep -->
Iterates from `start` to `end` advancing by `step` (positive or negative).
<!-- @after base:sys:Loops:rangeStep -->
```spec
rangeStep(start: 0, end: 10, step: 2, worker: local Function(Int is i){
	line('Even: ' . (i as String));
});
```

<!-- @before base:sys:Loops:each -->
Iterates over each element in a list, passing each item to `action`.
<!-- @after base:sys:Loops:each -->
```spec
each(list: ['alpha', 'beta', 'gamma'], action: local Function(String is item){
	line(item);
});
```

<!-- @before base:sys:Loops:forever -->
Loops until `worker` returns `false`, useful for event or polling loops.
<!-- @after base:sys:Loops:forever -->
```spec
local Int is ticks: 0;
forever(worker: local Function of Boolean(){
	ticks: ticks + 1;
	return ticks < 3;
});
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
unless({ cached }, {
	line('Cache miss — rebuilding index');
});
```

<!-- @before base:sys:Conditional:match -->
Pattern-matches `on` against a map of `when` branches (supports enum variants with payload destructuring).
<!-- @after base:sys:Conditional:match -->
```spec
Enum is Status { OK, RETRY, FAIL }

local Status is st: Status:OK;
match(on: st, when: [
	Status:OK:    { line('Succeeded'); },
	Status:RETRY: { line('Retrying'); },
	Status:FAIL:  { line('Failed'); }
]);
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

local Array of String is names: dirList(path: 'spec/lib/base');
local Int is i: 0;
while({ i < names:length() }, {
	local String is full: join(a: 'spec/lib/base', b: names:get(index: i));
	i: i + 1;
});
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
