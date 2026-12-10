#! Package base:cli:cleo
#! Stateless frame layout builder and terminal ANSI diff/rewind emitter for Cleo.

Class is CleoRenderer{
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [BorderStyle, BorderGlyphs, CleoColor, CleoSection, CleoSlot, CleoSurfaceState, CleoText, CleoTheme, TitlePlacement]],
		['base', 'cli', 'cleo', as BorderGlyphs()],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'cli', 'cleo', as CleoText()],
		['base', 'struct', Array],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Output()]
	];

	## Builds a horizontal border or divider line with an optional inline title.
	Function of String is buildRuleLine(
		String is leftCap,
		String is fill,
		String is rightCap,
		Int is innerW,
		CleoColor is lineColor,
		String is titleText,
		CleoColor is tFg,
		CleoColor is tBg
	){
		local String is lc: lineColor:fgSeq();
		local String is rst: if({ lineColor:isSet() }, { Ansi:reset() }, { '' });
		if { titleText == '' } then {
			return lc . leftCap . CleoText:repeatStr(s: fill, count: innerW + 2) . rightCap . rst;
		}
		local String is fittedTitle: CleoText:truncate(text: titleText, maxCols: innerW);
		local Int is tw: CleoText:displayWidth(text: fittedTitle);
		local Int is rem: (innerW + 2) - 1 - tw;
		if { rem < 0 } then { rem: 0; }
		local String is styledTitle: fittedTitle;
		if { tFg:isSet() || tBg:isSet() } then {
			styledTitle: tBg:bgSeq() . tFg:fgSeq() . Ansi:bold() . fittedTitle . Ansi:reset();
		}
		return lc . leftCap . fill . rst . styledTitle . lc . CleoText:repeatStr(s: fill, count: rem) . rightCap . rst;
	}

	## Builds a padded header row inside optional outer borders.
	Function of String is buildHeaderRow(
		BorderStyle is outerBorder,
		CleoColor is borderColor,
		String is leftB,
		String is rightB,
		Int is innerW,
		String is titleText,
		CleoColor is tFg,
		CleoColor is tBg,
		CleoColor is secFg,
		CleoColor is secBg
	){
		local CleoColor is effFg: if({ tFg:isSet() }, { tFg }, { secFg });
		local CleoColor is effBg: if({ tBg:isSet() }, { tBg }, { secBg });
		local String is padded: CleoText:padRight(text: titleText, width: innerW);
		local String is styled: effBg:bgSeq() . effFg:fgSeq() . Ansi:bold() . padded . Ansi:reset();
		local String is bc: borderColor:fgSeq();
		local String is brst: if({ borderColor:isSet() }, { Ansi:reset() }, { '' });
		if { outerBorder == BorderStyle:NONE } then {
			return styled;
		}
		return "{{bc}}{{leftB}}{{brst}} {{styled}} {{bc}}{{rightB}}{{brst}}";
	}

	## Appends all rendered rows of [slot] wrapped with outer borders into [lines].
	Function is appendSlotRows(
		Array of String is lines,
		CleoSlot is slot,
		Int is innerW,
		CleoSection is sec,
		Boolean is hasOuter,
		String is bc,
		String is leftB,
		String is rightB,
		String is brst,
		Int is tickCount
	){
		local Array of String is rows: slot:renderInnerLines(innerW: innerW, secFg: sec:fgColor, secBg: sec:bgColor, tick: tickCount);
		times rows:length() { (Int is ri)
			local String is rowText: rows:get(index: ri, default: '');
			if { hasOuter } then {
				local String is padBg: if({ sec:bgColor:isSet() }, { sec:bgColor:bgSeq() . ' ' . Ansi:reset() }, { ' ' });
				lines:add(item: bc . leftB . brst . padBg . rowText . padBg . bc . rightB . brst);
			} else {
				lines:add(item: rowText);
			}
		}
	}

	## Builds the complete bordered frame as an array of terminal lines (caller holds lock).
	Function of Array of String is buildFrameLines(CleoSurfaceState is st, [CleoSection] is sections){
		local CleoTheme is th: st:theme;
		local Int is termW: Ansi:terminalWidth();
		local Int is totalW: st:width:resolve(termWidth: termW, minCols: st:minWidthCols, maxCols: st:maxWidthCols);
		st:lastFrameW: totalW;
		local Boolean is hasOuter: th:outerBorder != BorderStyle:NONE;
		local BorderGlyphs is og: BorderGlyphs:forStyle(style: th:outerBorder);
		local BorderGlyphs is dg: BorderGlyphs:forStyle(style: th:dividerBorder);

		local Int is innerW: if({ hasOuter }, { totalW - 4 }, { totalW });
		if { innerW < 8 } then { innerW: 8; }

		local Array of String is lines: Array();
		if { !st:hasCommittedHeader } then {
			if { hasOuter } then {
				lines:add(item: buildRuleLine(
					leftCap: og:topLeft, fill: og:top, rightCap: og:topRight,
					innerW: innerW, lineColor: th:borderColor,
					titleText: st:title, tFg: th:titleColor, tBg: th:titleBgColor
				));
			} else {
				if { st:title != '' } then {
					lines:add(item: buildHeaderRow(
						outerBorder: th:outerBorder, borderColor: th:borderColor,
						leftB: '', rightB: '', innerW: innerW,
						titleText: st:title, tFg: th:titleColor, tBg: th:titleBgColor,
						secFg: th:fgColor, secBg: th:bgColor
					));
				}
			}
		}

		local String is bc: th:borderColor:fgSeq();
		local String is brst: if({ th:borderColor:isSet() }, { Ansi:reset() }, { '' });
		local Int is visIdx: if({ st:hasCommittedHeader }, { 1 }, { 0 });
		times sections:length() { (Int is si)
			local CleoSection is sec: sections:get(index: si);
			local [CleoSlot] is active: sec:activeSlots();
			if { active:length() > 0 } then {
				if { visIdx > 0 && !(st:hasCommittedHeader && si == 0) } then {
					local Boolean is inlineSecTitle: sec:title != '' && sec:titlePlacement == TitlePlacement:INLINE_BORDER;
					if { th:dividerBorder != BorderStyle:NONE } then {
						local String is dl: if({ hasOuter }, { og:divLeft }, { dg:divLeft });
						local String is dr: if({ hasOuter }, { og:divRight }, { dg:divRight });
						local String is divTitle: if({ inlineSecTitle }, { sec:title }, { '' });
						lines:add(item: buildRuleLine(
							leftCap: dl, fill: dg:divMid, rightCap: dr,
							innerW: innerW, lineColor: th:dividerColor,
							titleText: divTitle,
							tFg: sec:titleColor, tBg: sec:titleBgColor
						));
					} else {
						if { inlineSecTitle } then {
							lines:add(item: buildHeaderRow(
								outerBorder: th:outerBorder, borderColor: th:borderColor,
								leftB: og:left, rightB: og:right, innerW: innerW,
								titleText: sec:title, tFg: sec:titleColor, tBg: sec:titleBgColor,
								secFg: sec:fgColor, secBg: sec:bgColor
							));
						}
					}
				}
				if { !(st:hasCommittedHeader && si == 0) && sec:title != '' && (sec:titlePlacement == TitlePlacement:HEADER_ROW || (visIdx == 0 && st:title != '')) } then {
					lines:add(item: buildHeaderRow(
						outerBorder: th:outerBorder, borderColor: th:borderColor,
						leftB: og:left, rightB: og:right, innerW: innerW,
						titleText: sec:title, tFg: sec:titleColor, tBg: sec:titleBgColor,
						secFg: sec:fgColor, secBg: sec:bgColor
					));
				}
				times active:length() { (Int is sli)
					appendSlotRows(
						lines: lines,
						slot: active:get(index: sli),
						innerW: innerW,
						sec: sec,
						hasOuter: hasOuter,
						bc: bc,
						leftB: og:left,
						rightB: og:right,
						brst: brst,
						tickCount: st:tickCount
					);
				}
				visIdx: visIdx + 1;
			}
		}

		if { hasOuter } then {
			lines:add(item: buildRuleLine(
				leftCap: og:bottomLeft, fill: og:bottom, rightCap: og:bottomRight,
				innerW: innerW, lineColor: th:borderColor,
				titleText: '', tFg: CleoColor:default(), tBg: CleoColor:default()
			));
		}
		return lines;
	}

	## Emits the top border/title in direct-output mode (caller holds lock).
	Function is emitDirectTop(CleoSurfaceState is st){
		if { st:directTopPrinted } then { return; }
		st:directTopPrinted: true;
		local CleoTheme is th: st:theme;
		local Int is termW: Ansi:terminalWidth();
		local Int is totalW: st:width:resolve(termWidth: termW, minCols: st:minWidthCols, maxCols: st:maxWidthCols);
		st:lastFrameW: totalW;
		local Boolean is hasOuter: th:outerBorder != BorderStyle:NONE;
		local BorderGlyphs is og: BorderGlyphs:forStyle(style: th:outerBorder);
		local Int is innerW: if({ hasOuter }, { totalW - 4 }, { totalW });
		if { innerW < 8 } then { innerW: 8; }
		if { hasOuter } then {
			Output:line(text: buildRuleLine(
				leftCap: og:topLeft, fill: og:top, rightCap: og:topRight,
				innerW: innerW, lineColor: th:borderColor,
				titleText: st:title, tFg: th:titleColor, tBg: th:titleBgColor
			));
		} else {
			if { st:title != '' } then {
				Output:line(text: buildHeaderRow(
					outerBorder: th:outerBorder, borderColor: th:borderColor,
					leftB: '', rightB: '', innerW: innerW,
					titleText: st:title, tFg: th:titleColor, tBg: th:titleBgColor,
					secFg: th:fgColor, secBg: th:bgColor
				));
			}
		}
	}

	## Emits a single slot immediately in direct-output mode (caller holds lock).
	Function is emitDirectSlot(CleoSurfaceState is st, CleoSection is sec, CleoSlot is slot){
		emitDirectTop(st: st);
		local CleoTheme is th: st:theme;
		local Int is termW: Ansi:terminalWidth();
		local Int is totalW: st:width:resolve(termWidth: termW, minCols: st:minWidthCols, maxCols: st:maxWidthCols);
		local Boolean is hasOuter: th:outerBorder != BorderStyle:NONE;
		local Int is innerW: if({ hasOuter }, { totalW - 4 }, { totalW });
		if { innerW < 8 } then { innerW: 8; }
		local BorderGlyphs is og: BorderGlyphs:forStyle(style: th:outerBorder);
		local BorderGlyphs is dg: BorderGlyphs:forStyle(style: th:dividerBorder);
		local String is bc: th:borderColor:fgSeq();
		local String is brst: if({ th:borderColor:isSet() }, { Ansi:reset() }, { '' });

		if { !sec:directHeaderPrinted } then {
			sec:directHeaderPrinted: true;
			local Int is visIdx: st:directSectionsEmitted;
			st:directSectionsEmitted: st:directSectionsEmitted + 1;
			if { visIdx > 0 } then {
				local Boolean is inlineSecTitle: sec:title != '' && sec:titlePlacement == TitlePlacement:INLINE_BORDER;
				if { th:dividerBorder != BorderStyle:NONE } then {
					local String is dl: if({ hasOuter }, { og:divLeft }, { dg:divLeft });
					local String is dr: if({ hasOuter }, { og:divRight }, { dg:divRight });
					local String is divTitle: if({ inlineSecTitle }, { sec:title }, { '' });
					Output:line(text: buildRuleLine(
						leftCap: dl, fill: dg:divMid, rightCap: dr,
						innerW: innerW, lineColor: th:dividerColor,
						titleText: divTitle,
						tFg: sec:titleColor, tBg: sec:titleBgColor
					));
				} else {
					if { inlineSecTitle } then {
						Output:line(text: buildHeaderRow(
							outerBorder: th:outerBorder, borderColor: th:borderColor,
							leftB: og:left, rightB: og:right, innerW: innerW,
							titleText: sec:title, tFg: sec:titleColor, tBg: sec:titleBgColor,
							secFg: sec:fgColor, secBg: sec:bgColor
						));
					}
				}
			}
			if { sec:title != '' && (sec:titlePlacement == TitlePlacement:HEADER_ROW || (visIdx == 0 && st:title != '')) } then {
				Output:line(text: buildHeaderRow(
					outerBorder: th:outerBorder, borderColor: th:borderColor,
					leftB: og:left, rightB: og:right, innerW: innerW,
					titleText: sec:title, tFg: sec:titleColor, tBg: sec:titleBgColor,
					secFg: sec:fgColor, secBg: sec:bgColor
				));
			}
		}

		local Array of String is rows: slot:renderInnerLines(innerW: innerW, secFg: sec:fgColor, secBg: sec:bgColor, tick: 0);
		times rows:length() { (Int is ri)
			local String is rowText: rows:get(index: ri, default: '');
			if { hasOuter } then {
				local String is padBg: if({ sec:bgColor:isSet() }, { sec:bgColor:bgSeq() . ' ' . Ansi:reset() }, { ' ' });
				Output:line(text: bc . og:left . brst . padBg . rowText . padBg . bc . og:right . brst);
			} else {
				Output:line(text: rowText);
			}
		}
	}

	## Computes how many terminal rows to rewind before drawing the next frame.
	Function of Int is computeRewindLines(CleoSurfaceState is st, Int is prevCount, Int is prevFrameW, Int is termW, Int is visCap){
		local Int is prevVisCap: if({ st:prevTermH > 1 }, { st:prevTermH - 1 }, { visCap });
		local Int is drawnPrevLines: if({ prevCount > prevVisCap }, { prevVisCap }, { prevCount });
		local Int is prevVisRows: drawnPrevLines;
		if { drawnPrevLines > 0 && termW > 0 && prevFrameW > termW } then {
			local Int is wrapFactor: ((prevFrameW - 1) / termW) + 1;
			prevVisRows: drawnPrevLines * wrapFactor;
		}
		return if({ prevVisRows > visCap }, { visCap }, { prevVisRows });
	}

	## Performs an incremental diff/rewind flush if dirty (caller holds lock).
	Function is flushUnlocked(CleoSurfaceState is st, [CleoSection] is sections){
		if { !st:dirty && st:pendingCommits:length() == 0 } then { return; }
		st:dirty: false;

		if { !st:ttyMode } then {
			times st:pendingCommits:length() { (Int is ci)
				Output:line(text: st:pendingCommits:get(index: ci, default: ''));
			}
			st:pendingCommits: Array();
			return;
		}

		local Int is prevFrameW: st:lastFrameW;
		local Boolean is pinningNow: false;
		if { st:pendingCommits:length() > 0 && !st:hasCommittedHeader } then {
			st:hasCommittedHeader: true;
			pinningNow: true;
		}
		local Array of String is nextLines: buildFrameLines(st: st, sections: sections);
		local Int is prevCount: st:prevLines:length();
		local Int is nextCount: nextLines:length();
		local Int is termW: Ansi:terminalWidth();
		local Int is termH: Ansi:terminalHeight();
		local Int is visCap: if({ termH > 1 }, { termH - 1 }, { 23 });
		local Boolean is resized: (st:prevTermW > 0 && termW != st:prevTermW) || (st:prevTermH > 0 && termH != st:prevTermH);
		local String is out: Ansi:beginSyncUpdate();

		local Int is startLineIdx: 0;
		if { nextCount > visCap } then {
			startLineIdx: nextCount - visCap;
		}

		if { st:altScreen } then {
			out: out . Ansi:moveTo(row: 1, col: 1) . Ansi:eraseToEnd();
		} else {
			local Int is upCount: computeRewindLines(st: st, prevCount: prevCount, prevFrameW: prevFrameW, termW: termW, visCap: visCap);
			if { pinningNow && upCount >= 2 } then {
				upCount: upCount - 2;
			}
			if { upCount > 0 } then {
				out: out . Ansi:cursorUp(n: upCount) . Ansi:carriageReturn();
			}
			if { resized && prevCount > 0 } then {
				out: out . Ansi:eraseToEnd();
			}
		}

		local Array of String is outParts: Array([out]);
		times st:pendingCommits:length() { (Int is ci)
			outParts:add(item: Ansi:eraseLine() . st:pendingCommits:get(index: ci, default: '') . "\n");
		}
		st:pendingCommits: Array();

		local Int is li: startLineIdx;
		while { li < nextCount } {
			outParts:add(item: Ansi:eraseLine() . nextLines:get(index: li, default: '') . "\n");
			li++;
		}
		if { (nextCount < prevCount && prevCount <= visCap) || resized } then {
			outParts:add(item: Ansi:eraseToEnd());
		}
		outParts:add(item: Ansi:endSyncUpdate());
		st:prevLines: nextLines;
		st:prevTermW: termW;
		st:prevTermH: termH;
		Output:consOut(text: outParts:join(separator: ''));
	}

	## Emits the final frame cleanly (caller holds lock).
	Function is flushFinalUnlocked(CleoSurfaceState is st, [CleoSection] is sections){
		st:dirty: false;
		if { !st:ttyMode } then {
			times st:pendingCommits:length() { (Int is ci)
				Output:line(text: st:pendingCommits:get(index: ci, default: ''));
			}
			st:pendingCommits: Array();
			if { st:directOutput } then {
				local CleoTheme is th: st:theme;
				if { st:directTopPrinted && th:outerBorder != BorderStyle:NONE } then {
					local Int is termW: Ansi:terminalWidth();
					local Int is totalW: st:width:resolve(termWidth: termW, minCols: st:minWidthCols, maxCols: st:maxWidthCols);
					local Int is innerW: totalW - 4;
					if { innerW < 8 } then { innerW: 8; }
					local BorderGlyphs is og: BorderGlyphs:forStyle(style: th:outerBorder);
					Output:line(text: buildRuleLine(
						leftCap: og:bottomLeft, fill: og:bottom, rightCap: og:bottomRight,
						innerW: innerW, lineColor: th:borderColor,
						titleText: '', tFg: CleoColor:default(), tBg: CleoColor:default()
					));
				}
				return;
			}
			local Array of String is finalLines: buildFrameLines(st: st, sections: sections);
			times finalLines:length() { (Int is fi)
				Output:line(text: finalLines:get(index: fi, default: ''));
			}
			return;
		}

		local Int is prevFrameW: st:lastFrameW;
		local Array of String is nextLines: buildFrameLines(st: st, sections: sections);
		local Int is prevCount: st:prevLines:length();
		local Int is nextCount: nextLines:length();
		local Int is termW: Ansi:terminalWidth();
		local Int is termH: Ansi:terminalHeight();
		local Int is visCap: if({ termH > 1 }, { termH - 1 }, { 23 });
		local Array of String is outParts: Array([Ansi:beginSyncUpdate()]);
		local Int is upCount: computeRewindLines(st: st, prevCount: prevCount, prevFrameW: prevFrameW, termW: termW, visCap: visCap);
		if { upCount > 0 } then {
			outParts:add(item: Ansi:cursorUp(n: upCount) . Ansi:carriageReturn());
		}
		if { prevCount > 0 } then {
			outParts:add(item: Ansi:eraseToEnd());
		}
		times st:pendingCommits:length() { (Int is ci)
			outParts:add(item: Ansi:eraseLine() . st:pendingCommits:get(index: ci, default: '') . "\n");
		}
		st:pendingCommits: Array();
		times nextCount { (Int is li)
			outParts:add(item: Ansi:eraseLine() . nextLines:get(index: li, default: '') . "\n");
		}
		outParts:add(item: Ansi:endSyncUpdate());
		st:prevLines: nextLines;
		st:prevTermW: termW;
		st:prevTermH: termH;
		Output:consOut(text: outParts:join(separator: ''));
	}
}
