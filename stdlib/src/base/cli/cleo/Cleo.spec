#! Package base:cli:cleo
#! Command Line Enhanced Output — flicker-free bordered sections, typed slot handles,
#! reactive Emitter bindings, live throbbers, progress bars, and direct streaming output.

Class is Cleo{
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [BorderGlyphs, BorderStyle, CleoColor, CleoRenderer, CleoSection, CleoSlot, CleoSlotKind, CleoSurfaceState, CleoTheme, CleoWidth, TitlePlacement]],
		['base', 'cli', 'cleo', as BorderGlyphs()],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'cli', 'cleo', as CleoRenderer()],
		['base', 'cli', 'cleo', as CleoTheme()],
		['base', 'cli', 'cleo', as CleoWidth()],
		['base', 'struct', Array],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Defer()],
		['base', 'sys', as Output()],
		['base', 'sys', as Time()],
		['base', 'sys', 'thread', ThreadScope]
	];

	CleoSurfaceState is state: ();
	[CleoSection] is sections: [];
	CleoSection is defaultSection: ();

	## Initializes a new [Cleo] surface with [title], [theme], [width], and lifecycle flags.
	## @param title: Optional top-level frame title.
	## @param theme: Border and color theme ([CleoTheme:rounded()] by default).
	## @param width: Target surface width specification.
	## @param minWidthCols: Minimum resolved width in terminal columns.
	## @param maxWidthCols: Maximum resolved width (`0` means uncapped up to terminal width).
	## @param tickIntervalMs: Live animation timer interval in milliseconds (`<= 0` disables ticks).
	## @param altScreen: Whether live TTY mode enters the alternate screen buffer.
	## @param directOutput: Whether to stream LINE slots immediately instead of diffing a live frame.
	replace Function is init(
		String is title: '',
		CleoTheme is theme: CleoTheme:rounded(),
		CleoWidth is width: CleoWidth():percent(pct: 100),
		Int is minWidthCols: 24,
		Int is maxWidthCols: 0,
		Int is tickIntervalMs: 140,
		Boolean is altScreen: false,
		Boolean is directOutput: false
	){
		state: CleoSurfaceState();
		state:title: title;
		state:theme: theme;
		state:width: width;
		state:minWidthCols: minWidthCols;
		state:maxWidthCols: maxWidthCols;
		state:tickIntervalMs: tickIntervalMs;
		state:altScreen: altScreen;
		state:directOutput: directOutput;

		sections: [];
		local CleoSection is defSec: (
			title: '',
			titleColor: theme:titleColor,
			titleBgColor: theme:titleBgColor,
			titlePlacement: theme:sectionTitlePlacement,
			fgColor: theme:fgColor,
			bgColor: theme:bgColor,
			state: state
		);
		defaultSection: defSec;
		sections:push(item: defSec);
	}

	## Creates a standard grayscale rounded Cleo surface for Spec CLI tools.
	## @param title: Top-level frame title.
	## @param directOutput: Whether to stream output line-by-line without a live frame.
	## @return: Configured [Cleo] surface using [CleoTheme:tool()].
	held Function of Cleo is toolUi(String is title, Boolean is directOutput: false){
		return Cleo(
			title: title,
			theme: CleoTheme:tool(),
			width: CleoWidth():percent(pct: 100),
			directOutput: directOutput
		);
	}

	## Opens a scoped live Cleo session on [scope], invokes [body(ui)], and guarantees [finish()] on exit.
	## @param scope: Active [ThreadScope] that owns the live animation timer.
	## @param body: Callback receiving the started [Cleo] surface.
	held Function is open(
		ThreadScope is scope,
		String is title: '',
		CleoTheme is theme: CleoTheme:rounded(),
		CleoWidth is width: CleoWidth():percent(pct: 100),
		Int is tickIntervalMs: 140,
		Boolean is altScreen: false,
		Function is body
	){
		local Cleo is ui: (
			title: title,
			theme: theme,
			width: width,
			tickIntervalMs: tickIntervalMs,
			altScreen: altScreen
		);
		ui:start(scope: scope);
		local Function is cleanup: local Function(){
			ui:finish();
		};
		Defer:push(action: cleanup);
		body(ui);
	}

	## Returns the default section for simple single-section CLI surfaces.
	Function of CleoSection is section(){
		return defaultSection;
	}

	## Adds a new titled section inheriting unset colors from the surface theme.
	## @notice Replaces the initial empty untitled default section in-place if unused.
	## @return: Newly created [CleoSection] handle.
	Function of CleoSection is addSection(
		String is title: '',
		CleoColor is titleColor: CleoColor:default(),
		CleoColor is titleBgColor: CleoColor:default(),
		TitlePlacement is titlePlacement: TitlePlacement:INLINE_BORDER,
		CleoColor is fgColor: CleoColor:default(),
		CleoColor is bgColor: CleoColor:default()
	){
		local CleoTheme is th: state:theme;
		local CleoColor is effTC: if({ titleColor:isSet() }, { titleColor }, { th:sectionTitleColor });
		local CleoColor is effTB: if({ titleBgColor:isSet() }, { titleBgColor }, { th:sectionTitleBgColor });
		local CleoColor is effFg: if({ fgColor:isSet() }, { fgColor }, { th:fgColor });
		local CleoColor is effBg: if({ bgColor:isSet() }, { bgColor }, { th:bgColor });
		local CleoSection is sec: (
			title: title,
			titleColor: effTC,
			titleBgColor: effTB,
			titlePlacement: titlePlacement,
			fgColor: effFg,
			bgColor: effBg,
			state: state
		);
		state:sync(action: {
			if { sections:length() == 1 && !defaultSection:hasActiveSlots() && defaultSection:title == '' } then {
				sections:set(index: 0, item: sec);
				defaultSection: sec;
			} else {
				sections:push(item: sec);
			}
			state:markDirty();
		});
		return sec;
	}

	## Adds a standard grayscale section styled with [CleoTheme:tool()].
	Function of CleoSection is addToolSection(String is title){
		local CleoTheme is t: CleoTheme:tool();
		return addSection(
			title: title,
			titleColor: t:sectionTitleColor,
			titleBgColor: t:sectionTitleBgColor,
			titlePlacement: t:sectionTitlePlacement,
			fgColor: t:fgColor
		);
	}

	## Enables or disables direct line-by-line streaming output.
	Function is setDirectOutput(Boolean is enabled){
		state:sync(action: {
			state:directOutput: enabled;
		});
	}

	## Queues a permanent line to be printed above the live frame on next flush.
	Function is commitLine(String is text, CleoColor is color: CleoColor:default()){
		local String is styled: if({ color:isSet() }, { color:fgSeq() . text . Ansi:reset() }, { text });
		local Boolean is isLive: false;
		state:sync(action: {
			state:pendingCommits:add(item: styled);
			state:markDirty();
			isLive: state:running;
		});
		if { isLive } then { flush(); }
	}

	## Commits a rendered slot permanently above the live frame.
	Function is commitSlot(CleoSection is section, CleoSlot is slot){
		local Boolean is isLive: false;
		state:sync(action: {
			if { state:directOutput } then {
				if { state:directStarted } then {
					CleoRenderer:emitDirectSlot(st: state, sec: section, slot: slot);
				}
				return;
			}
			local CleoTheme is th: state:theme;
			local Int is termW: Ansi:terminalWidth();
			local Int is totalW: state:width:resolve(termWidth: termW, minCols: state:minWidthCols, maxCols: state:maxWidthCols);
			local Boolean is hasOuter: th:outerBorder != BorderStyle:NONE;
			local Int is innerW: if({ hasOuter }, { totalW - 4 }, { totalW });
			if { innerW < 8 } then { innerW: 8; }
			local BorderGlyphs is og: BorderGlyphs:forStyle(style: th:outerBorder);
			local String is bc: th:borderColor:fgSeq();
			local String is brst: if({ th:borderColor:isSet() }, { Ansi:reset() }, { '' });
			local Array of String is rows: slot:renderInnerLines(innerW: innerW, secFg: section:fgColor, secBg: section:bgColor, tick: state:tickCount);
			times rows:length() { (Int is ri)
				local String is rowText: rows:get(index: ri, default: '');
				if { hasOuter } then {
					local String is padBg: if({ section:bgColor:isSet() }, { section:bgColor:bgSeq() . ' ' . Ansi:reset() }, { ' ' });
					state:pendingCommits:add(item: bc . og:left . brst . padBg . rowText . padBg . bc . og:right . brst);
				} else {
					state:pendingCommits:add(item: rowText);
				}
			}
			state:markDirty();
			isLive: state:running;
		});
		if { isLive } then { flush(); }
	}

	## Starts direct line-by-line output mode without requiring a ThreadScope,
	## flushing any existing LINE slots in [sections].
	Function is startDirect(){
		local Boolean is startedNow: false;
		state:sync(action: {
			if { state:running } then { return; }
			state:directOutput: true;
			state:ttyMode: false;
			state:running: true;
			state:directStarted: true;
			CleoRenderer:emitDirectTop(st: state);
			times sections:length() { (Int is si)
				local CleoSection is sec: sections:get(index: si);
				local [CleoSlot] is active: sec:activeSlots();
				times active:length() { (Int is sli)
					local CleoSlot is sl: active:get(index: sli);
					if { sl:kind == CleoSlotKind:LINE } then {
						CleoRenderer:emitDirectSlot(st: state, sec: sec, slot: sl);
					}
				}
			}
			state:markDirty();
			startedNow: true;
		});
		if { startedNow } then { flush(); }
	}

	## Starts the live rendering loop on [scope].
	## @param scope: Active [ThreadScope] for the animation interval timer in TTY mode.
	Function is start(ThreadScope is scope){
		local Boolean is isDirect: false;
		local Boolean is isTty: false;
		local Int is intervalMs: 0;
		local Boolean is startedNow: false;
		state:sync(action: {
			if { state:running } then { return; }
			startedNow: true;
			isDirect: state:directOutput;
			intervalMs: state:tickIntervalMs;
			if { isDirect } then {
				state:ttyMode: false;
				state:running: true;
				state:directStarted: true;
				CleoRenderer:emitDirectTop(st: state);
				times sections:length() { (Int is si)
					local CleoSection is sec: sections:get(index: si);
					local [CleoSlot] is active: sec:activeSlots();
					times active:length() { (Int is sli)
						local CleoSlot is sl: active:get(index: sli);
						if { sl:kind == CleoSlotKind:LINE } then {
							CleoRenderer:emitDirectSlot(st: state, sec: sec, slot: sl);
						}
					}
				}
				state:markDirty();
				return;
			}
			isTty: Ansi:isTty();
			state:ttyMode: isTty;
			if { isTty } then {
				Ansi:enableVirtualTerminal();
				if { state:altScreen } then {
					Output:consOut(text: Ansi:enterAltScreen() . Ansi:hideCursor());
				} else {
					Output:consOut(text: Ansi:hideCursor());
				}
			}
			state:running: true;
			state:markDirty();
		});
		if { !startedNow } then { return; }
		flush();
		if { !isDirect && isTty && intervalMs > 0 } then {
			local Int is tid: Time:setInterval(scope: scope, ms: intervalMs, count: 0, callback: {
				tick();
			});
			state:sync(action: {
				state:timerId: tid;
			});
		}
	}

	## Advances animation tick state and flushes if running.
	Function is tick(){
		state:sync(action: {
			if { !state:running } then { return; }
			state:tickCount: state:tickCount + 1;
			state:markDirty();
			CleoRenderer:flushUnlocked(st: state, sections: sections);
		});
	}

	## Marks the surface dirty and triggers an immediate flush.
	Function is flush(){
		state:sync(action: {
			if { state:directOutput && state:directStarted } then {
				times sections:length() { (Int is si)
					local CleoSection is sec: sections:get(index: si);
					local [CleoSlot] is active: sec:activeSlots();
					times active:length() { (Int is sli)
						local CleoSlot is sl: active:get(index: sli);
						CleoRenderer:emitDirectSlot(st: state, sec: sec, slot: sl);
					}
				}
				state:dirty: false;
				return;
			}
			CleoRenderer:flushUnlocked(st: state, sections: sections);
		});
	}

	## Builds the current frame as an array of terminal lines (thread-safe).
	Function of Array of String is buildFrameLines(){
		local Array of String is lines: Array();
		state:sync(action: {
			lines: CleoRenderer:buildFrameLines(st: state, sections: sections);
		});
		return lines;
	}

	## One-shot snapshot render: prints the current framed layout without timers or cursor control.
	Function is render(){
		local Array of String is lines: :buildFrameLines();
		times lines:length() { (Int is i)
			Output:line(text: lines:get(index: i, default: ''));
		}
	}

	## Stops any live timer, emits the final frame, restores cursor/alt-screen, and unbinds sections.
	Function is finish(){
		local Int is tid: -1;
		local Boolean is wasTty: false;
		local Boolean is wasAlt: false;
		state:sync(action: {
			tid: state:timerId;
			state:timerId: -1;
			state:running: false;
			wasTty: state:ttyMode;
			wasAlt: state:altScreen;
			state:markDirty();
		});

		if { tid >= 0 } then {
			Time:cancelTimer(timerId: tid);
		}
		if { wasTty && wasAlt } then {
			state:sync(action: {
				state:prevLines: Array();
				state:prevTermW: 0;
				state:prevTermH: 0;
				state:lastFrameW: 0;
				Output:consOut(text: Ansi:exitAltScreen());
			});
		}
		state:sync(action: {
			CleoRenderer:flushFinalUnlocked(st: state, sections: sections);
		});
		if { wasTty } then {
			Output:consOut(text: Ansi:showCursor());
		}
		times sections:length() { (Int is si)
			sections:get(index: si):unbind();
		}
	}
}
