# SvgRender

A pure-Spec CIMV CLI example app that rasterizes SVG files using `base:fabric:svg:SvgRenderer` and `base:fabric:PixelCanvas` and exports `.bmp` or `.ppm` images with zero external dependencies.

## Build & Run

```bash
bin/specbuild examples/svgrender/svgrender.json
bin/svgrender -i utilities/specifide/resources/icons/app-icon.svg -o /tmp/icon.bmp -s 256
```

## Tests

```bash
bin/specunit -t examples/svgrender/tests
```
