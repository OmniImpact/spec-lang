# `base:chart` Symbol Guides

<!-- @before base:chart:Chart -->
`Chart` composes an ordered `Array of IChartLayer` onto `DrawContext`, builds a `ChartViewport` from its layout bounds, and renders a crosshair + aggregated tooltip overlay when `showOverlay` is `true`. Use `addLayer`, `setLayers`, `removeLayer`, and `setLayerVisible` to manage layers without leaking reactive subscriptions.
<!-- @after base:chart:Chart -->
```spec
local Chart is chart: (
	minY: 0.0,
	maxY: 100.0,
	plotPadLeftPt: 36.0,
	heightPt: 140.0,
	showOverlay: true,
	layers: Array([
		GridLayer(rows: 4, cols: 6, unitSuffix: '%'),
		LineLayer(series: Array([ChartSeries(name: 'Load', values: Array([10.0, 25.0, 40.0]))]))
	])
);
```
<!-- @end -->

<!-- @before base:chart:IChartLayer -->
Implement `IChartLayer` to build custom chart renderers (overlays, scatter plots, heatmaps, bands). `Chart` calls `bindDirty` when attached, `draw` on each paint, `hoverText` during pointer hover, and `dispose` on removal.
<!-- @end -->

<!-- @before base:chart:ChartViewport -->
`ChartViewport` carries pixel plot bounds (`plotX`, `plotY`, `plotW`, `plotH`), DPI `scaleFactor`, and Y-axis range (`minY`, `maxY`). Helper methods map data coordinates cleanly:
- `xForIndex(index:, total:)` -> `Float`
- `indexForX(x:, total:)` -> `Int`
- `yForValue(value:)` -> `Float`
- `ChartViewport:resolveColor(theme:, color:)` -> contrast-boosted `Color`
- `ChartViewport:paletteAt(idx:)` -> rotating semantic `ChartColor`
<!-- @end -->

<!-- @before base:chart:ChartSeries -->
`ChartSeries` describes a single named numeric series (`name`, `values: Array of Float`, `color: ChartColor`, `fillAlpha`, `strokeWidthPt`) consumed by `LineLayer` and `StackedLineLayer`.
<!-- @after base:chart:ChartSeries -->
```spec
local ChartSeries is s: (
	name: 'Memory',
	values: Array([32.5, 40.0, 44.2, 48.9]),
	color: ChartColor:ACCENT,
	fillAlpha: 44,
	strokeWidthPt: 1.8
);
```
<!-- @end -->

<!-- @before base:chart:ChartColor -->
`ChartColor` enumerates semantic theme-resolved chart colors (`POSITIVE`, `NEGATIVE`, `NEUTRAL`, `ALERT`, `HINT`, `PASSIVE`, `ACCENT`, `FOREGROUND`, `MUTED`). Contrast against the active surface luminance is adjusted automatically by `ChartViewport:resolveColor`.
<!-- @end -->

<!-- @before base:chart:ChartColorRule -->
`ChartColorRule` blends `baseColor` toward the highest matching `ChartThreshold` (`value >= threshold:value`) using `threshold:blend` (`0.0..1.0`).
<!-- @after base:chart:ChartColorRule -->
```spec
local ChartColorRule is rule: (
	baseColor: ChartColor:POSITIVE,
	thresholds: Array([
		ChartThreshold(value: 60.0, color: ChartColor:NEUTRAL, blend: 0.65),
		ChartThreshold(value: 85.0, color: ChartColor:ALERT, blend: 0.85)
	])
);
```
<!-- @end -->

<!-- @before base:chart:ChartThreshold -->
`ChartThreshold` associates a minimum numeric `value` with a semantic `ChartColor` tint and `blend` weight (default `0.65`) for `ChartColorRule`.
<!-- @end -->

<!-- @before base:chart:ChartAnnotation -->
`ChartAnnotation` describes a single horizontal reference line (`value`, `label`, `color`) rendered by `AnnotationLayer`.
<!-- @end -->

<!-- @before base:chart:ChartLegend -->
`ChartLegend` renders an inline horizontal strip of `ChartLegendItem` color swatches and labels scaled to the active `Theme`.
<!-- @after base:chart:ChartLegend -->
```spec
local ChartLegend is legend: (
	items: Array([
		ChartLegendItem(label: 'User', color: ChartColor:ACCENT),
		ChartLegendItem(label: 'System', color: ChartColor:ALERT)
	])
);
```
<!-- @end -->

<!-- @before base:chart:layer:GridLayer -->
`GridLayer` draws the subtle plot surface background, horizontal/vertical grid lines (`rows`, `cols`), optional border, Y-axis tick labels (`unitSuffix`), and optional `xLabels`.
<!-- @after base:chart:layer:GridLayer -->
```spec
local GridLayer is grid: (
	rows: 4,
	cols: 6,
	showBackground: true,
	showBorder: true,
	showYLabels: true,
	xLabels: Array(['-60s', '-40s', '-20s', 'Now']),
	unitSuffix: '%',
	lineAlpha: 44
);
```
<!-- @end -->

<!-- @before base:chart:layer:AnnotationLayer -->
`AnnotationLayer` renders dashed horizontal reference lines and short labels for each `ChartAnnotation`.
<!-- @after base:chart:layer:AnnotationLayer -->
```spec
local AnnotationLayer is refs: (
	annotations: Array([
		ChartAnnotation(value: 80.0, label: 'Limit', color: ChartColor:ALERT)
	])
);
```
<!-- @end -->

<!-- @before base:chart:layer:graph:LineLayer -->
`LineLayer` renders one or more independent (unstacked) `ChartSeries` with optional area fill (`fillAlpha > 0`), sample windowing (`maxSamples`), threshold coloring (`colorRule` with `useSeriesColor: false`), and multi-series `overlapMode`.
<!-- @after base:chart:layer:graph:LineLayer -->
```spec
local LineLayer is lines: (
	series: Array([
		ChartSeries(name: 'RX', values: Array([12.0, 28.0, 19.0]), color: ChartColor:POSITIVE),
		ChartSeries(name: 'TX', values: Array([8.0, 14.0, 22.0]), color: ChartColor:ACCENT)
	]),
	fillAlpha: 24,
	maxSamples: 60,
	unitSuffix: ' MB/s',
	overlapMode: LineOverlapMode:TINT_BLEND
);
```
<!-- @end -->

<!-- @before base:chart:layer:graph:StackedLineLayer -->
`StackedLineLayer` stacks multiple `ChartSeries` cumulatively with two-pass filled bands and crisp top strokes. Uses `LoomLineAccum` for accurate stroke compositing under `overlapMode`.
<!-- @after base:chart:layer:graph:StackedLineLayer -->
```spec
local StackedLineLayer is stacked: (
	series: Array([
		ChartSeries(name: 'User', values: Array([20.0, 35.0, 30.0]), color: ChartColor:ACCENT),
		ChartSeries(name: 'Kernel', values: Array([5.0, 10.0, 12.0]), color: ChartColor:ALERT)
	]),
	useSeriesColor: true,
	fillAlpha: 77,
	unitSuffix: '%'
);
```
<!-- @end -->

<!-- @before base:chart:layer:graph:BarLayer -->
`BarLayer` draws evenly spaced vertical bars scaled to `ChartViewport:minY..maxY`, styled with per-bar `colors` or a `ChartColorRule`, optional background/border, and optional `barLabels`.
<!-- @after base:chart:layer:graph:BarLayer -->
```spec
local BarLayer is bars: (
	values: Array([24.0, 62.0, 48.0, 88.0]),
	colorRule: ChartColorRule(
		baseColor: ChartColor:POSITIVE,
		thresholds: Array([ChartThreshold(value: 80.0, color: ChartColor:ALERT, blend: 0.8)])
	),
	gapPx: 4.0,
	showBarLabels: true,
	barLabels: Array(['Q1', 'Q2', 'Q3', 'Q4'])
);
```
<!-- @end -->

<!-- @before base:chart:layer:graph:ArcGaugeLayer -->
`ArcGaugeLayer` draws a circular arc gauge sized to fit the `ChartViewport` plot box, with configurable `strokeWidthPt`, `cornerRadiusPt`, primary `label`, `bottomLabel`, and threshold tinting via `colorRule`.
<!-- @after base:chart:layer:graph:ArcGaugeLayer -->
```spec
local ArcGaugeLayer is gauge: (
	value: 72.0,
	label: '72%',
	bottomLabel: 'CPU',
	strokeWidthPt: 9.0,
	cornerRadiusPt: 2.0,
	colorRule: ChartColorRule(
		baseColor: ChartColor:POSITIVE,
		thresholds: Array([ChartThreshold(value: 70.0, color: ChartColor:NEUTRAL, blend: 0.7)])
	)
);
```
<!-- @end -->

<!-- @before base:chart:layer:graph:LineOverlapMode -->
`LineOverlapMode` selects how overlapping pixels from multiple line series are composited: `OVERWRITE` (painter's order), `BLEND` (equal per-pixel average), or `TINT_BLEND` (chroma-weighted so tinted series remain visible under neutral lines).
<!-- @end -->
