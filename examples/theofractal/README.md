# TheoFractal

Interactive terminal fractal explorer rendering 7 fractals (Mandelbrot, Julia, Burning Ship, Sierpinski, Koch Snowflake, Barnsley Fern, Dragon Curve) with 4-wide SIMD, multi-threaded `Parallel` scanlines, 2×2 SSAA, and deep zoom on `base:theo`.

## Highlights

- `base:sys:Simd` + `Parallel` compute kernels (`MandelbrotFractal`, `JuliaFractal`, `BurningShipFractal`, `BarnsleyFernFractal`).
- Color themes, palette rotation, mouse/keyboard pan & zoom, and floating `NavOverlay`.

## Build, Run & Test

```bash
bin/specbuild examples/theofractal/theofractal.json --release
bin/theofractal
bin/specunit --spec=bin/spec --tests=examples/theofractal/tests
```
