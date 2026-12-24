#! Package base:wardrobe
#! Notification / Toast banner widget with severity stripe, auto-hide timer, optional dismiss button, and custom action buttons.

Class of Node is Toast{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, EnumEmitter, TextEmitter]],
		['base', 'fabric', [DrawContext]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', Button],
		['base', 'wardrobe', ToastKind]
	];

	String is title: '';
	String is message: '';
	ToastKind is kind: ToastKind:INFO;
	Int is autoHideMs: 0;
	Float is minWidthPt: 220.0;
	Boolean is showCloseButton: true;
	Array of Node is actions: Array();
	Function is onDismiss: local Function(){};

	local Int is elapsedMs: 0;
	local Int is lastTickMs: 0;
	Button is closeBtn: ();

	## Initializes a new [Toast] instance with [title], [message], [kind], [visible], ....
	replace Function is init(
		String is title: '',
		String is message: '',
		ToastKind is kind: ToastKind:INFO,
		Boolean | BoolEmitter is visible: true,
		TextEmitter is titleEmitter: (),
		TextEmitter is messageEmitter: (),
		EnumEmitter of ToastKind is kindEmitter: (initial: ToastKind:INFO),
		Int is autoHideMs: 0,
		Float is minWidthPt: 220.0,
		Boolean is showCloseButton: true,
		Array of Node is actions: Array(),
		Function is onDismiss: local Function(){}
	){
		:title: title;
		:message: message;
		:kind: kind;
		bindVisible(prop: visible);
		:autoHideMs: autoHideMs;
		:minWidthPt: minWidthPt;
		:showCloseButton: showCloseButton;
		:actions: actions;
		:onDismiss: onDismiss;

		local Int is i: 0;
		while { i < :actions:length() } {
			addChild(child: :actions:get(index: i));
			i: i + 1;
		}

		closeBtn: Button(
			label: '×',
			onClick: local Function(){ dismiss(); }
		);
		closeBtn:tooltip: 'Dismiss';
		closeBtn:setVisible(next: showCloseButton);
		addChild(child: closeBtn);
		if { titleEmitter:current() != '' } then { :title: titleEmitter:current(); }
		if { messageEmitter:current() != '' } then { :message: messageEmitter:current(); }
		trackSignal(slot: 'title', emitter: titleEmitter, collector: titleEmitter:collect(onEmit: local Function(String is v){
			:title: v;
			layoutDirty: true;
			invalidate();
		}));
		trackSignal(slot: 'message', emitter: messageEmitter, collector: messageEmitter:collect(onEmit: local Function(String is v){
			:message: v;
			layoutDirty: true;
			invalidate();
		}));
		trackSignal(slot: 'kind', emitter: kindEmitter, collector: kindEmitter:collect(onEmit: local Function(ToastKind is k){
			:kind: k;
			invalidate();
		}));
	}

	## Shows or updates the toast banner and resets its auto-hide timer.
	Function is show(String is title, String is message, ToastKind is kind: ToastKind:INFO){
		:title: title;
		:message: message;
		:kind: kind;
		setVisible(next: true);
		elapsedMs: 0;
		lastTickMs: 0;
		layoutDirty: true;
	}

	## Hides the toast banner and invokes [onDismiss].
	Function is dismiss(){
		if { !visible } then { return; }
		setVisible(next: false);
		local Function is cb: onDismiss;
		cb();
	}

	local Function of Int is stripeColor(){
		return match(on: kind, when: [
			ToastKind:SUCCESS: { activeTheme:tints:positive:baseColorA():toArgb() },
			ToastKind:WARNING: { activeTheme:tints:alert:baseColorA():toArgb() },
			ToastKind:ERROR:   { activeTheme:tints:negative:baseColorA():toArgb() },
			else:              { activeTheme:accent:background:fill:baseColorA():toArgb() }
		]);
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		local Boolean is childChanged: closeBtn:stepAnimations(nowMs: nowMs);
		local Int is i: 0;
		while { i < actions:length() } {
			if { actions:get(index: i):stepAnimations(nowMs: nowMs) } then { childChanged: true; }
			i: i + 1;
		}
		if { !visible || autoHideMs <= 0 } then { return childChanged; }
		if { lastTickMs > 0 } then {
			local Int is dt: nowMs - lastTickMs;
			if { dt > 0 && dt < 1000 } then {
				elapsedMs: elapsedMs + dt;
				if { elapsedMs >= autoHideMs } then {
					lastTickMs: nowMs;
					dismiss();
					return true;
				}
			}
		}
		lastTickMs: nowMs;
		return childChanged;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		if { !visible } then {
			return Size(width: 0, height: 0);
		}
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is pad: px(pt: activeTheme:sizes:containerPaddingPt * uiSf);
		local Int is gap: px(pt: 4.0 * uiSf);
		local Int is stripeW: px(pt: 4.0 * uiSf);
		if { stripeW < 3 } then { stripeW: 3; }

		local Int is actionsW: 0;
		local Int is maxBtnH: 0;
		local Int is i: 0;
		while { i < actions:length() } {
			local Size is asz: actions:get(index: i):measure(c: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH));
			actionsW: actionsW + asz:width + gap;
			if { asz:height > maxBtnH } then { maxBtnH: asz:height; }
			i: i + 1;
		}
		if { showCloseButton } then {
			local Size is csz: closeBtn:measure(c: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH));
			actionsW: actionsW + csz:width + gap;
			if { csz:height > maxBtnH } then { maxBtnH: csz:height; }
		}

		local Int is tW: DrawContext:measureWidth(text: title, pixelHeight: ph);
		local Int is mW: DrawContext:measureWidth(text: message, pixelHeight: ph);
		local Int is textMaxW: if({ tW > mW }, { tW }, { mW });
		local Int is contentW: 1 + stripeW + pad + textMaxW + pad + actionsW + pad;
		local Int is minW: px(pt: minWidthPt * uiSf);
		local Int is w: if({ contentW > minW }, { contentW }, { minW });

		local Int is textH: th + 4;
		if { title != '' && message != '' } then {
			textH: textH + th + 3;
		}
		local Int is innerH: if({ textH > maxBtnH }, { textH }, { maxBtnH });
		local Int is h: pad * 2 + innerH;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		if { !visible } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is pad: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is gap: px(pt: 4.0 * uiSf);
		local Int is rightX: bounds:x + bounds:width - pad;

		if { showCloseButton } then {
			local Size is cs: closeBtn:measure(c: Constraints(minW: 0, maxW: bounds:width, minH: 0, maxH: bounds:height));
			rightX: rightX - cs:width;
			closeBtn:arrange(bounds: Rect(x: rightX, y: bounds:y + (bounds:height - cs:height) / 2, width: cs:width, height: cs:height));
			rightX: rightX - gap;
		}

		local Int is i: actions:length() - 1;
		while { i >= 0 } {
			local Node is act: actions:get(index: i);
			local Size is asz: act:measure(c: Constraints(minW: 0, maxW: bounds:width, minH: 0, maxH: bounds:height));
			rightX: rightX - asz:width;
			act:arrange(bounds: Rect(x: rightX, y: bounds:y + (bounds:height - asz:height) / 2, width: asz:width, height: asz:height));
			rightX: rightX - gap;
			i: i - 1;
		}
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { !visible } then { return; }
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		activeTheme:panel:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf);

		local Int is stripeW: px(pt: 4.0 * uiSf);
		if { stripeW < 3 } then { stripeW: 3; }
		ctx:fillRect(x: bounds:x + 1, y: bounds:y + 1, w: stripeW, h: bounds:height - 2, color: stripeColor());

		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is pad: px(pt: activeTheme:sizes:containerPaddingPt * uiSf);
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 170):toArgb();
		local Int is tx: bounds:x + 1 + stripeW + pad;

		local Int is rightLimit: bounds:x + bounds:width - pad;
		if { showCloseButton && closeBtn:bounds:x < rightLimit } then { rightLimit: closeBtn:bounds:x; }
		if { actions:length() > 0 && actions:get(index: 0):bounds:x < rightLimit } then { rightLimit: actions:get(index: 0):bounds:x; }

		local Int is textW: rightLimit - tx - pad;
		if { textW > 0 } then {
			ctx:setClip(x: tx, y: bounds:y + 1, w: textW, h: bounds:height - 2);
			if { title != '' && message != '' } then {
				local Int is totalH: th * 2 + 3;
				local Int is ty: bounds:y + (bounds:height - totalH) / 2;
				ctx:drawText(x: tx, y: ty, text: title, color: fg, pixelHeight: ph, bold: true);
				ctx:drawText(x: tx, y: ty + th + 3, text: message, color: muted, pixelHeight: ph);
			} else {
				local String is single: if({ title != '' }, { title }, { message });
				ctx:drawText(x: tx, y: bounds:y + (bounds:height - th) / 2, text: single, color: fg, pixelHeight: ph, bold: title != '');
			}
			ctx:clearClip();
		}
	}
}
