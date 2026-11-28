#! Package specedit:view
#! Top toast banner displayed when the active file changes externally on disk.

Class of SewNode is ConflictBannerView{
	replace [String] is namespace: ['specedit', 'view'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', Size],
		['base', 'sew', Rect],
		['base', 'sew', Constraints],
		['base', 'sew', Scale],
		['base', 'sew', Row],
		['base', 'sew', Padding],
		['base', 'fabric', Theme],
		['base', 'fabric', DrawContext],
		['base', 'scrap', Label],
		['base', 'scrap', ScrapButton],
		['base', 'scrap', ToastKind],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'util', SpecEditStrings]
	];

	EditorViewModel is vm: EditorViewModel();
	Label is msgLabel: Label();
	Row is contentRow: Row();
	Padding is innerPad: Padding(child: SewNode());

	replace Function is init(EditorViewModel is vm){
		:vm: vm;
		:msgLabel: Label(text: vm:diskConflictMessage:current(), ellipsize: true);
		:contentRow: Row(
			gapPt: 6.0,
			children: Array([
				msgLabel as SewNode,
				ScrapButton(
					label: SpecEditStrings:CONFLICT_BTN_RELOAD,
					onClick: local Function(){ vm:requestReloadConfirm(); }
				) as SewNode,
				ScrapButton(
					label: SpecEditStrings:CONFLICT_BTN_OVERWRITE,
					onClick: local Function(){ vm:requestOverwriteConfirm(); }
				) as SewNode,
				ScrapButton(
					label: SpecEditStrings:CONFLICT_BTN_OPEN_NEW,
					onClick: local Function(){ vm:openConflictAsNewTab(); }
				) as SewNode
			]),
			flexFlags: Array([true, false, false, false])
		);
		:innerPad: Padding(left: 10, right: 8, top: 4, bottom: 4, shrinkToChild: false, child: contentRow);
		signalBag:track(
			slot: 'conflict_open',
			emitter: vm:diskConflictOpen,
			collector: vm:diskConflictOpen:collect(onEmit: local Function(){
				msgLabel:setText(text: vm:diskConflictMessage:current());
				invalidate();
			})
		);
		signalBag:track(
			slot: 'conflict_msg',
			emitter: vm:diskConflictMessage,
			collector: vm:diskConflictMessage:collect(onEmit: local Function(String is next){
				msgLabel:setText(text: next);
				invalidate();
			})
		);
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		innerPad:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		innerPad:setScale(scale: scale);
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		innerPad:bindDirty(cb: cb);
	}

	replace Function of Size is measure(Constraints is c){
		if({ !vm:diskConflictOpen:current() }, {
			desiredSize: Size(width: 0, height: 0);
			return desiredSize;
		});
		desiredSize: innerPad:measure(c: c);
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		if({ !vm:diskConflictOpen:current() }, { return; });
		innerPad:arrange(bounds: bounds);
	}

	replace Function is paint(DrawContext is ctx){
		if({ !vm:diskConflictOpen:current() }, { return; });
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		ctx:fillRect(x: b:x, y: b:y, w: b:width, h: b:height, color: activeTheme:panelBg);
		local Int is stripeW: activeScale:px(pt: 4.0);
		if({ stripeW < 3 }, { stripeW: 3; });
		ctx:fillRect(x: b:x, y: b:y, w: stripeW, h: b:height, color: -2651608);
		local Int is bw: activeTheme:borderPx(scaleFactor: activeScale:factor);
		if({ bw > 0 }, {
			ctx:fillRect(x: b:x, y: b:y + b:height - bw, w: b:width, h: bw, color: activeTheme:panelBorder);
		});
		innerPad:paint(ctx: ctx);
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		if({ !vm:diskConflictOpen:current() }, { return false; });
		return innerPad:onPointerMove(x: x, y: y);
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ !vm:diskConflictOpen:current() }, { return false; });
		return innerPad:onPointerClickMod(x: x, y: y, mods: mods);
	}
}
