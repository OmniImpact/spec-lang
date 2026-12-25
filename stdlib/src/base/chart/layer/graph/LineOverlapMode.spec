#! Package base:chart:layer:graph
#! Overlap compositing mode for multi-series line graphs.

## Controls how overlapping stroke pixels from multiple series are combined.
Enum is LineOverlapMode{
	replace [String] is namespace: ['base', 'chart', 'layer', 'graph'];

	## Draws each series stroke in painter's order (later series overwrite earlier ones).
	OVERWRITE,
	## Averages overlapping stroke colors equally per pixel.
	BLEND,
	## Weights overlapping stroke colors by chroma so tinted series remain visible under neutral lines.
	TINT_BLEND
}
