#! Package base:chart
#! Layered, theme-aware, reactive vector [Chart] widget with built-in crosshair and tooltip overlay.

## Composes `n` [IChartLayer] renderers directly onto [DrawContext] with zero-lag hover feedback.
Class of Node is Chart{
	replace [String] is namespace: ['base', 'chart'];

	merge [[String]] is using: [
		['base', 'chart', [ChartViewport, IChartLayer]],
		['base', 'fabric', DrawContext],
		['base', 'math', as Math()],
		['base', 'scrap', ParsedEvent],
		['base', 'struct', Array],
		['base', 'suit', [AccessibleRole, InputEvent]],
		['base', 'suit', 'layout', [Constraints, Node, Size]]
	];

	Array of IChartLayer is layers: Array();
	Float is minY: 0.0;
	Float is maxY: 100.0;
	Float is plotPadLeftPt: 36.0;
	Float is plotPadRightPt: 8.0;
	Float is plotPadTopPt: 8.0;
	Float is plotPadBottomPt: 8.0;
	Float is minWidthPt: 160.0;
	Float is minHeightPt: 90.0;
	Float is widthPt: -1.0;
	Float is heightPt: -1.0;
	Boolean is showOverlay: true;
	Boolean is animate: true;
	Int is animFpsDivisor: 5;
	Function is onHover: local Function(Int is _relX, ChartViewport is _vp){};

	local Int is hoverX: -1;
	local Boolean is isHovered: false;
	local Float is displayMaxY: 100.0;
	local Boolean is hasDisplayMaxY: false;
	local Int is lastAnimMs: 0;

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a [Chart] with composable [layers], bounds, padding, and interactive overlay.
	replace Function is init(
		Array of IChartLayer is layers: Array(),
		Float is minY: 0.0,
		Float is maxY: 100.0,
		Float is plotPadLeftPt: 36.0,
		Float is plotPadRightPt: 8.0,
		Float is plotPadTopPt: 8.0,
		Float is plotPadBottomPt: 8.0,
		Float is minWidthPt: 160.0,
		Float is minHeightPt: 90.0,
		Float is widthPt: -1.0,
		Float is heightPt: -1.0,
		Boolean is showOverlay: true,
		Boolean is animate: true,
		Int is animFpsDivisor: 5,
		Function is onHover: local Function(Int is _relX, ChartViewport is _vp){}
	){
		:layers: layers;
		:minY: minY;
		:maxY: maxY;
		:plotPadLeftPt: plotPadLeftPt;
		:plotPadRightPt: plotPadRightPt;
		:plotPadTopPt: plotPadTopPt;
		:plotPadBottomPt: plotPadBottomPt;
		:minWidthPt: minWidthPt;
		:minHeightPt: minHeightPt;
		:widthPt: widthPt;
		:heightPt: heightPt;
		:showOverlay: showOverlay;
		:animate: animate;
		:animFpsDivisor: if({ animFpsDivisor >= 1 }, { animFpsDivisor }, { 1 });
		:onHover: onHover;
		displayMaxY: maxY;
		hasDisplayMaxY: true;
		wireLayers();
	}

	local Function is wireLayers(){
		local Chart is selfRef: :;
		times layers:length() { (Int is i)
			layers:get(index: i):bindDirty(onDirty: local Function(){
				if { selfRef:isVisibleInTree() } then { selfRef:invalidate(); }
			});
		}
	}

	## Appends [layer] to the layer stack, wires its reactive invalidation, and redraws.
	Function is addLayer(IChartLayer is layer){
		local Chart is selfRef: :;
		layer:bindDirty(onDirty: local Function(){
			if { selfRef:isVisibleInTree() } then { selfRef:invalidate(); }
		});
		layers:add(item: layer);
		if { isVisibleInTree() } then { invalidate(); }
	}

	## Replaces all chart layers with [next], disposing previous layer subscriptions.
	Function is setLayers(Array of IChartLayer is next){
		times layers:length() { (Int is i)
			layers:get(index: i):dispose();
		}
		layers: next;
		wireLayers();
		invalidate();
	}

	## Removes the first layer whose [IChartLayer:layerName] equals [name].
	Function is removeLayer(String is name){
		local Array of IChartLayer is kept: Array();
		times layers:length() { (Int is i)
			local IChartLayer is l: layers:get(index: i);
			if { l:layerName() == name } then {
				l:dispose();
			} else {
				kept:add(item: l);
			}
		}
		layers: kept;
		invalidate();
	}

	## Shows or hides the layer matching [name].
	Function is setLayerVisible(String is name, Boolean is next){
		times layers:length() { (Int is i)
			local IChartLayer is l: layers:get(index: i);
			if { l:layerName() == name } then {
				l:setVisible(next: next);
			}
		}
		invalidate();
	}

	## Disposes all layer subscriptions and breaks dirty-callback cycles on teardown.
	replace Function is onDispose(){
		times layers:length() { (Int is i)
			layers:get(index: i):dispose();
		}
		layers: Array();
	}

	local Function of ChartViewport is buildViewport(Float is sf){
		local Int is pL: ((plotPadLeftPt * sf) + 0.5) as Int;
		local Int is pR: ((plotPadRightPt * sf) + 0.5) as Int;
		local Int is pT: ((plotPadTopPt * sf) + 0.5) as Int;
		local Int is pB: ((plotPadBottomPt * sf) + 0.5) as Int;
		local Int is pw: bounds:width - pL - pR;
		local Int is ph: bounds:height - pT - pB;
		if { pw < 0 } then { pw: 0; }
		if { ph < 0 } then { ph: 0; }
		return ChartViewport(
			originX: bounds:x,
			originY: bounds:y,
			widthPx: bounds:width,
			heightPx: bounds:height,
			scaleFactor: sf,
			plotX: bounds:x + pL,
			plotY: bounds:y + pT,
			plotW: pw,
			plotH: ph,
			minY: minY,
			maxY: if({ animate && hasDisplayMaxY }, { displayMaxY }, { maxY })
		);
	}

	## Advances Y-axis ceiling damping and layer animations to [nowMs], paced at `displayRefreshFps / animFpsDivisor`
	## so heavy chart animations do not force full-rate redraws (scrolling/UI interactions remain at monitor refresh rate).
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if { !visible || !animate } then {
			displayMaxY: maxY;
			hasDisplayMaxY: true;
			lastAnimMs: 0;
			return false;
		}
		local Int is baseFps: Node:displayRefreshFps:get();
		if { baseFps < 1 } then { baseFps: 60; }
		local Int is div: if({ animFpsDivisor >= 1 }, { animFpsDivisor }, { 1 });
		local Int is animFps: baseFps / div;
		if { animFps < 1 } then { animFps: 1; }
		local Int is minIntervalMs: 1000 / animFps;
		if { lastAnimMs > 0 && (nowMs - lastAnimMs) < minIntervalMs } then {
			return false;
		}
		local Boolean is busy: false;
		local Int is dtMs: if({ lastAnimMs > 0 }, { nowMs - lastAnimMs }, { minIntervalMs });
		if { dtMs < 1 } then { dtMs: 1; }
		if { dtMs > 250 } then { dtMs: 250; }
		lastAnimMs: nowMs;

		if { !hasDisplayMaxY } then {
			displayMaxY: maxY;
			hasDisplayMaxY: true;
		} else {
			local Float is diff: maxY - displayMaxY;
			local Float is absDiff: if({ diff < 0.0 }, { 0.0 - diff }, { diff });
			local Float is scaleRef: if({ maxY > 1.0 }, { maxY }, { 1.0 });
			if { absDiff > scaleRef * 0.004 } then {
				local Float is tau: if({ diff > 0.0 }, { 80.0 }, { 320.0 });
				local Float is alpha: 1.0 - Math:exp(value: -(dtMs as Float) / tau);
				displayMaxY: displayMaxY + diff * alpha;
				busy: true;
			} else {
				displayMaxY: maxY;
			}
		}

		times layers:length() { (Int is i)
			local IChartLayer is l: layers:get(index: i);
			if { l:isVisible() && l:stepAnimation(nowMs: nowMs) } then {
				busy: true;
			}
		}
		if { busy } then { invalidate(); }
		# Return false so SuitApp repaints only this single throttled chart frame rather than spinning at monitor refresh rate.
		return false;
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is minW: px(pt: minWidthPt * uiSf);
		local Int is minH: px(pt: minHeightPt * uiSf);
		local Int is w: if({ widthPt >= 0.0 }, { px(pt: widthPt * uiSf) }, {
			if({ c:isBoundedW() }, { c:maxW }, { minW })
		});
		local Int is h: if({ heightPt >= 0.0 }, { px(pt: heightPt * uiSf) }, {
			if({ c:isBoundedH() }, { c:maxH }, { minH })
		});
		if { w < minW } then { w: minW; }
		if { h < minH } then { h: minH; }
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		if { !showOverlay } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is inside: containsPoint(x: pe:x, y: pe:y);
			if { inside != isHovered || (inside && pe:x != hoverX) } then {
				isHovered: inside;
				hoverX: pe:x;
				invalidate();
			}
		}
		return false;
	}

	local Function is paintHoverOverlay(DrawContext is ctx, ChartViewport is vp){
		if { !showOverlay || !isHovered } then { return; }
		if { hoverX < vp:plotX || hoverX > vp:plotX + vp:plotW } then { return; }
		local Int is crossCol: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 130):toArgb();
		ctx:fillRect(x: hoverX, y: vp:plotY, w: 1, h: vp:plotH, color: crossCol);

		local [String] is parts: [];
		times layers:length() { (Int is i)
			local String is tip: layers:get(index: i):hoverText(relX: hoverX, vp: vp);
			if { tip:length() > 0 } then {
				parts:push(item: tip);
			}
		}
		if { parts:length() > 0 } then {
			local String is txt: Array(parts):join(separator: ' · ');
			local Int is ph: (9.0 * vp:scaleFactor + 0.5) as Int;
			if { ph < 9 } then { ph: 9; }
			local Int is tw: DrawContext:measureWidth(text: txt, pixelHeight: ph);
			local Int is th: DrawContext:measureHeight(pixelHeight: ph);
			local Int is padX: 5;
			local Int is padY: 3;
			local Int is bw: tw + padX * 2;
			local Int is bh: th + padY * 2;
			local Int is bx: hoverX + 6;
			if { bx + bw > vp:plotX + vp:plotW } then { bx: hoverX - bw - 6; }
			if { bx < vp:plotX } then { bx: vp:plotX; }
			local Int is by: vp:plotY + 4;
			local Int is panelCol: activeTheme:panel:background:fill:baseColorA():withAlphaByte(a: 230):toArgb();
			local Int is fgCol: activeTheme:foreground:background:fill:baseColorA():toArgb();
			local Int is edgeCol: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 90):toArgb();
			ctx:fillRect(x: bx, y: by, w: bw, h: bh, color: panelCol);
			ctx:fillRect(x: bx, y: by, w: bw, h: 1, color: edgeCol);
			ctx:fillRect(x: bx, y: by + bh - 1, w: bw, h: 1, color: edgeCol);
			ctx:fillRect(x: bx, y: by, w: 1, h: bh, color: edgeCol);
			ctx:fillRect(x: bx + bw - 1, y: by, w: 1, h: bh, color: edgeCol);
			ctx:drawText(x: bx + padX, y: by + padY, text: txt, color: fgCol, pixelHeight: ph);
		}
		local Function is cb: onHover;
		cb(hoverX - vp:plotX, vp);
	}

	## Paints all visible [layers] and the interactive hover overlay onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		if { sf <= 0.0 } then { sf: 1.0; }
		local ChartViewport is vp: buildViewport(sf: sf);
		if { vp:plotW <= 0 || vp:plotH <= 0 } then { return; }
		times layers:length() { (Int is i)
			local IChartLayer is l: layers:get(index: i);
			if { l:isVisible() } then {
				l:draw(ctx: ctx, vp: vp, theme: activeTheme);
			}
		}
		paintHoverOverlay(ctx: ctx, vp: vp);
	}
}
