# `cleopi:util` Symbol Guides

Centralized constants for CleoPi benchmark defaults, atomic slot offsets, and ANSI 256-color codes.

<!-- @before cleopi:util:CleoPiConstants -->
`CleoPiConstants` holds default thread/point/refresh/grid settings, `PI_EXACT`, `PiTelemetry` atomic slot indices, and Cleo palette codes as `held` members.
<!-- @after cleopi:util:CleoPiConstants -->
```spec
local Int is defaultThreads: CleoPiConstants:DEFAULT_THREADS;
local Int is defaultPoints: CleoPiConstants:DEFAULT_POINTS;
```
<!-- @end -->
