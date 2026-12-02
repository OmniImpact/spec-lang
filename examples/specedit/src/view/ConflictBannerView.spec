#! Package specedit:view
#! Top warning banner displayed when the active file changes externally on disk.

Class of Node is ConflictBannerView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Constraints, Rect, Row, Padding]],
		['base', 'scrap', [Label, Button]],
		['specedit', 'viewmodel', ConflictViewModel],
		['specedit', 'util', SpecEditStrings]
	];

	ConflictViewModel is vm: ConflictViewModel();
	Label is msgLabel: Label();
	Padding is innerPad: Padding();
	SignalBag is signalBag: SignalBag();

	replace Function is init(
		ConflictViewModel is vm,
		Function is onReload: local Function(){},
		Function is onOverwrite: local Function(){},
		Function is onOpenNew: local Function(){}
	){
		:vm: vm;
		:msgLabel: Label(text: vm:bannerMessage:current());
		:innerPad: Padding(
			top: 4.0,
			right: 8.0,
			bottom: 4.0,
			left: 10.0,
			child: Row(
				gapPt: 6.0,
				flexFlags: Array([true, false, false, false]),
				children: Array([
					:msgLabel,
					Button(label: SpecEditStrings:CONFLICT_BTN_RELOAD, compact: true, onClick: onReload),
					Button(label: SpecEditStrings:CONFLICT_BTN_OVERWRITE, compact: true, onClick: onOverwrite),
					Button(label: SpecEditStrings:CONFLICT_BTN_OPEN_NEW, compact: true, onClick: onOpenNew)
				])
			)
		);
		:addChild(child: :innerPad);
		:signalBag:track(
			slot: 'conflict_open',
			emitter: vm:bannerOpen,
			collector: vm:bannerOpen:collect(onEmit: local Function(){
				:msgLabel:setText(next: vm:bannerMessage:current());
				:markLayoutDirty();
			})
		);
		:signalBag:track(
			slot: 'conflict_msg',
			emitter: vm:bannerMessage,
			collector: vm:bannerMessage:collect(onEmit: local Function(String is next){
				:msgLabel:setText(next: next);
				:markLayoutDirty();
			})
		);
	}

	replace Function of Size is onMeasure(Constraints is c){
		if({ !:vm:bannerOpen:current() }, {
			return Size(width: 0, height: 0);
		});
		return :innerPad:measure(c: c);
	}

	replace Function is onArrange(Rect is bounds){
		if({ !:vm:bannerOpen:current() }, { return; });
		:innerPad:arrange(bounds: bounds);
	}

	replace Function is onPaint(DrawContext is ctx){
		if({ !:vm:bannerOpen:current() }, { return; });
		if({ :bounds:width <= 0 || :bounds:height <= 0 }, { return; });
		ctx:fillRect(x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, color: :activeTheme:panel:background:fill:baseColorA():toArgb());
		local Int is stripeW: :px(pt: 4.0 * :activeTheme:sizes:uiScaleFactor);
		if({ stripeW < 3 }, { stripeW: 3; });
		ctx:fillRect(x: :bounds:x, y: :bounds:y, w: stripeW, h: :bounds:height, color: :activeTheme:tints:alert:baseColorA():toArgb());
		local Int is bw: :px(pt: :activeTheme:panel:edge:thicknessPt * :activeTheme:sizes:uiScaleFactor);
		if({ bw > 0 }, {
			ctx:fillRect(x: :bounds:x, y: :bounds:y + :bounds:height - bw, w: :bounds:width, h: bw, color: :activeTheme:panel:edge:color:toArgb());
		});
	}
}
