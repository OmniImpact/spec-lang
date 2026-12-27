# `base:chart`

Layered, theme-aware, reactive vector chart widget for Suit with built-in crosshair hover feedback, tooltip overlays, semantic color resolution, and threshold-based tint blending.

> Related guides: [Reactive Wrappers (`base:stitch`)](../stitch/README.md) · [2D Rasterizers (`base:loom`)](../loom/README.md) · [Drawing Context (`base:fabric`)](../fabric/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Architecture & Packages

`Chart` is a Suit `Node` that builds a [`ChartViewport`](ChartViewport.spec) from its current layout bounds, paints each visible [`IChartLayer`](IChartLayer.spec) in order onto `DrawContext`, and aggregates `hoverText(relX:, vp:)` across visible layers for the interactive crosshair/tooltip overlay.

| Package | Type | Role | File |
|---|---|---|---|
| `base:chart` | `Chart` | `Node` hosting an ordered stack of `IChartLayer`s, value bounds (`minY`/`maxY`), padding, and hover overlay | [Chart.spec](Chart.spec) |
| `base:chart` | `IChartLayer` | Contract for composable layers (`layerName`, `isVisible`, `setVisible`, `bindDirty`, `dispose`, `draw`, `hoverText`) | [IChartLayer.spec](IChartLayer.spec) |
| `base:chart` | `ChartViewport` | Plot-area bounds, coordinate mapping (`xForIndex`, `indexForX`, `yForValue`), and contrast-aware color lookup | [ChartViewport.spec](ChartViewport.spec) |
| `base:chart` | `ChartSeries` | Named `Array of Float` data series styled with `ChartColor`, `fillAlpha`, and `strokeWidthPt` | [ChartSeries.spec](ChartSeries.spec) |
| `base:chart` | `ChartColor` | Enum of semantic theme tokens (`POSITIVE`, `NEGATIVE`, `NEUTRAL`, `ALERT`, `HINT`, `PASSIVE`, `ACCENT`, `FOREGROUND`, `MUTED`) | [ChartColor.spec](ChartColor.spec) |
| `base:chart` | `ChartColorRule` / `ChartThreshold` | Value-based color rule blending `baseColor` with the highest matching `value >= threshold` tint | [ChartColorRule.spec](ChartColorRule.spec), [ChartThreshold.spec](ChartThreshold.spec) |
| `base:chart` | `ChartAnnotation` | Horizontal reference line descriptor (`value`, `label`, `color`) | [ChartAnnotation.spec](ChartAnnotation.spec) |
| `base:chart` | `ChartLegend` / `ChartLegendItem` | Horizontal inline legend strip pairing color swatches with short labels | [ChartLegend.spec](ChartLegend.spec), [ChartLegendItem.spec](ChartLegendItem.spec) |
| `base:chart:layer` | `GridLayer` | Plot surface, grid lines, border, Y-axis labels, and optional X-axis labels | [GridLayer.spec](layer/GridLayer.spec) |
| `base:chart:layer` | `AnnotationLayer` | Dashed labeled horizontal reference lines driven by `ChartAnnotation`s | [AnnotationLayer.spec](layer/AnnotationLayer.spec) |
| `base:chart:layer:graph` | `LineLayer` | Unstacked multi-series line chart with optional area fill and `LineOverlapMode` | [LineLayer.spec](layer/graph/LineLayer.spec) |
| `base:chart:layer:graph` | `StackedLineLayer` | Cumulatively stacked area + top-line chart with two-pass fill/stroke | [StackedLineLayer.spec](layer/graph/StackedLineLayer.spec) |
| `base:chart:layer:graph` | `BarLayer` | Evenly spaced vertical bars with optional per-bar colors, color rule, and labels | [BarLayer.spec](layer/graph/BarLayer.spec) |
| `base:chart:layer:graph` | `ArcGaugeLayer` | Circular arc gauge with primary value label, bottom label, and threshold coloring | [ArcGaugeLayer.spec](layer/graph/ArcGaugeLayer.spec) |
| `base:chart:layer:graph` | `LineOverlapMode` | Multi-series stroke overlap compositing (`OVERWRITE`, `BLEND`, `TINT_BLEND`) | [LineOverlapMode.spec](layer/graph/LineOverlapMode.spec) |

---

## Semantic Colors & Threshold Rules

Layers never hardcode RGB literals. Every color is a [`ChartColor`](ChartColor.spec) enum resolved dynamically via `ChartViewport:resolveColor(theme:, color:)`, which lifts dark-mode tints and deepens light-mode tints automatically so lines, gauges, and annotations stay readable across themes.

[`ChartColorRule`](ChartColorRule.spec) pairs a `baseColor` with ordered [`ChartThreshold`](ChartThreshold.spec) entries (`value`, `color`, `blend`). For any datum `v`, the highest threshold with `v >= threshold:value` blends its tint into `baseColor` by `blend` (`0.0..1.0`).

---

## Layer Lifecycle & Reactive `base:stitch` Wrappers

- `Chart` automatically calls `bindDirty(onDirty:)` on every layer passed to `init` or `addLayer`. Calling `setLayers` or `removeLayer` calls `dispose()` on removed layers so emitter subscriptions never leak.
- Toggling visibility via `chart:setLayerVisible(name:, next:)` updates the matching layer and triggers redraw.
- For reactive emitter-driven dashboards, import the matching wrappers from **`base:stitch`**: `Chart`, `GridLayer`, `AnnotationLayer`, `LineLayer`, `StackedLineLayer`, `BarLayer`, and `ArcGaugeLayer` (each binds `base:signal` emitters directly to the underlying chart/layer).

---

## Example: Multi-Layer Line Chart with Threshold & Legend

```spec
merge [[String]] is using: [
	['base', 'chart', [Chart, ChartAnnotation, ChartColor, ChartColorRule, ChartLegend, ChartLegendItem, ChartSeries, ChartThreshold]],
	['base', 'chart', 'layer', [AnnotationLayer, GridLayer]],
	['base', 'chart', 'layer', 'graph', [LineLayer, LineOverlapMode]],
	['base', 'struct', Array],
	['base', 'suit', 'layout', Column]
];

local ChartColorRule is cpuRule: (
	baseColor: ChartColor:POSITIVE,
	thresholds: Array([
		ChartThreshold(value: 70.0, color: ChartColor:NEUTRAL, blend: 0.7),
		ChartThreshold(value: 90.0, color: ChartColor:ALERT, blend: 0.85)
	])
);

local Chart is cpuChart: (
	minY: 0.0,
	maxY: 100.0,
	heightPt: 140.0,
	layers: Array([
		GridLayer(rows: 4, cols: 6, unitSuffix: '%'),
		LineLayer(
			name: 'cpu',
			series: Array([
				ChartSeries(name: 'Total', values: Array([18.0, 34.0, 52.0, 74.0, 68.0, 91.0]), color: ChartColor:ACCENT, fillAlpha: 36)
			]),
			colorRule: cpuRule,
			useSeriesColor: false,
			unitSuffix: '%',
			overlapMode: LineOverlapMode:TINT_BLEND
		),
		AnnotationLayer(
			annotations: Array([
				ChartAnnotation(value: 80.0, label: 'Target', color: ChartColor:HINT)
			])
		)
	])
);

local ChartLegend is legend: (
	items: Array([
		ChartLegendItem(label: 'Total CPU', color: ChartColor:POSITIVE),
		ChartLegendItem(label: 'Target', color: ChartColor:HINT)
	])
);

local Column is panel: (gapPt: 6.0, children: Array([cpuChart, legend]));
```
