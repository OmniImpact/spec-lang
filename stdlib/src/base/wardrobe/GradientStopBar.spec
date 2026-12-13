#! Package base:wardrobe
#! Interactive multi-stop gradient bar widget with draggable stop markers and click-to-add.

## Interactive gradient preview bar and draggable stop handles.
Class of Node is GradientStopBar{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [IntEmitter, SignalBag]],
		['base', 'fabric', [DrawContext, FillStyle, GradientFill, GradientKind, GradientSpread, GradientStop]],
		['base', 'suit', [InputEvent, MouseButton, Theme]],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Size]],
		['base', 'scrap', [DragDropState, ParsedEvent]]
	];

	IntEmitter is revision: ();
	IntEmitter is selectedIndex: ();
	Function of Array of GradientStop() is getStops: local Function of Array of GradientStop(){ return Array(); };
	Function(Int) is onSelect: local Function(Int is _i){};
	Function(Float) is onAdd: local Function(Float is _t){};
	Function(Int, Float, Boolean) is onMove: local Function(Int is _i, Float is _t, Boolean is _commit){};
	Function(Int, String) is onDropColor: local Function(Int is _i, String is _payload){};

	local SignalBag is bag: ();
	local Int is draggingIdx: -1;
	local Int is dragHoverIdx: -1;

	## Initializes a [GradientStopBar] wired to [revision], [selectedIndex], [getStops], and stop callbacks.
	replace Function is init(
		IntEmitter is revision: (),
		IntEmitter is selectedIndex: (),
		Function of Array of GradientStop() is getStops: local Function of Array of GradientStop(){ return Array(); },
		Function(Int) is onSelect: local Function(Int is _i){},
		Function(Float) is onAdd: local Function(Float is _t){},
		Function(Int, Float, Boolean) is onMove: local Function(Int is _i, Float is _t, Boolean is _commit){},
		Function(Int, String) is onDropColor: local Function(Int is _i, String is _payload){}
	){
		:revision: revision;
		:selectedIndex: selectedIndex;
		:getStops: getStops;
		:onSelect: onSelect;
		:onAdd: onAdd;
		:onMove: onMove;
		:onDropColor: onDropColor;
		bag:track(slot: 'rev', emitter: revision, collector: revision:collect(onEmit: local Function(Int is _r){
			invalidate();
		}));
		bag:track(slot: 'sel', emitter: selectedIndex, collector: selectedIndex:collect(onEmit: local Function(Int is _i){
			invalidate();
		}));
	}

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is fallbackW: px(pt: 160.0);
		local Int is w: if({ c:maxW > 0 }, { c:maxW }, { fallbackW });
		local Int is minW: px(pt: 120.0);
		if { w < minW } then { w: minW; }
		return Size(width: w, height: px(pt: 34.0));
	}

	replace Function is onPaint(DrawContext is ctx){
		local Int is padX: px(pt: 6.0);
		local Int is bx: bounds:x + padX;
		local Int is by: bounds:y + px(pt: 2.0);
		local Int is bw: bounds:width - padX * 2;
		local Int is barH: px(pt: 18.0);
		if { bw < 16 || barH < 8 } then { return; }

		paintCheckerboard(ctx: ctx, x: bx, y: by, w: bw, h: barH);

		local Function of Array of GradientStop() is fetch: getStops;
		local Array of GradientStop is stops: fetch();
		if { stops:length() >= 2 } then {
			local FillStyle is gradFill: GradientFill(
				kind: GradientKind:LINEAR,
				spread: GradientSpread:PAD,
				stops: stops,
				x1: 0.0, y1: 0.5, x2: 1.0, y2: 0.5
			) as FillStyle;
			ctx:fillRoundRectStyled(x: bx, y: by, w: bw, h: barH, radius: 3, fill: gradFill);
		}
		local Theme is th: activeTheme;
		local Int is edgeCol: th:button:resolvedEdge():color:toArgb();
		ctx:strokeRoundRect(x: bx, y: by, w: bw, h: barH, radius: 3, color: edgeCol, thickness: 1);

		local Int is selIdx: selectedIndex:current();
		local Int is trackY: by + barH + px(pt: 7.0);
		local Int is rSel: px(pt: 5.0);
		local Int is rNorm: px(pt: 4.0);
		local Int is accCol: th:accent:resolvedBackground():fill:baseColorA():toArgb();
		local Int is fgCol: th:foreground:resolvedBackground():fill:baseColorA():toArgb();
		local Int is i: 0;
		while { i < stops:length() } {
			local GradientStop is st: stops:get(index: i);
			local Int is sx: bx + ((st:offset * (bw as Float)) + 0.5) as Int;
			local Boolean is isSel: i == selIdx;
			local Boolean is isHover: i == dragHoverIdx && DragDropState:shared:active;
			local Int is r: if({ isSel || isHover }, { rSel }, { rNorm });
			local Int is opaqueCol: (0xFF << 24) | (st:color:toArgb() & 0x00FFFFFF);
			local Int is borderCol: if({ isSel || isHover }, { accCol }, { fgCol });
			ctx:fillRect(x: sx - r, y: trackY - r, w: r * 2 + 1, h: r * 2 + 1, color: opaqueCol);
			ctx:strokeRect(x: sx - r, y: trackY - r, w: r * 2 + 1, h: r * 2 + 1, color: borderCol, thickness: if({ isSel || isHover }, { 2 }, { 1 }));
			i: i + 1;
		}
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local Int is padX: px(pt: 6.0);
		local Int is bx: bounds:x + padX;
		local Int is by: bounds:y + px(pt: 2.0);
		local Int is bw: bounds:width - padX * 2;
		local Int is barH: px(pt: 18.0);
		if { bw <= 0 } then { return false; }
		local Int is trackY: by + barH + px(pt: 7.0);

		local Boolean is handled: false;
		match ev when [
			InputEvent:PointerButton: { (Int is button, Boolean is pressed, Int is x, Int is y)
				if { button == MouseButton:LEFT:value() } then {
					if { pressed } then {
						if { bounds:contains(px: x, py: y) } then {
							local Function of Array of GradientStop() is fetch: getStops;
							local Array of GradientStop is stops: fetch();
							local Int is hitIdx: hitTestStop(stops: stops, bx: bx, bw: bw, px: x, py: y, trackY: trackY);
							if { hitIdx >= 0 } then {
								local Function(Int) is selCb: onSelect;
								selCb(hitIdx);
								draggingIdx: hitIdx;
								handled: true;
							} else if { y >= by && y <= by + barH } then {
								local Float is t: ((x - bx) as Float) / (bw as Float);
								local Function(Float) is addCb: onAdd;
								addCb(t);
								draggingIdx: selectedIndex:current();
								handled: true;
							}
						}
					} else if { draggingIdx >= 0 } then {
						local Float is t: ((x - bx) as Float) / (bw as Float);
						local Function(Int, Float, Boolean) is mvCb: onMove;
						mvCb(draggingIdx, t, true);
						draggingIdx: -1;
						handled: true;
					}
				}
			},
			InputEvent:PointerMotion: { (Int is x, Int is _y)
				if { draggingIdx >= 0 } then {
					local Float is t: ((x - bx) as Float) / (bw as Float);
					local Function(Int, Float, Boolean) is mvCb: onMove;
					mvCb(draggingIdx, t, false);
					draggingIdx: selectedIndex:current();
					handled: true;
				}
			},
			else: {}
		]
		return handled;
	}

	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		if { !visible } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { !DragDropState:shared:active } then {
			if { dragHoverIdx != -1 } then {
				dragHoverIdx: -1;
				invalidate();
			}
			return false;
		}
		if { pe:kind == 1 } then {
			updateDragHover(px: pe:x, py: pe:y);
			return false;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed && dragHoverIdx != -1 } then {
			dragHoverIdx: -1;
			invalidate();
		}
		return false;
	}

	local Function is updateDragHover(Int is px, Int is py){
		local Int is padX: px(pt: 6.0);
		local Int is bx: bounds:x + padX;
		local Int is by: bounds:y + px(pt: 2.0);
		local Int is bw: bounds:width - padX * 2;
		local Int is barH: px(pt: 18.0);
		local Int is trackY: by + barH + px(pt: 7.0);
		local Int is hitIdx: -1;
		if { bw > 0 && bounds:contains(px: px, py: py) } then {
			local Function of Array of GradientStop() is fetch: getStops;
			local Array of GradientStop is stops: fetch();
			hitIdx: hitTestStop(stops: stops, bx: bx, bw: bw, px: px, py: py, trackY: trackY);
			if { hitIdx >= 0 } then {
				local Int is r: px(pt: 6.0);
				local Int is sx: bx + ((stops:get(index: hitIdx):offset * (bw as Float)) + 0.5) as Int;
				local Rect is boxRect: (x: sx - r, y: trackY - r, width: r * 2 + 1, height: r * 2 + 1);
				local Int is dropIdx: hitIdx;
				local Function(Int, String) is dropCb: onDropColor;
				DragDropState:shared:setDropTarget(
					accepted: true,
					bounds: boxRect,
					handler: local Function(String is payload){
						dropCb(dropIdx, payload);
					}
				);
			}
		}
		if { dragHoverIdx != hitIdx } then {
			dragHoverIdx: hitIdx;
			invalidate();
		}
	}

	local Function of Int is hitTestStop(Array of GradientStop is stops, Int is bx, Int is bw, Int is px, Int is py, Int is trackY){
		local Int is tolX: px(pt: 7.0);
		local Int is tolY: px(pt: 8.0);
		local Int is dy: if({ py >= trackY }, { py - trackY }, { trackY - py });
		if { dy > tolY } then { return -1; }
		local Int is bestIdx: -1;
		local Int is bestDist: tolX + 1;
		local Int is i: 0;
		while { i < stops:length() } {
			local Int is sx: bx + ((stops:get(index: i):offset * (bw as Float)) + 0.5) as Int;
			local Int is dx: if({ px >= sx }, { px - sx }, { sx - px });
			if { dx < bestDist } then {
				bestDist: dx;
				bestIdx: i;
			}
			i: i + 1;
		}
		return bestIdx;
	}

	local Function is paintCheckerboard(DrawContext is ctx, Int is x, Int is y, Int is w, Int is h){
		local Int is cell: 5;
		ctx:fillRect(x: x, y: y, w: w, h: h, color: 0xFFE6E6E6);
		local Int is yy: 0;
		local Int is row: 0;
		while { yy < h } {
			local Int is ch: if({ yy + cell <= h }, { cell }, { h - yy });
			local Int is xx: if({ (row & 1) == 1 }, { cell }, { 0 });
			while { xx < w } {
				local Int is cw: if({ xx + cell <= w }, { cell }, { w - xx });
				ctx:fillRect(x: x + xx, y: y + yy, w: cw, h: ch, color: 0xFFC0C0C0);
				xx: xx + cell * 2;
			}
			yy: yy + cell;
			row: row + 1;
		}
	}
}
