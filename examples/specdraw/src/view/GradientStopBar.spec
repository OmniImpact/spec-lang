#! Package specdraw:view
#! Interactive multi-stop gradient bar widget with draggable stop markers and click-to-add.

## Interactive gradient preview bar and draggable stop handles bound to [IPropertiesCoordinator].
Class of Node is GradientStopBar{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'fabric', [DrawContext, FillStyle, GradientFill, GradientKind, GradientSpread, GradientStop]],
		['base', 'suit', [InputEvent, MouseButton, Theme]],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Size]],
		['base', 'scrap', [DragDropState, ParsedEvent]],
		['specdraw', 'model', DrawShape],
		['specdraw', 'coordinator', 'interfaces', IPropertiesCoordinator]
	];

	IPropertiesCoordinator is coord;
	local SignalBag is bag: ();
	local Int is draggingIdx: -1;
	local Int is dragHoverIdx: -1;

	replace Function is init(IPropertiesCoordinator is coord){
		:coord: coord;
		bag:track(slot: 'rev', emitter: coord:gradStopRev(), collector: coord:gradStopRev():collect(onEmit: local Function(Int is _r){
			invalidate();
		}));
		bag:track(slot: 'sel', emitter: coord:selectedGradStopIndex(), collector: coord:selectedGradStopIndex():collect(onEmit: local Function(Int is _i){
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

		local Array of GradientStop is stops: coord:activeGradStops();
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

		local Int is selIdx: coord:selectedGradStopIndex():current();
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
			local Int is opaqueCol: (0xFF << 24) | (DrawShape:colorToArgb(c: st:color) & 0x00FFFFFF);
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
							local Array of GradientStop is stops: coord:activeGradStops();
							local Int is hitIdx: hitTestStop(stops: stops, bx: bx, bw: bw, px: x, py: y, trackY: trackY);
							if { hitIdx >= 0 } then {
								coord:selectGradStop(index: hitIdx);
								draggingIdx: hitIdx;
								handled: true;
							} else if { y >= by && y <= by + barH } then {
								local Float is t: ((x - bx) as Float) / (bw as Float);
								coord:addGradStop(offset: t);
								draggingIdx: coord:selectedGradStopIndex():current();
								handled: true;
							}
						}
					} else if { draggingIdx >= 0 } then {
						local Float is t: ((x - bx) as Float) / (bw as Float);
						coord:setGradStopOffset(index: draggingIdx, offset01: t, commitUndo: true);
						draggingIdx: -1;
						handled: true;
					}
				}
			},
			InputEvent:PointerMotion: { (Int is x, Int is _y)
				if { draggingIdx >= 0 } then {
					local Float is t: ((x - bx) as Float) / (bw as Float);
					coord:setGradStopOffset(index: draggingIdx, offset01: t, commitUndo: false);
					draggingIdx: coord:selectedGradStopIndex():current();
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
		if { DragDropState:shared:active } then {
			if { pe:kind == 1 } then {
				local Int is padX: px(pt: 6.0);
				local Int is bx: bounds:x + padX;
				local Int is by: bounds:y + px(pt: 2.0);
				local Int is bw: bounds:width - padX * 2;
				local Int is barH: px(pt: 18.0);
				local Int is trackY: by + barH + px(pt: 7.0);
				local Int is hitIdx: -1;
				if { bw > 0 && bounds:contains(px: pe:x, py: pe:y) } then {
					local Array of GradientStop is stops: coord:activeGradStops();
					hitIdx: hitTestStop(stops: stops, bx: bx, bw: bw, px: pe:x, py: pe:y, trackY: trackY);
					if { hitIdx >= 0 } then {
						local Int is r: px(pt: 6.0);
						local Int is sx: bx + ((stops:get(index: hitIdx):offset * (bw as Float)) + 0.5) as Int;
						local Rect is boxRect: (x: sx - r, y: trackY - r, width: r * 2 + 1, height: r * 2 + 1);
						local Int is dropIdx: hitIdx;
						DragDropState:shared:setDropTarget(
							accepted: true,
							bounds: boxRect,
							handler: local Function(String is payload){
								coord:dropGradStopColor(index: dropIdx, payload: payload);
							}
						);
					}
				}
				if { dragHoverIdx != hitIdx } then {
					dragHoverIdx: hitIdx;
					invalidate();
				}
				return false;
			}
			if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
				if { dragHoverIdx != -1 } then {
					dragHoverIdx: -1;
					invalidate();
				}
				return false;
			}
		} else if { dragHoverIdx != -1 } then {
			dragHoverIdx: -1;
			invalidate();
		}
		return false;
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
