#! Package base:scrap
#! Generic non-blocking secondary dialog window host bound to a [BoolEmitter] and a [Node] content tree.

Class of ISuitDialog, IThemeable is Dialog{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, SignalBag]],
		['base', 'suit', [ISuitDialog, IThemeable, SuitWindow, SuitCanvas, InputEvent, KeyCode, KeyMod]],
		['base', 'fabric', [DrawContext, PatchWorkerPool, ThemePreset]],
		['base', 'fabric', 'svg', SvgAsset],
		['base', 'suit', [FocusNav, Theme]],
		['base', 'suit', 'layout', [Node, Size, Constraints, Rect, Scale, Column, Row, Padding]],
		['base', 'scrap', [Button, DialogButton, Tooltip]]
	];

	String is title: 'Dialog';
	BoolEmitter is open: (initial: false);
	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	Scale is scale: (factor: 1.0);
	Float is widthPt: 480.0;
	Float is heightPt: 180.0;
	Float is minWidthPt: 320.0;
	Float is minHeightPt: 140.0;
	Node is content: ();
	Boolean is hasContent: false;
	Function is onPaint: local Function(DrawContext is ctx, Int is w, Int is h, Theme is theme, Scale is scale){};
	Function is onTick: local Function(Int is _nowMs){};

	local SuitWindow is win: ();
	local SuitCanvas is canvas: (width: 1, height: 1);
	local DrawContext is paintCtx: (canvas: SuitCanvas:EMPTY);
	local Tooltip is tipOverlay: ();
	local Boolean is isShown: false;
	local Boolean is isDirty: false;
	local Boolean is layoutDirty: true;
	local Int is lastW: 0;
	local Int is lastH: 0;
	local Int is lastAppliedCursor: -1;
	local Int is lastPatchGen: 0;
	local SvgAsset is iconAsset: ();
	local SignalBag is dialogSignals: ();

	## Initializes a new [Dialog] instance with [title], [open].
	replace Function is init(
		String is title: 'Dialog',
		BoolEmitter is open: (initial: false),
		Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT),
		Scale is scale: (factor: 1.0),
		Float is widthPt: 480.0,
		Float is heightPt: 180.0,
		Float is minWidthPt: 320.0,
		Float is minHeightPt: 140.0,
		Node is content: (),
		Boolean is hasContent: true,
		Function is onPaint: local Function(DrawContext is ctx, Int is w, Int is h, Theme is theme, Scale is scale){},
		Function is onTick: local Function(Int is _nowMs){}
	){
		:title: title;
		:open: open;
		:theme: theme;
		:scale: scale;
		:widthPt: widthPt;
		:heightPt: heightPt;
		:minWidthPt: minWidthPt;
		:minHeightPt: minHeightPt;
		:content: content;
		:hasContent: hasContent;
		:onPaint: onPaint;
		:onTick: onTick;
		isShown: false;
		isDirty: false;
		lastW: 0;
		lastH: 0;
		attachContentInvalidation();
	}

	local Function is attachContentInvalidation(){
		if { hasContent } then {
			local Dialog is selfRef: :;
			content:setOnInvalidate(fn: { selfRef:markLayoutDirty(); });
		}
	}

	## Applies [theme] to the dialog and its content subtree.
	replace Function is applyTheme(Theme is theme){
		:theme: theme;
		if { hasContent } then { content:applyTheme(theme: theme); }
		tipOverlay:applyTheme(theme: theme);
		layoutDirty: true;
		isDirty: true;
	}

	## Synchronizes the dialog's DPI scale with [scaleFactor] when it is about to open.
	replace Function is syncScaleIfOpening(Float is scaleFactor){
		if { !isShown && open:current() && scaleFactor > 0.0 && scaleFactor != scale:factor } then {
			setScale(scale: Scale(factor: scaleFactor));
		}
	}

	## Applies [scale] to the dialog and its content subtree.
	replace Function is setScale(Scale is scale){
		:scale: scale;
		if { hasContent } then { content:setScale(scale: scale); }
		tipOverlay:setScale(scale: scale);
		layoutDirty: true;
		isDirty: true;
	}

	## Marks the dialog canvas dirty so it repaints on the next poll.
	Function is requestRedraw(){
		isDirty: true;
	}

	## Marks the dialog content layout and canvas dirty so it re-measures and repaints on the next poll.
	## Assigns the application SVG icon [asset] to this dialog window.
	replace Function is setIconAsset(SvgAsset is asset){
		iconAsset: asset;
		if { isShown } then { win:setIconAsset(asset: asset); }
	}

	## Marks the dialog layout as needing remeasurement and repaint.
	Function is markLayoutDirty(){
		layoutDirty: true;
		isDirty: true;
	}

	local Function is paintDialog(){
		local Int is w: win:width();
		local Int is h: win:height();
		if { w <= 0 || h <= 0 } then { return; }
		if { w != lastW || h != lastH } then {
			canvas:resize(width: w, height: h);
			layoutDirty: true;
		}
		paintCtx:rebind(canvas: canvas);
		local DrawContext is ctx: paintCtx;
		theme:background:render(ctx: ctx, x: 0, y: 0, w: w, h: h, scaleFactor: scale:factor * theme:sizes:uiScaleFactor);
		if { hasContent } then {
			if { layoutDirty || content:layoutDirty } then {
				content:applyTheme(theme: theme);
				content:setScale(scale: scale);
				content:measure(c: Constraints(minW: w, maxW: w, minH: h, maxH: h));
				content:arrange(bounds: Rect(x: 0, y: 0, width: w, height: h));
				tipOverlay:applyTheme(theme: theme);
				tipOverlay:setScale(scale: scale);
				tipOverlay:setTarget(root: content);
				layoutDirty: false;
			}
			content:paint(ctx: ctx);
			content:paintOverlay(ctx: ctx);
			tipOverlay:paintOverlay(ctx: ctx);
		} else {
			local Function is cb: onPaint;
			cb(ctx, w, h, theme, scale);
		}
		win:present(canvas: canvas);
		lastW: w;
		lastH: h;
		isDirty: false;
	}

	local Function is openWindow(){
		if { isShown } then { return; }
		local Float is uiSf: theme:sizes:uiScaleFactor;
		local Float is preSc: if({ scale:factor > 0.0 }, { scale:factor }, { 1.0 });
		local Float is preEff: preSc * uiSf;
		local Int is preW: ((:widthPt * preEff) + 0.5) as Int;
		local Int is preH: ((:heightPt * preEff) + 0.5) as Int;
		if { hasContent && (widthPt <= 0.0 || heightPt <= 0.0) } then {
			content:applyTheme(theme: theme);
			content:setScale(scale: scale);
			local Int is preCapW: if({ widthPt > 0.0 }, { preW }, { ((900.0 * preEff) + 0.5) as Int });
			local Int is preCapH: if({ heightPt > 0.0 }, { preH }, { ((700.0 * preEff) + 0.5) as Int });
			local Size is preSz: content:measure(c: Constraints(minW: 0, maxW: preCapW, minH: 0, maxH: preCapH));
			if { widthPt <= 0.0 } then { preW: preSz:width; }
			if { heightPt <= 0.0 } then { preH: preSz:height; }
		}
		local Int is preMinW: ((:minWidthPt * preEff) + 0.5) as Int;
		local Int is preMinH: ((:minHeightPt * preEff) + 0.5) as Int;
		if { preW < preMinW } then { preW: preMinW; }
		if { preH < preMinH } then { preH: preMinH; }
		local Float is bufSc: preSc * 0.75;
		if { bufSc <= 0.0 } then { bufSc: 1.0; }
		local Int is initW: (((preW as Float) / bufSc) + 0.5) as Int;
		local Int is initH: (((preH as Float) / bufSc) + 0.5) as Int;
		if { initW <= 0 } then { initW: 480; }
		if { initH <= 0 } then { initH: 180; }
		win: SuitWindow(
			title: title,
			width: initW,
			height: initH,
			decorated: true,
			useVulkan: false
		);
		if { !win:open() } then {
			open:emit(value: false);
			return;
		}
		win:setIconAsset(asset: iconAsset);
		local Float is winSc: win:scaleFactor();
		if { winSc > 0.0 } then {
			scale: Scale(factor: winSc);
		}
		local Float is effSc: scale:factor * uiSf;
		local Int is targetW: ((:widthPt * effSc) + 0.5) as Int;
		local Int is targetH: ((:heightPt * effSc) + 0.5) as Int;
		if { hasContent && (widthPt <= 0.0 || heightPt <= 0.0) } then {
			content:applyTheme(theme: theme);
			content:setScale(scale: scale);
			local Int is capW: if({ widthPt > 0.0 }, { targetW }, { ((900.0 * effSc) + 0.5) as Int });
			local Int is capH: if({ heightPt > 0.0 }, { targetH }, { ((700.0 * effSc) + 0.5) as Int });
			local Size is csz: content:measure(c: Constraints(minW: 0, maxW: capW, minH: 0, maxH: capH));
			if { widthPt <= 0.0 } then { targetW: csz:width; }
			if { heightPt <= 0.0 } then { targetH: csz:height; }
		}
		local Int is scaledMinW: ((:minWidthPt * effSc) + 0.5) as Int;
		local Int is scaledMinH: ((:minHeightPt * effSc) + 0.5) as Int;
		if { targetW < scaledMinW } then { targetW: scaledMinW; }
		if { targetH < scaledMinH } then { targetH: scaledMinH; }
		local Int is sw: win:screenWidth();
		local Int is sh: win:screenHeight();
		if { sw > 0 && targetW > (sw * 90) / 100 } then { targetW: (sw * 90) / 100; }
		if { sh > 0 && targetH > (sh * 90) / 100 } then { targetH: (sh * 90) / 100; }
		if { scaledMinW > targetW } then { scaledMinW: targetW; }
		if { scaledMinH > targetH } then { scaledMinH: targetH; }
		local Int is dw: targetW - win:width();
		local Int is dh: targetH - win:height();
		if { dw < 0 } then { dw: -dw; }
		if { dh < 0 } then { dh: -dh; }
		if { targetW > 0 && targetH > 0 && (dw > 8 || dh > 8) } then {
			win:setSize(width: targetW, height: targetH);
		}
		if { scaledMinW > 0 || scaledMinH > 0 } then {
			win:setMinSize(minW: scaledMinW, minH: scaledMinH);
		}
		canvas: SuitCanvas(width: win:width(), height: win:height());
		attachContentInvalidation();
		layoutDirty: true;
		isShown: true;
		paintDialog();
	}

	## Closes the native dialog window if open.
	Function is closeWindow(){
		if { !isShown } then { return; }
		isShown: false;
		canvas:dispose();
		win:close();
	}

	## Advances dialog tick callback and content animations; returns `true` if a repaint is needed.
	replace Function of Boolean is tick(Int is nowMs){
		if { !isShown } then { return false; }
		local Boolean is wasDirty: isDirty;
		PatchWorkerPool:shared:drainCompleted();
		local Int is curPatchGen: PatchWorkerPool:shared:completedGeneration();
		if { curPatchGen != lastPatchGen } then {
			lastPatchGen: curPatchGen;
			isDirty: true;
		}
		local Function is cb: onTick;
		cb(nowMs);
		if { hasContent && content:stepAnimations(nowMs: nowMs) } then {
			isDirty: true;
			return true;
		}
		return !wasDirty && isDirty;
	}

	## Polls window events and repaints when needed; returns `true` when activity occurred.
	replace Function of Boolean is poll(){
		local Boolean is wantOpen: open:current();
		if { wantOpen && !isShown } then {
			openWindow();
			return true;
		}
		if { !wantOpen && isShown } then {
			closeWindow();
			return true;
		}
		if { !isShown } then { return false; }

		if { !win:pollTimeout(timeoutMs: 0) || win:consumeCloseRequested() } then {
			closeWindow();
			open:emit(value: false);
			return true;
		}

		local Boolean is active: isDirty;
		local Float is winSc: win:scaleFactor();
		if { winSc > 0.0 && winSc != scale:factor } then {
			setScale(scale: Scale(factor: winSc));
			active: true;
		}
		if { win:width() != lastW || win:height() != lastH } then {
			layoutDirty: true;
			isDirty: true;
			active: true;
		}

		local Boolean is polling: true;
		local Int is drained: 0;
		while { polling && drained < 256 } {
			local InputEvent is ev: win:pollEvent();
			if { ev:ordinal() == 0 } then {
				polling: false;
			} else {
				drained: drained + 1;
				active: true;
				local Boolean is escPressed: false;
				match ev when [
					InputEvent:Key: local Function(Int is key, Boolean is pressed, Int is mods){
						if { pressed && key == KeyCode:ESC } then {
							escPressed: true;
						}
						if { !escPressed && hasContent && pressed && key == KeyCode:TAB } then {
							if { FocusNav:shared:stepTab(root: content, reverse: KeyMod:hasShift(mods: mods)) } then {
								isDirty: true;
							}
						}
					},
					InputEvent:PointerButton: local Function(Int is button, Boolean is pressed, Int is x, Int is y){
						if { hasContent && pressed && (button == 1 || button == 272) } then {
							if { FocusNav:shared:syncClick(root: content, x: x, y: y) } then {
								isDirty: true;
							}
						}
					},
					else: local Function(){
						local Int is _noop: 0;
					}
				]
				if { escPressed } then {
					closeWindow();
					open:emit(value: false);
					return true;
				}
				if { hasContent } then {
					tipOverlay:onOverlayEvent(ev: ev) || content:onOverlayEvent(ev: ev) || content:onEvent(ev: ev);
					isDirty: true;
					if { !open:current() } then {
						closeWindow();
						return true;
					}
				}
			}
		}

		if { drained > 0 && hasContent } then {
			local Int is wantCur: content:cursorAt(x: win:pointerX(), y: win:pointerY());
			if { wantCur != lastAppliedCursor } then {
				lastAppliedCursor: wantCur;
				win:setCursor(kind: wantCur);
			}
		}

		if { isDirty } then {
			paintDialog();
			active: true;
		}
		return active;
	}

	## Returns this dialog's [SignalBag] for automatic subscription cleanup on [dispose].
	Function of SignalBag is signals(){
		return dialogSignals;
	}

	## Releases native window, content subtree, and canvas resources.
	replace Function is dispose(){
		dialogSignals:clear();
		if { hasContent } then {
			content:setOnInvalidate(fn: {});
			content:dispose();
		}
		closeWindow();
	}

	## Builds a generic dialog window with a title, a [Node] message body, and [DialogButton] actions.
	held Function of Dialog is compose(
		String is title: 'Dialog',
		Node is message: (),
		Array of DialogButton is buttons: Array(),
		BoolEmitter is open: (initial: false),
		Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT),
		Scale is scale: (factor: 1.0),
		Float is widthPt: 440.0,
		Float is heightPt: 200.0,
		Float is minWidthPt: 300.0,
		Float is minHeightPt: 140.0,
		Float is padPt: 12.0,
		Boolean is centerMessage: true,
		Boolean is closeOnAction: true
	){
		local Array of Node is rowItems: Array([Node()]);
		local Array of Boolean is rowFlex: Array([true]);
		local Int is i: 0;
		Loops:while({ i < buttons:length() }, {
			local DialogButton is btn: buttons:get(index: i);
			local Button is b: (
				label: btn:title,
				selected: btn:primary,
				padXPt: 16.0,
				onClick: local Function(){
					Conditional:if({ closeOnAction }, { open:emit(value: false); });
					local Function is cb: btn:onClick;
					cb();
				}
			);
			b:tooltip: btn:description;
			rowItems:add(item: b);
			rowFlex:add(item: false);
			i: i + 1;
		});
		local Row is buttonRow: (children: rowItems, flexFlags: rowFlex, gapPt: 8.0);
		local Node is bodyMsg: Conditional:if({ centerMessage }, {
			Column(
				children: Array([Node(), message, Node()]),
				flexFlags: Array([true, false, true])
			) as Node
		}, {
			message
		});
		local Node is body: Padding(
			all: padPt,
			child: Column(
				children: Array([bodyMsg, buttonRow]),
				flexFlags: Array([true, false]),
				gapPt: 10.0
			)
		);
		return Dialog(
			title: title,
			open: open,
			theme: theme,
			scale: scale,
			widthPt: widthPt,
			heightPt: heightPt,
			minWidthPt: minWidthPt,
			minHeightPt: minHeightPt,
			content: body,
			hasContent: true
		);
	}
}
