#! Package base:chart:layer:graph
#! Pure stacked-area + crisp top-line layer driven by [ChartColor] and [ChartColorRule].

## Renders one or more [ChartSeries] stacked cumulatively with two-pass fills and strokes.
Class of IChartLayer is StackedLineLayer{
	replace [String] is namespace: ['base', 'chart', 'layer', 'graph'];

	merge [[String]] is using: [
		['base', 'chart', [ChartColorRule, ChartSeries, ChartViewport, IChartLayer]],
		['base', 'chart', 'layer', 'graph', LineOverlapMode],
		['base', 'fabric', [Color, DrawContext, FillStyle, SolidFill]],
		['base', 'loom', LoomLineAccum],
		['base', 'struct', Array],
		['base', 'suit', Theme],
		['base', 'sys', as Time()]
	];

	String is name: 'stacked-line';
	Boolean is visible: true;
	Array of ChartSeries is series: Array();
	ChartColorRule is colorRule: ();
	Boolean is useSeriesColor: false;
	Int is fillAlpha: 77;
	Int is maxSamples: 0;
	String is unitSuffix: '%';
	LineOverlapMode is overlapMode: LineOverlapMode:OVERWRITE;
	local Function() is dirtyCb: local Function(){};
	local LoomLineAccum is lineAccum: ();
	local Boolean is slidingEnabled: false;
	local Int is lastDataMs: 0;
	local Int is sampleIntervalMs: 1000;
	local Float is shiftPhase: 0.0;
	local Int is prevCount: 0;
	local Boolean is isFullScroll: false;

	## Initializes a [StackedLineLayer] with static [series] and rendering options.
	replace Function is init(
		String is name: 'stacked-line',
		Boolean is visible: true,
		Array of ChartSeries is series: Array(),
		ChartColorRule is colorRule: (),
		Boolean is useSeriesColor: false,
		Int is fillAlpha: 77,
		Int is maxSamples: 0,
		String is unitSuffix: '%',
		LineOverlapMode is overlapMode: LineOverlapMode:OVERWRITE
	){
		:name: name;
		:visible: visible;
		:series: series;
		:colorRule: colorRule;
		:useSeriesColor: useSeriesColor;
		:fillAlpha: fillAlpha;
		:maxSamples: maxSamples;
		:unitSuffix: unitSuffix;
		:overlapMode: overlapMode;
	}

	replace Function of String is layerName(){ name }
	replace Function of Boolean is isVisible(){ visible }

	## Requests a chart redraw via the callback registered by [bindDirty].
	Function is markDirty(){
		local Function() is cb: dirtyCb;
		cb();
	}

	## Records a new data arrival so the first rendered frame already starts at `shiftPhase = 1.0`.
	Function is onDataUpdated(){
		if { slidingEnabled } then {
			local Int is nowMs: Time:monotonicMs();
			local Int is curCount: seriesCount();
			if { lastDataMs > 0 } then {
				local Int is dt: nowMs - lastDataMs;
				if { dt >= 100 && dt <= 5000 } then {
					sampleIntervalMs: if({ !isFullScroll }, { dt }, { (sampleIntervalMs + dt) / 2 });
				}
			}
			lastDataMs: nowMs;
			if { prevCount > 0 && curCount == prevCount && curCount >= 3 } then {
				isFullScroll: true;
				shiftPhase: 1.0;
			} else {
				prevCount: curCount;
				isFullScroll: false;
				shiftPhase: 0.0;
			}
		}
		markDirty();
	}

	local Function of Float is livePhase(Int is nowMs){
		if { !isFullScroll || lastDataMs <= 0 || sampleIntervalMs <= 0 } then { return 0.0; }
		local Float is elapsed: (nowMs - lastDataMs) as Float;
		local Float is p: 1.0 - (elapsed / (sampleIntervalMs as Float));
		if { p <= 0.0 } then { return 0.0; }
		if { p >= 1.0 } then { return 1.0; }
		return p;
	}

	replace Function of Boolean is stepAnimation(Int is nowMs){
		if { !slidingEnabled } then {
			slidingEnabled: true;
			prevCount: seriesCount();
			lastDataMs: nowMs;
			return false;
		}
		local Float is p: livePhase(nowMs: nowMs);
		shiftPhase: p;
		return p > 0.004;
	}

	replace Function is setVisible(Boolean is next){
		visible: next;
		markDirty();
	}
	replace Function is bindDirty(Function() is onDirty){ dirtyCb: onDirty; }
	## Subclass hook called during [dispose] before clearing the dirty callback.
	Function is onLayerDispose(){}

	replace Function is dispose(){
		onLayerDispose();
		lineAccum:dispose();
		dirtyCb: local Function(){};
	}

	local Function of Int is seriesCount(){
		local Int is n: maxSamples;
		if { n > 0 } then { return n; }
		times series:length() { (Int is s)
			local Int is len: series:get(index: s):values:length();
			if { len > n } then { n: len; }
		}
		return n;
	}

	replace Function of String is hoverText(Int is relX, ChartViewport is vp){
		if { !visible || series:length() == 0 } then { return ''; }
		local Int is count: seriesCount();
		if { count < 1 } then { return ''; }
		local Int is idx: vp:indexForX(x: relX, total: count);
		local Float is sum: 0.0;
		times series:length() { (Int is s)
			local ChartSeries is sr: series:get(index: s);
			local Int is pad: count - sr:values:length();
			if { pad < 0 } then { pad: 0; }
			if { idx >= pad } then {
				sum: sum + sr:values:get(index: idx - pad, default: 0.0);
			}
		}
		local Int is tenths: (sum * 10.0 + 0.5) as Int;
		local Int is whole: tenths / 10;
		local Int is frac: tenths % 10;
		return "{{whole}}.{{frac}}{{unitSuffix}}";
	}

	local Function is drawBandFill(
		DrawContext is ctx,
		ChartViewport is vp,
		Theme is theme,
		ChartSeries is sr,
		Array of Float is baseVals,
		Array of Float is topVals,
		Int is count,
		Int is bandAlpha
	){
		local Array of Float is xs: Array();
		local Array of Float is ys: Array();
		local Int is i: 0;
		while { i < count } {
			xs:add(item: vp:xForIndex(index: i, total: count));
			ys:add(item: vp:yForValue(value: topVals:get(index: i, default: 0.0)));
			i++;
		}
		local Int is k: count - 1;
		while { k >= 0 } {
			xs:add(item: vp:xForIndex(index: k, total: count));
			ys:add(item: vp:yForValue(value: baseVals:get(index: k, default: 0.0)));
			k: k - 1;
		}
		local Color is fillCol: if({ useSeriesColor }, {
			ChartViewport:resolveColor(theme: theme, color: sr:color)
		}, {
			ChartViewport:resolveColor(theme: theme, color: colorRule:baseColor)
		});
		ctx:fillPolygonStyledF(xs: xs, ys: ys, fill: SolidFill(colorA: fillCol:withAlphaByte(a: bandAlpha)) as FillStyle);
	}

	replace Function is draw(DrawContext is ctx, ChartViewport is inVp, Theme is theme){
		local Float is p: if({ isFullScroll }, { livePhase(nowMs: Time:monotonicMs()) }, { 0.0 });
		local ChartViewport is vp: if({ isFullScroll }, {
			ChartViewport(
				originX: inVp:originX, originY: inVp:originY, widthPx: inVp:widthPx, heightPx: inVp:heightPx,
				scaleFactor: inVp:scaleFactor, plotX: inVp:plotX, plotY: inVp:plotY, plotW: inVp:plotW, plotH: inVp:plotH,
				minY: inVp:minY, maxY: inVp:maxY, shiftPhase: p, slidingX: true
			)
		}, { inVp });
		if { !visible || vp:plotW <= 0 || vp:plotH <= 0 || series:length() == 0 } then { return; }
		local Int is count: seriesCount();
		if { count < 1 } then { return; }
		if { count == 1 } then {
			ctx:setClip(x: vp:plotX, y: vp:plotY, w: vp:plotW, h: vp:plotH);
			local Float is acc: 0.0;
			times series:length() { (Int is s)
				local ChartSeries is sr: series:get(index: s);
				local Float is v: sr:values:get(index: 0, default: 0.0);
				if { v < 0.0 } then { v: 0.0; }
				acc: acc + v;
				local Color is col: if({ useSeriesColor }, {
					ChartViewport:resolveColor(theme: theme, color: sr:color)
				}, {
					colorRule:resolve(value: v, theme: theme)
				});
				local Int is py: (vp:yForValue(value: acc) + 0.5) as Int;
				ctx:fillRect(x: vp:plotX + vp:plotW - 4, y: py - 2, w: 4, h: 4, color: col:toArgb());
			}
			ctx:clearClip();
			return;
		}

		local Array of Float is baseVals: Array();
		times count { (Int is _i)
			baseVals:add(item: 0.0);
		}
		local [Array of Float] is allTops: [];
		local [Array of Float] is allRaw: [];
		ctx:setClip(x: vp:plotX, y: vp:plotY, w: vp:plotW, h: vp:plotH);
		# Pass 1: filled stacked bands using the configured base color at [fillAlpha].
		times series:length() { (Int is s)
			local ChartSeries is sr: series:get(index: s);
			local Array of Float is topVals: Array();
			local Array of Float is rawVals: Array();
			local Int is pad: count - sr:values:length();
			if { pad < 0 } then { pad: 0; }
			times count { (Int is i)
				local Float is v: 0.0;
				if { i >= pad } then {
					v: sr:values:get(index: i - pad, default: 0.0);
					if { v < 0.0 } then { v: 0.0; }
				}
				rawVals:add(item: v);
				topVals:add(item: baseVals:get(index: i, default: 0.0) + v);
			}
			allRaw:push(item: rawVals);
			allTops:push(item: topVals);
			local Int is bandAlpha: if({ fillAlpha >= 0 }, { fillAlpha }, { sr:fillAlpha });
			if { bandAlpha > 0 } then {
				drawBandFill(ctx: ctx, vp: vp, theme: theme, sr: sr, baseVals: baseVals, topVals: topVals, count: count, bandAlpha: bandAlpha);
			}
			baseVals: topVals;
		}
		# Pass 2: crisp top strokes with per-segment gradient tinted by each series' own raw value.
		local Boolean is useAccum: overlapMode != LineOverlapMode:OVERWRITE;
		local Boolean is tintWeighted: overlapMode == LineOverlapMode:TINT_BLEND;
		if { useAccum } then {
			ctx:beginLineAccum(accum: lineAccum, x: vp:plotX, y: vp:plotY, w: vp:plotW, h: vp:plotH);
		}
		times series:length() { (Int is s)
			local ChartSeries is sr: series:get(index: s);
			local Array of Float is topVals: allTops:get(index: s, default: Array());
			local Array of Float is rawVals: allRaw:get(index: s, default: Array());
			local Float is thick: sr:strokeWidthPt * vp:scaleFactor;
			if { thick < 1.6 } then { thick: 1.6; }
			local Int is fixedCol: ChartViewport:resolveColor(theme: theme, color: sr:color):withAlphaByte(a: 255):toArgb();
			local Int is j: 0;
			while { j < count - 1 } {
				local Float is x0: vp:xForIndex(index: j, total: count);
				local Float is y0: vp:yForValue(value: topVals:get(index: j, default: 0.0));
				local Float is x1: vp:xForIndex(index: j + 1, total: count);
				local Float is y1: vp:yForValue(value: topVals:get(index: j + 1, default: 0.0));
				if { useAccum } then {
					local Int is ac0: if({ useSeriesColor }, { fixedCol }, { colorRule:resolve(value: rawVals:get(index: j, default: 0.0), theme: theme):toArgb() });
					local Int is ac1: if({ useSeriesColor }, { fixedCol }, { colorRule:resolve(value: rawVals:get(index: j + 1, default: 0.0), theme: theme):toArgb() });
					ctx:accumLineGradientF(
						accum: lineAccum,
						x0: x0, y0: y0, x1: x1, y1: y1,
						color0: ac0, color1: ac1,
						thickness: thick, tintWeighted: tintWeighted
					);
				} else {
					if { useSeriesColor } then {
						ctx:drawLineF(x0: x0, y0: y0, x1: x1, y1: y1, color: fixedCol, thickness: thick);
					} else {
						local Int is c0: colorRule:resolve(value: rawVals:get(index: j, default: 0.0), theme: theme):toArgb();
						local Int is c1: colorRule:resolve(value: rawVals:get(index: j + 1, default: 0.0), theme: theme):toArgb();
						ctx:drawLineGradientF(x0: x0, y0: y0, x1: x1, y1: y1, color0: c0, color1: c1, thickness: thick);
					}
				}
				j++;
			}
		}
		if { useAccum } then {
			ctx:compositeLineAccum(accum: lineAccum);
		}
		ctx:clearClip();
	}
}
