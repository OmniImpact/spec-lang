# `cleodbg:util` Symbol Guides

Centralized constants for CleoDbg defaults, limits, ANSI colors, and empty-state labels.

<!-- @before cleodbg:util:CleoDbgConstants -->
`CleoDbgConstants` groups timeout/frame defaults, ANSI 256-color palette codes, placeholder messages, and REPL prompt strings as `held` members so coordinators, views, and tests share a single source of truth.
<!-- @after cleodbg:util:CleoDbgConstants -->
```spec
local Int is timeout: CleoDbgConstants:DEFAULT_TIMEOUT_MS;
local Int is maxFrames: CleoDbgConstants:MAX_BACKTRACE_FRAMES;
```
<!-- @end -->
