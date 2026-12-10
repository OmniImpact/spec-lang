#! Package base:cli:cleo
#! A titled content section within a Cleo surface, supporting direct slots and reactive Emitter bindings.

Class is CleoSection{
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [BorderStyle, BorderGlyphs, CleoColor, CleoImage, CleoSlot, CleoSlotKind, CleoSurfaceState, CleoText, CleoTheme, TitlePlacement, ThrobberShape, ThrobberEffect]],
		['base', 'cli', 'cleo', as BorderGlyphs()],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'cli', 'cleo', as CleoText()],
		['base', 'signal', [Collector, TextEmitter, FloatEmitter, StringListEmitter]],
		['base', 'struct', Array],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Output()]
	];

	String is title: '';
	CleoColor is titleColor: CleoColor:default();
	CleoColor is titleBgColor: CleoColor:default();
	TitlePlacement is titlePlacement: TitlePlacement:INLINE_BORDER;
	CleoColor is fgColor: CleoColor:default();
	CleoColor is bgColor: CleoColor:default();

	CleoSurfaceState is state: ();
	[CleoSlot] is slots: [];
	[Collector] is boundCollectors: [];
	Boolean is directHeaderPrinted: false;
	Boolean is groupResolvedFirst: false;

	## Initializes a [CleoSection] bound to [state].
	replace Function is init(
		String is title: '',
		CleoColor is titleColor: CleoColor:default(),
		CleoColor is titleBgColor: CleoColor:default(),
		TitlePlacement is titlePlacement: TitlePlacement:INLINE_BORDER,
		CleoColor is fgColor: CleoColor:default(),
		CleoColor is bgColor: CleoColor:default(),
		CleoSurfaceState is state: ()
	){
		:title: title;
		:titleColor: titleColor;
		:titleBgColor: titleBgColor;
		:titlePlacement: titlePlacement;
		:fgColor: fgColor;
		:bgColor: bgColor;
		:state: state;
	}

	local Function of CleoSlot is appendSlot(CleoSlotKind is kind){
		local CleoSlot is slot: (id: 0, kind: kind, state: state);
		state:sync(action: {
			slot:id: state:allocSlotId();
			slots:push(item: slot);
			state:markDirty();
		});
		return slot;
	}

	## Appends a static or updatable text line and returns its [CleoSlot] handle.
	## @param text: Primary left-aligned line text.
	## @param color: Optional foreground color override.
	## @param rightText: Optional right-aligned text.
	## @param bold: Whether to render the row in bold.
	## @param wrap: When true, wraps overlong text instead of truncating.
	## @return: Thread-safe [CleoSlot] handle for updating or removing this row.
	Function of CleoSlot is addLine(
		String is text,
		CleoColor is color: CleoColor:default(),
		String is rightText: '',
		Boolean is bold: false,
		Boolean is wrap: false
	){
		local CleoSlot is s: appendSlot(kind: CleoSlotKind:LINE);
		state:sync(action: {
			s:text: text;
			s:rightText: rightText;
			s:fgColor: color;
			s:bold: bold;
			s:wrap: wrap;
			state:markDirty();
			if { state:directOutput && state:directStarted } then {
				emitDirectLine(slot: s);
			}
		});
		return s;
	}

	local Function is emitDirectLine(CleoSlot is slot){
		local CleoTheme is th: state:theme;
		local Int is termW: Ansi:terminalWidth();
		local Int is totalW: state:width:resolve(termWidth: termW, minCols: state:minWidthCols, maxCols: state:maxWidthCols);
		local Boolean is hasOuter: th:outerBorder != BorderStyle:NONE;
		local Int is innerW: if({ hasOuter }, { totalW - 4 }, { totalW });
		if { innerW < 8 } then { innerW: 8; }
		local BorderGlyphs is og: BorderGlyphs:forStyle(style: th:outerBorder);
		local BorderGlyphs is dg: BorderGlyphs:forStyle(style: th:dividerBorder);
		local String is bc: th:borderColor:fgSeq();
		local String is brst: if({ th:borderColor:isSet() }, { Ansi:reset() }, { '' });

		if { !state:directTopPrinted } then {
			state:directTopPrinted: true;
			state:lastFrameW: totalW;
			if { hasOuter } then {
				local String is lc: th:borderColor:fgSeq();
				local String is rst: if({ th:borderColor:isSet() }, { Ansi:reset() }, { '' });
				if { state:title == '' } then {
					Output:line(text: lc . og:topLeft . CleoText:repeatStr(s: og:top, count: innerW + 2) . og:topRight . rst);
				} else {
					local String is ft: CleoText:truncate(text: state:title, maxCols: innerW);
					local Int is rem: (innerW + 2) - 1 - CleoText:displayWidth(text: ft);
					if { rem < 0 } then { rem: 0; }
					local String is stTitle: if({ th:titleColor:isSet() || th:titleBgColor:isSet() }, {
						th:titleBgColor:bgSeq() . th:titleColor:fgSeq() . Ansi:bold() . ft . Ansi:reset()
					}, { ft });
					Output:line(text: lc . og:topLeft . og:top . rst . stTitle . lc . CleoText:repeatStr(s: og:top, count: rem) . og:topRight . rst);
				}
			}
		}

		if { !directHeaderPrinted } then {
			directHeaderPrinted: true;
			local Int is visIdx: state:directSectionsEmitted;
			state:directSectionsEmitted: visIdx + 1;
			if { visIdx > 0 && th:dividerBorder != BorderStyle:NONE } then {
				local String is dl: if({ hasOuter }, { og:divLeft }, { dg:divLeft });
				local String is dr: if({ hasOuter }, { og:divRight }, { dg:divRight });
				local String is dTitle: if({ title != '' && titlePlacement == TitlePlacement:INLINE_BORDER }, { title }, { '' });
				local String is dc: th:dividerColor:fgSeq();
				local String is drst: if({ th:dividerColor:isSet() }, { Ansi:reset() }, { '' });
				if { dTitle == '' } then {
					Output:line(text: dc . dl . CleoText:repeatStr(s: dg:divMid, count: innerW + 2) . dr . drst);
				} else {
					local String is fdt: CleoText:truncate(text: dTitle, maxCols: innerW);
					local Int is drem: (innerW + 2) - 1 - CleoText:displayWidth(text: fdt);
					if { drem < 0 } then { drem: 0; }
					local String is stSec: if({ titleColor:isSet() || titleBgColor:isSet() }, {
						titleBgColor:bgSeq() . titleColor:fgSeq() . Ansi:bold() . fdt . Ansi:reset()
					}, { fdt });
					Output:line(text: dc . dl . dg:divMid . drst . stSec . dc . CleoText:repeatStr(s: dg:divMid, count: drem) . dr . drst);
				}
			}
		}

		local Array of String is rows: slot:renderInnerLines(innerW: innerW, secFg: fgColor, secBg: bgColor, tick: 0);
		times rows:length() { (Int is ri)
			local String is rowText: rows:get(index: ri, default: '');
			if { hasOuter } then {
				local String is padBg: if({ bgColor:isSet() }, { bgColor:bgSeq() . ' ' . Ansi:reset() }, { ' ' });
				Output:line(text: bc . og:left . brst . padBg . rowText . padBg . bc . og:right . brst);
			} else {
				Output:line(text: rowText);
			}
		}
	}

	## Appends a spinner throbber row and returns its [CleoSlot] handle.
	## @return: Thread-safe [CleoSlot] handle that can be resolved via [resolve()] or reopened via [reopen()].
	Function of CleoSlot is addThrobber(String is text, CleoColor is color: CleoColor:default(), String is rightText: ''){
		local CleoSlot is s: appendSlot(kind: CleoSlotKind:THROBBER);
		state:sync(action: {
			s:text: text;
			s:rightText: rightText;
			s:fgColor: color;
			state:markDirty();
		});
		return s;
	}

	## Appends a configurable shape throbber row and returns its [CleoSlot] handle.
	Function of CleoSlot is addShapeThrobber(
		ThrobberShape is shape: ThrobberShape:DOT,
		ThrobberEffect is effect: ThrobberEffect:BLINK,
		String is text: '',
		CleoColor is color: CleoColor:default(),
		Array of CleoColor is palette: Array(),
		String is rightText: '',
		Boolean is queued: false
	){
		local CleoSlot is s: appendSlot(kind: CleoSlotKind:SHAPE_THROBBER);
		state:sync(action: {
			s:shape: shape;
			s:effect: effect;
			s:text: text;
			s:rightText: rightText;
			s:fgColor: color;
			s:palette: palette;
			s:queued: queued;
			state:markDirty();
		});
		return s;
	}

	## Appends a two-stage progress bar row and returns its [CleoSlot] handle.
	## @param text: Label displayed beside the progress bar.
	## @param stage1Color: Color of the primary filled region.
	## @param stage2Color: Color of the secondary overlaid region.
	## @param trackColor: Color of the unfilled track.
	## @param showTwoStagePercent: Whether to display percentage text on the right.
	## @return: Thread-safe [CleoSlot] handle updated via [updateProgress()].
	Function of CleoSlot is addProgress(
		String is text: '',
		CleoColor is stage1Color: CleoColor:ansi(code: 252),
		CleoColor is stage2Color: CleoColor:ansi(code: 243),
		CleoColor is trackColor: CleoColor:ansi(code: 236),
		Boolean is showTwoStagePercent: true
	){
		local CleoSlot is s: appendSlot(kind: CleoSlotKind:PROGRESS);
		state:sync(action: {
			s:text: text;
			s:stage1Color: stage1Color;
			s:stage2Color: stage2Color;
			s:trackColor: trackColor;
			s:showTwoStagePercent: showTwoStagePercent;
			state:markDirty();
		});
		return s;
	}

	## Appends a TrueColor pixel canvas row and returns its [CleoSlot] handle.
	Function of CleoSlot is addImage(CleoImage is image){
		local CleoSlot is s: appendSlot(kind: CleoSlotKind:IMAGE);
		state:sync(action: {
			s:image: image;
			state:markDirty();
		});
		return s;
	}

	## Appends pre-formatted ASCII art lines and returns their [CleoSlot] handle.
	Function of CleoSlot is addAsciiImage(Array of String is lines){
		local CleoSlot is s: appendSlot(kind: CleoSlotKind:ASCII);
		state:sync(action: {
			s:asciiLines: lines;
			state:markDirty();
		});
		return s;
	}

	## Appends a reactive line bound to [text] (and optional [rightText]) emitters.
	## @notice Collectors are disposed automatically when [Cleo:finish()] calls [unbind()].
	## @return: Thread-safe [CleoSlot] handle.
	Function of CleoSlot is addBoundLine(
		TextEmitter is text,
		TextEmitter is rightText: (initial: ''),
		CleoColor is color: CleoColor:default(),
		Boolean is bold: false,
		Boolean is wrap: false
	){
		local CleoSlot is slot: addLine(
			text: text:current(),
			color: color,
			rightText: rightText:current(),
			bold: bold,
			wrap: wrap
		);
		boundCollectors:push(item: text:collect(onEmit: local Function(String is v){
			slot:update(text: v);
		}));
		boundCollectors:push(item: rightText:collect(onEmit: local Function(String is v){
			state:sync(action: {
				slot:rightText: v;
				state:markDirty();
			});
		}));
		return slot;
	}

	## Appends a reactive two-stage progress bar bound to [text] and [stage1]/[stage2] emitters.
	## @notice Collectors are disposed automatically when [Cleo:finish()] calls [unbind()].
	## @return: Thread-safe [CleoSlot] handle.
	Function of CleoSlot is addBoundProgress(
		TextEmitter is text,
		FloatEmitter is stage1,
		FloatEmitter is stage2: (initial: 0.0),
		CleoColor is stage1Color: CleoColor:ansi(code: 252),
		CleoColor is stage2Color: CleoColor:ansi(code: 243),
		CleoColor is trackColor: CleoColor:ansi(code: 236),
		Boolean is showTwoStagePercent: true
	){
		local CleoSlot is slot: addProgress(
			text: text:current(),
			stage1Color: stage1Color,
			stage2Color: stage2Color,
			trackColor: trackColor,
			showTwoStagePercent: showTwoStagePercent
		);
		slot:updateProgress(text: text:current(), stage1: stage1:current(), stage2: stage2:current());
		boundCollectors:push(item: text:collect(onEmit: local Function(String is v){
			state:sync(action: {
				slot:text: v;
				state:markDirty();
			});
		}));
		boundCollectors:push(item: stage1:collect(onEmit: local Function(Float is v){
			state:sync(action: {
				slot:stage1: v;
				state:markDirty();
			});
		}));
		boundCollectors:push(item: stage2:collect(onEmit: local Function(Float is v){
			state:sync(action: {
				slot:stage2: v;
				state:markDirty();
			});
		}));
		return slot;
	}

	## Reactively binds this section's rows to a [StringListEmitter].
	## @notice Reuses existing slots across list updates and marks excess slots removed.
	Function is bindLines(
		StringListEmitter is items,
		CleoColor is color: CleoColor:default(),
		Boolean is bold: false,
		Boolean is wrap: false
	){
		local [CleoSlot] is boundSlots: [];
		local Function is applyList: local Function([String] is rows){
			state:sync(action: {
				local Int is i: 0;
				while { i < rows:length() } {
					local String is txt: rows:get(index: i);
					if { i < boundSlots:length() } then {
						local CleoSlot is existing: boundSlots:get(index: i);
						existing:text: txt;
						existing:removed: false;
					} else {
						local Int is sid: state:allocSlotId();
						local CleoSlot is ns: (id: sid, kind: CleoSlotKind:LINE, state: state);
						ns:text: txt;
						ns:fgColor: color;
						ns:bold: bold;
						ns:wrap: wrap;
						slots:push(item: ns);
						boundSlots:push(item: ns);
					}
					i++;
				}
				while { i < boundSlots:length() } {
					boundSlots:get(index: i):removed: true;
					i++;
				}
				state:markDirty();
			});
		};
		applyList(rows: items:current());
		boundCollectors:push(item: items:collect(onEmit: applyList));
	}

	## Detaches all reactive collectors registered on this section.
	Function is unbind(){
		times boundCollectors:length() { (Int is i)
			boundCollectors:get(index: i):dispose();
		}
		boundCollectors: [];
	}

	## Moves a resolved throbber slot ahead of unresolved slots when [groupResolvedFirst] is enabled.
	Function is promoteResolved(CleoSlot is target){
		if { !groupResolvedFirst } then { return; }
		state:sync(action: {
			local Int is n: slots:length();
			local Int is curPos: -1;
			local Int is k: 0;
			while { k < n && curPos < 0 } {
				if { slots:get(index: k):id == target:id } then { curPos: k; }
				k++;
			}
			if { curPos > 0 } then {
				local Int is insPos: 0;
				while { insPos < curPos && slots:get(index: insPos):resolved } {
					insPos++;
				}
				if { insPos < curPos } then {
					local Int is sh: curPos;
					while { sh > insPos } {
						slots:set(index: sh, item: slots:get(index: sh - 1));
						sh--;
					}
					slots:set(index: insPos, item: target);
				}
			}
			state:markDirty();
		});
	}

	## Updates the section title and marks the surface dirty.
	Function is setTitle(String is title){
		state:sync(action: {
			:title: title;
			state:markDirty();
		});
	}

	## Updates the section foreground and background colors and marks the surface dirty.
	Function is setColors(CleoColor is fgColor: CleoColor:default(), CleoColor is bgColor: CleoColor:default()){
		state:sync(action: {
			:fgColor: fgColor;
			:bgColor: bgColor;
			state:markDirty();
		});
	}

	## Returns active (non-removed) slots in display order (caller holds lock).
	Function of [CleoSlot] is activeSlots(){
		local [CleoSlot] is out: [];
		times slots:length() { (Int is i)
			local CleoSlot is s: slots:get(index: i);
			if { !s:removed } then {
				out:push(item: s);
			}
		}
		return out;
	}

	## Returns `true` when this section has at least one active slot.
	Function of Boolean is hasActiveSlots(){
		times slots:length() { (Int is i)
			if { !slots:get(index: i):removed } then { return true; }
		}
		return false;
	}
}
