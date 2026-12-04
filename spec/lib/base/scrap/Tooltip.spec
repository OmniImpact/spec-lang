#! Package base:scrap
#! Overlay tooltip renderer querying [Node:tooltipAt] on pointer motion and painting over `theme:layer`.

Class of Node is Tooltip{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'suit', InputEvent],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	String is activeText: '';
	Int is ptrX: -1;
	Int is ptrY: -1;
	local String is closingText: '';
	local Any is targetRef: Mem:scalarToAny(val: 0);

	## Initializes a new [Tooltip] instance.
	replace Function is init(){
		:pointerTransparent: true;
	}

	## Attaches the root [Node] to query for [tooltipAt].
	Function is setTarget(Node is root){
		:targetRef: Mem:addrToObj(addr: Mem:objToAddr(obj: root), default: root);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		return Size(width: 0, height: 0);
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			:ptrX: pe:x;
			:ptrY: pe:y;
			if({ Mem:objToAddr(obj: :targetRef) >= 4096 }, {
				local Node is target: :targetRef as Node;
				local String is nextText: target:tooltipAt(x: pe:x, y: pe:y);
				if({ nextText != :activeText }, {
					if({ nextText != '' }, {
						if({ :activeText == '' }, {
							:closingText: '';
							:anim:opacity:animate(startVal: 0.0, endVal: 1.0, durationMs: 110);
							:anim:offsetY:animate(startVal: 3.0, endVal: 0.0, durationMs: 110);
						});
					}, {
						if({ :activeText != '' }, {
							:closingText: :activeText;
							:anim:opacity:animateTo(target: 0.0, durationMs: 100, onComplete: Function(){
								:closingText: '';
							});
							:anim:offsetY:animateTo(target: 2.0, durationMs: 100);
						});
					});
					:activeText: nextText;
				});
			});
		});
		return false;
	}

	## Executes paint overlay with [ctx].
	replace Function is paintOverlay(DrawContext is ctx){
		local String is text: if({ :activeText != '' }, { :activeText }, { :closingText });
		if({ !:visible || text == '' || :ptrX < 0 || :ptrY < 0 }, { return; });
		local Float is alpha: :anim:opacity:current;
		if({ alpha <= 0.001 }, { return; });
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local Int is ph: :px(pt: (:activeTheme:sizes:baseTextPt * 0.9) * uiSf);
		local Int is padX: :px(pt: :activeTheme:sizes:compactControlPaddingPt * 2.0 * uiSf);
		local Int is padY: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is tw: DrawContext:measureWidth(text: text, pixelHeight: ph);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is bw: tw + (padX * 2);
		local Int is bh: th + (padY * 2);
		local Int is gapX: :px(pt: (:activeTheme:sizes:baseTextPt * 0.6) * uiSf);
		local Int is gapY: :px(pt: (:activeTheme:sizes:baseTextPt * 0.6) * uiSf);
		local Int is bx: :ptrX + gapX;
		local Int is by: :ptrY - bh - gapY;
		if({ by < 2 }, {
			by: :ptrY + :px(pt: (:activeTheme:sizes:baseTextPt * 1.2) * uiSf);
		});
		if({ Mem:objToAddr(obj: :targetRef) >= 4096 }, {
			local Node is target: :targetRef as Node;
			local Int is winW: target:bounds:width;
			local Int is winH: target:bounds:height;
			if({ winW > 0 && bx + bw > winW - 2 }, { bx: winW - bw - 2; });
			if({ winH > 0 && by + bh > winH - 2 }, { by: winH - bh - 2; });
			if({ bx < 2 }, { bx: 2; });
			if({ by < 2 }, { by: 2; });
		});
		ctx:pushVisual(opacity: alpha, offsetY: :anim:offsetY:current);
		:activeTheme:layer:render(ctx: ctx, x: bx, y: by, w: bw, h: bh, scaleFactor: sf);
		ctx:drawText(
			x: bx + padX,
			y: by + padY,
			text: text,
			color: :activeTheme:foreground:background:fill:baseColorA():toArgb(),
			pixelHeight: ph
		);
		ctx:popVisual();
	}
}