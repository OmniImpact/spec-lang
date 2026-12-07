#! Package base:wardrobe
#! Reusable Markdown document renderer built on [base:scrap] widgets, [CodeEditorView],
#! and inline [MarkdownLink] nodes, with optional [MarkdownTheme] overrides, table rendering,
#! and heading anchor scrolling.

Class of Node is MarkdownView{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'signal', [TextEmitter, BoolEmitter, SignalBag]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Column, Align, Padding, FlowH, Row]],
		['base', 'scrap', [Icon, Label, Line, Panel, ScrollView, SectionH]],
		['base', 'wardrobe', [CodeEditorView, MarkdownLink, MarkdownTheme, TextView]]
	];

	TextEmitter is markdown: TextEmitter(initial: '');
	MarkdownTheme is markdownTheme: MarkdownTheme();
	Boolean is scrollable: true;
	BoolEmitter is tintColorEmoji: BoolEmitter(initial: true);
	Function is onLinkClick: local Function(String is _target){};
	Function of Boolean is canResolveLink: local Function of Boolean(String is _target){ return true; };

	SignalBag is signalBag: SignalBag();
	Column is contentCol: Column();
	ScrollView is scrollView: ScrollView();
	Map of Node is anchorNodes: [:];
	Map of Boolean is knownAnchors: [:];
	Map of CodeEditorView is sigEditorsByTag: [:];
	String is pendingSigTag: '';
	String is pendingAnchor: '';
	Map of String is headingIcons: [:];
	String is pendingHeadingIcon: '';

	## Initializes a new [MarkdownView] instance with [markdown].
	replace Function is init(
		TextEmitter is markdown: TextEmitter(initial: ''),
		MarkdownTheme is markdownTheme: MarkdownTheme(),
		Boolean is scrollable: true,
		BoolEmitter is tintColorEmoji: BoolEmitter(initial: true),
		Function is onLinkClick: local Function(String is _target){},
		Function of Boolean is canResolveLink: local Function of Boolean(String is _target){ return true; },
		Map of String is headingIcons: [:]
	){
		:markdown: markdown;
		:markdownTheme: markdownTheme;
		:scrollable: scrollable;
		:tintColorEmoji: tintColorEmoji;
		:onLinkClick: onLinkClick;
		:canResolveLink: canResolveLink;
		:headingIcons: headingIcons;

		contentCol: Column(gapPt: :markdownTheme:blockGapPt, crossAlign: Align:STRETCH);
		contentCol:setPaddingPt(all: :markdownTheme:paddingPt);

		if { :scrollable } then {
			scrollView: ScrollView(
				child: contentCol,
				showEndCaps: true,
				showJumpButtons: true
			);
			addChild(child: scrollView);
		} else {
			addChild(child: contentCol);
		}

		rebuild();

		signalBag:track(
			slot: 'markdown',
			emitter: :markdown,
			collector: :markdown:collect(onEmit: local Function(String is _next){
				rebuild();
				if { :scrollable } then {
					scrollView:scrollTo(y: 0, animate: false);
				}
			})
		);
	}

	## Sets markdown using [next].
	Function is setMarkdown(String is next){
		markdown:emit(value: next);
	}

	## Sets markdown theme using [next].
	Function is setMarkdownTheme(MarkdownTheme is next){
		markdownTheme: next;
		contentCol:setPaddingPt(all: markdownTheme:paddingPt);
		rebuild();
	}

	local Function of String is toAnchorSlug(String is headingText){
		local String is low: cleanInline(raw: headingText):trim():toLower();
		local String is out: '';
		local Int is len: low:runeCount();
		local Int is i: 0;
		while { i < len } {
			local Int is cp: low:codePointAtRune(runeIndex: i, default: 0);
			local Boolean is isAlnum: (cp >= 97 && cp <= 122) || (cp >= 48 && cp <= 57);
			if { isAlnum || cp == 45 } then {
				out: out . low:runeAt(runeIndex: i, default: '');
			} else {
				if { cp == 32 || cp == 95 } then {
					out: out . '-';
				}
			}
			i: i + 1;
		}
		return out;
	}

	## Performs scroll to anchor ([anchor]), returning `true` on success.
	Function of Boolean is scrollToAnchor(String is anchor){
		if { !scrollable } then { return false; }
		local String is slug: anchor:trim():toLower();
		if { slug:sStartsWith(prefix: '#') } then {
			slug: slug:sliceRunes(start: 1, end: slug:runeCount());
		}
		if { slug == '' || !anchorNodes:has(key: slug) } then { return false; }
		local Node is targetNode: anchorNodes:get(key: slug, default: Node());
		local Int is relY: targetNode:bounds:y - contentCol:bounds:y;
		if { relY < 0 } then { relY: 0; }
		scrollView:scrollTo(y: relY, animate: true);
		return true;
	}

	## Sets pending anchor using [anchor].
	Function is setPendingAnchor(String is anchor){
		pendingAnchor: anchor;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		if { children:length() > 0 } then {
			local Size is csz: children:get(index: 0):measure(c: c);
			return Size(width: c:clampW(w: csz:width), height: c:clampH(h: csz:height));
		}
		return Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		if { children:length() > 0 } then {
			children:get(index: 0):arrange(bounds: bounds);
		}
		if { pendingAnchor != '' } then {
			local String is anc: pendingAnchor;
			pendingAnchor: '';
			scrollToAnchor(anchor: anc);
		}
	}

	local Function of String is cleanInline(String is raw){
		local String is out: raw;
		out: out:sReplaceAll(search: '**', replacement: '');
		out: out:sReplaceAll(search: '__', replacement: '');
		out: out:sReplaceAll(search: '`', replacement: '');
		local Int is safety: 0;
		while { safety < 64 } {
			local Int is lb: out:sFind(needle: '[');
			if { lb < 0 } then { return out; }
			local Int is rb: out:sFind(needle: '](', fromRune: lb);
			if { rb < 0 } then { return out; }
			local Int is rp: out:sFind(needle: ')', fromRune: rb + 2);
			if { rp < 0 } then { return out; }
			local String is before: out:sliceRunes(start: 0, end: lb);
			local String is label: out:sliceRunes(start: lb + 1, end: rb);
			local String is after: out:sliceRunes(start: rp + 1, end: out:runeCount());
			out: before . label . after;
			safety: safety + 1;
		}
		return out;
	}

	local Function of Boolean is hasInlineLinks(String is raw){
		local Int is lb: raw:sFind(needle: '[');
		if { lb < 0 } then { return false; }
		local Int is rb: raw:sFind(needle: '](', fromRune: lb);
		if { rb < 0 } then { return false; }
		local Int is rp: raw:sFind(needle: ')', fromRune: rb + 2);
		return rp > rb;
	}

	local Function of Boolean is linkResolves(String is target){
		local String is t: target:trim();
		if { t == '' } then { return false; }
		if { t:sStartsWith(prefix: '#@arg:') } then { return true; }
		if { t:sStartsWith(prefix: '#') } then {
			local String is slug: t:sliceRunes(start: 1, end: t:runeCount()):trim():toLower();
			return slug != '' && knownAnchors:has(key: slug);
		}
		return canResolveLink(t);
	}

	local Function is highlightSigArg(String is sigTag, String is argName, Boolean is active){
		if { !sigEditorsByTag:has(key: sigTag) } then { return; }
		local CodeEditorView is ed: sigEditorsByTag:get(key: sigTag, default: CodeEditorView());
		if { !active } then {
			ed:hasSelection: false;
			ed:selAnchorLine: 0;
			ed:selAnchorCol: 0;
			ed:cursorLine: 0;
			ed:cursorCol: 0;
			return;
		}
		local String is sigText: ed:text:current();
		local String is pattern: ' is ' . argName;
		local Int is pIdx: sigText:sFind(needle: pattern);
		local Int is col: if({ pIdx >= 0 }, { pIdx + 4 }, { sigText:sFind(needle: argName) });
		if { col >= 0 } then {
			ed:hasSelection: true;
			ed:selAnchorLine: 0;
			ed:selAnchorCol: col;
			ed:cursorLine: 0;
			ed:cursorCol: col + argName:runeCount();
		}
	}

	local Function of MarkdownLink is makeInlineArgRef(String is label, String is target, Float is scale){
		# target format: #@arg:L<line>:<argName>
		local String is rest: target:sliceRunes(start: 6, end: target:runeCount());
		local Int is colonIdx: rest:sFind(needle: ':');
		local String is sigTag: if({ colonIdx > 0 }, { rest:sliceRunes(start: 0, end: colonIdx) }, { '' });
		local String is argName: if({ colonIdx > 0 }, { rest:sliceRunes(start: colonIdx + 1, end: rest:runeCount()) }, { label });
		return MarkdownLink(
			text: label,
			target: target,
			sizeMultiplier: scale,
			bold: false,
			mono: true,
			tooltip: 'Parameter: ' . argName,
			onClick: {
				highlightSigArg(sigTag: sigTag, argName: argName, active: true);
			},
			onHover: local Function(Boolean is inside){
				highlightSigArg(sigTag: sigTag, argName: argName, active: inside);
			}
		);
	}

	local Function of MarkdownLink is makeInlineLink(String is label, String is target, Float is scale, Boolean is bold){
		return MarkdownLink(
			text: label,
			target: target,
			sizeMultiplier: scale,
			bold: bold,
			tooltip: target,
			onClick: {
				onLinkClick(target);
			}
		);
	}

	local Function of TextView is makeSelectableText(String is text, Float is scale){
		local TextView is tv: TextView(
			text: TextEmitter(initial: text),
			wrap: BoolEmitter(initial: true),
			lineNumbers: BoolEmitter(initial: false),
			monospace: BoolEmitter(initial: false),
			readOnly: BoolEmitter(initial: true),
			showBackground: BoolEmitter(initial: false),
			showGutterBackground: BoolEmitter(initial: false),
			tintColorEmoji: tintColorEmoji,
			defaultContextMenu: true,
			padPt: 1.0,
			lineGapPt: 2.0
		);
		tv:docTextDeltaPt: (scale - 1.0) * 12.0;
		return tv;
	}

	local Function is appendWords(Array of Node is out, String is text, Float is scale, Boolean is bold, Boolean is muted){
		local Array of String is words: text:sSplit(delimiter: ' ');
		local Int is wi: 0;
		while { wi < words:length() } {
			local String is w: words:get(index: wi):trim();
			if { w != '' } then {
				out:add(item: Label(text: w, sizeMultiplier: scale, bold: bold, muted: muted) as Node);
			}
			wi: wi + 1;
		}
	}

	local Function of Node is buildInlineNode(
		String is raw,
		Float is scale,
		Boolean is bold,
		Boolean is muted,
		String is prefixMarker
	){
		if { !hasInlineLinks(raw: raw) } then {
			local TextView is tv: makeSelectableText(text: cleanInline(raw: raw), scale: scale);
			if { prefixMarker == '' } then { return tv as Node; }
			return SectionH(
				children: Array([
					Label(text: prefixMarker, sizeMultiplier: scale, bold: true) as Node,
					tv as Node
				]),
				flexFlags: Array([false, true]),
				gapPt: 6.0
			) as Node;
		}

		local Array of Node is segs: Array();
		local Int is pos: 0;
		local Int is len: raw:runeCount();
		local Int is safety: 0;
		while { pos < len && safety < 64 } {
			local Int is lb: raw:sFind(needle: '[', fromRune: pos);
			if { lb < 0 } then {
				local String is tail: cleanInline(raw: raw:sliceRunes(start: pos, end: len)):trim();
				if { tail != '' } then {
					appendWords(out: segs, text: tail, scale: scale, bold: bold, muted: muted);
				}
				pos: len;
			} else {
				local Int is rb: raw:sFind(needle: '](', fromRune: lb);
				local Int is rp: if({ rb >= 0 }, { raw:sFind(needle: ')', fromRune: rb + 2) }, { -1 });
				if { rb < 0 || rp < 0 } then {
					local String is rest: cleanInline(raw: raw:sliceRunes(start: pos, end: len)):trim();
					if { rest != '' } then {
						appendWords(out: segs, text: rest, scale: scale, bold: bold, muted: muted);
					}
					pos: len;
				} else {
					local String is beforeRaw: raw:sliceRunes(start: pos, end: lb);
					local String is beforeClean: cleanInline(raw: beforeRaw):trim();
					if { beforeClean != '' } then {
						appendWords(out: segs, text: beforeClean, scale: scale, bold: bold, muted: muted);
					}
					local String is linkLbl: cleanInline(raw: raw:sliceRunes(start: lb + 1, end: rb)):trim();
					local String is linkTgt: raw:sliceRunes(start: rb + 2, end: rp):trim();
					if { linkLbl != '' && linkTgt != '' } then {
						if { linkTgt:sStartsWith(prefix: '#@arg:') } then {
							segs:add(item: :makeInlineArgRef(label: linkLbl, target: linkTgt, scale: scale) as Node);
						} else {
							if { linkResolves(target: linkTgt) } then {
								segs:add(item: :makeInlineLink(label: linkLbl, target: linkTgt, scale: scale, bold: bold) as Node);
							} else {
								appendWords(out: segs, text: linkLbl, scale: scale, bold: bold, muted: muted);
							}
						}
					}
					pos: rp + 1;
				}
			}
			safety: safety + 1;
		}

		if { segs:length() == 0 } then {
			return :makeSelectableText(text: :cleanInline(raw: raw), scale: scale) as Node;
		}
		local FlowH is flow: FlowH(children: segs, mainGapPt: 4.0, crossGapPt: 2.0);
		if { prefixMarker == '' } then { return flow as Node; }
		return SectionH(
			children: Array([
				Label(text: prefixMarker, sizeMultiplier: scale, bold: true) as Node,
				flow as Node
			]),
			flexFlags: Array([false, true]),
			gapPt: 6.0
		) as Node;
	}

	local Function of Boolean is isRuleLine(String is trimmed){
		if { trimmed == '---' || trimmed == '***' || trimmed == '___' } then { return true; }
		if { trimmed:runeCount() >= 3 } then {
			if { trimmed:sStartsWith(prefix: '----') || trimmed:sStartsWith(prefix: '****') || trimmed:sStartsWith(prefix: '____') } then {
				return true;
			}
		}
		return false;
	}

	local Function of Int is headingLevel(String is trimmed){
		if { trimmed:sStartsWith(prefix: '#### ') } then { return 4; }
		if { trimmed:sStartsWith(prefix: '### ') } then { return 3; }
		if { trimmed:sStartsWith(prefix: '## ') } then { return 2; }
		if { trimmed:sStartsWith(prefix: '# ') } then { return 1; }
		return 0;
	}

	local Function of Int is orderedListPrefixEnd(String is trimmed){
		local Int is len: trimmed:runeCount();
		if { len < 3 } then { return -1; }
		local Int is i: 0;
		while { i < len && i < 6 } {
			local Int is cp: trimmed:codePointAtRune(runeIndex: i, default: 0);
			if { cp >= 48 && cp <= 57 } then {
				i: i + 1;
			} else {
				if { i > 0 && cp == 46 && (i + 1) < len && trimmed:codePointAtRune(runeIndex: i + 1, default: 0) == 32 } then {
					return i + 2;
				}
				return -1;
			}
		}
		return -1;
	}

	local Function of Boolean is isTableLine(String is trimmed){
		return trimmed:sStartsWith(prefix: '|') && trimmed:runeCount() > 1 && trimmed:sFind(needle: '|', fromRune: 1) > 0;
	}

	local Function of Boolean is isTableSeparator(String is trimmed){
		if { !isTableLine(trimmed: trimmed) } then { return false; }
		return trimmed:sContains(needle: '---');
	}

	local Function of Array of String is parseTableCells(String is trimmed){
		local Array of String is rawParts: trimmed:sSplit(delimiter: '|');
		local Array of String is cells: Array();
		local Int is start: 0;
		local Int is end: rawParts:length();
		if { end > 0 && rawParts:get(index: 0):trim() == '' } then { start: 1; }
		if { end > start && rawParts:get(index: end - 1):trim() == '' } then { end: end - 1; }
		local Int is i: start;
		while { i < end } {
			cells:add(item: rawParts:get(index: i):trim());
			i: i + 1;
		}
		return cells;
	}

	local Function of Boolean is isBlockStart(String is trimmed){
		if { trimmed == '' } then { return true; }
		if { trimmed:sStartsWith(prefix: '```') } then { return true; }
		if { trimmed:sStartsWith(prefix: '<!--') } then { return true; }
		if { headingLevel(trimmed: trimmed) > 0 } then { return true; }
		if { isRuleLine(trimmed: trimmed) } then { return true; }
		if { isTableLine(trimmed: trimmed) } then { return true; }
		if { trimmed:sStartsWith(prefix: '>') } then { return true; }
		if { trimmed:sStartsWith(prefix: '- ') || trimmed:sStartsWith(prefix: '* ') || trimmed:sStartsWith(prefix: '+ ') } then { return true; }
		if { orderedListPrefixEnd(trimmed: trimmed) > 0 } then { return true; }
		return false;
	}

	local Function is addBlock(Node is child){
		contentCol:addChildFlex(child: child, expand: false);
	}

	local Function is addSpacer(Float is heightPt){
		addBlock(child: Padding(top: heightPt, child: Node()));
	}

	local Function is addHeading(Int is level, String is text, Boolean is isFirst){
		if { !isFirst && markdownTheme:headingTopGapPt > 0.0 } then {
			addSpacer(heightPt: markdownTheme:headingTopGapPt);
		}
		local Float is scale: markdownTheme:h4Scale;
		if { level == 1 } then { scale: markdownTheme:h1Scale; }
		if { level == 2 } then { scale: markdownTheme:h2Scale; }
		if { level == 3 } then { scale: markdownTheme:h3Scale; }

		local String is prefix: if({ level == 1 }, { '# ' }, {
			if({ level == 2 }, { '## ' }, {
				if({ level == 3 }, { '### ' }, { '#### ' })
			})
		});
		local String is body: text:sliceRunes(start: prefix:runeCount(), end: text:runeCount()):trim();
		local Node is headingNode: buildInlineNode(
			raw: body,
			scale: scale,
			bold: markdownTheme:headingBold,
			muted: false,
			prefixMarker: ''
		);
		local String is slug: toAnchorSlug(headingText: body);
		if { pendingHeadingIcon != '' } then {
			local String is iconKey: pendingHeadingIcon;
			pendingHeadingIcon: '';
			local String is iconSvg: headingIcons:getString(key: iconKey);
			if { iconSvg != '' } then {
				local Float is iconPt: 14.0 * scale;
				headingNode: Row(
					gapPt: 6.0,
					crossAlign: Align:CENTER,
					flexFlags: Array([false, true]),
					children: Array([
						Icon(svg: iconSvg, sizePt: iconPt, muted: true) as Node,
						headingNode
					])
				) as Node;
			}
		}
		if { slug != '' && !anchorNodes:has(key: slug) } then {
			anchorNodes:set(key: slug, value: headingNode);
		}
		addBlock(child: headingNode);

		if { level <= 2 && markdownTheme:showHeadingRules } then {
			addBlock(child: Line(
				orientation: Line:HORIZONTAL,
				thicknessPt: 1.0,
				color: markdownTheme:ruleColor
			));
		}
	}

	local Function is addCodeBlock(String is lang, String is code){
		local Column is inner: Column(gapPt: 4.0, crossAlign: Align:STRETCH);
		if { lang != '' && markdownTheme:showCodeLanguageHeader } then {
			inner:addChildFlex(child: Label(
				text: lang:toUpper(),
				sizeMultiplier: 0.78,
				bold: true,
				muted: true
			), expand: false);
		}
		local CodeEditorView is editor: CodeEditorView(
			text: TextEmitter(initial: code),
			language: TextEmitter(initial: lang),
			wrap: BoolEmitter(initial: markdownTheme:codeWrap),
			lineNumbers: BoolEmitter(initial: markdownTheme:codeLineNumbers),
			monospace: BoolEmitter(initial: true),
			readOnly: BoolEmitter(initial: true),
			showBackground: BoolEmitter(initial: false),
			showGutterBackground: BoolEmitter(initial: false),
			defaultContextMenu: true,
			padPt: 0.0,
			lineGapPt: markdownTheme:codeLineGapPt
		);
		inner:addChildFlex(child: editor, expand: false);
		if { pendingSigTag != '' } then {
			sigEditorsByTag:set(key: pendingSigTag, value: editor);
			pendingSigTag: '';
		}

		local Panel is card: Panel(
			child: inner,
			paddingPt: markdownTheme:codePadPt
		);
		addBlock(child: card);
	}

	local Function is addTable(Array of Array of String is rows){
		if { rows:length() == 0 } then { return; }
		local Int is colCount: rows:get(index: 0):length();
		if { colCount <= 0 } then { return; }

		local Column is tableCol: Column(gapPt: 5.0, crossAlign: Align:STRETCH);
		local Int is r: 0;
		while { r < rows:length() } {
			local Array of String is rowCells: rows:get(index: r);
			local Array of Node is cellNodes: Array();
			local Array of Boolean is flags: Array();
			local Int is c: 0;
			while { c < colCount } {
				local String is rawCell: if({ c < rowCells:length() }, { rowCells:get(index: c) }, { '' });
				cellNodes:add(item: buildInlineNode(
					raw: rawCell,
					scale: markdownTheme:bodyScale,
					bold: (r == 0),
					muted: false,
					prefixMarker: ''
				));
				flags:add(item: true);
				c: c + 1;
			}

			local SectionH is rowNode: SectionH(
				children: cellNodes,
				flexFlags: flags,
				gapPt: 10.0
			);
			tableCol:addChildFlex(child: rowNode, expand: false);
			if { r + 1 < rows:length() } then {
				tableCol:addChildFlex(child: Line(
					orientation: Line:HORIZONTAL,
					thicknessPt: if({ r == 0 }, { 1.5 }, { 1.0 }),
					color: markdownTheme:ruleColor
				), expand: false);
			}
			r: r + 1;
		}

		addBlock(child: Panel(child: tableCol, paddingPt: 8.0));
	}

	local Function is addQuote(String is text){
		local Line is bar: Line(
			orientation: Line:VERTICAL,
			lengthPt: 18.0,
			thicknessPt: 3.0,
			color: markdownTheme:quoteBarColor
		);
		local Node is bodyNode: buildInlineNode(
			raw: text,
			scale: markdownTheme:bodyScale,
			bold: false,
			muted: true,
			prefixMarker: ''
		);
		local SectionH is row: SectionH(
			children: Array([bar as Node, bodyNode]),
			flexFlags: Array([false, true]),
			gapPt: markdownTheme:quoteIndentPt
		);
		addBlock(child: row);
	}

	local Function of Int is listNestLevel(String is rawLine){
		local Int is spaces: 0;
		local Int is i: 0;
		local Int is len: rawLine:runeCount();
		while { i < len } {
			local Int is cp: rawLine:codePointAtRune(runeIndex: i, default: 0);
			if { cp == 32 } then {
				spaces: spaces + 1;
				i: i + 1;
			} else {
				if { cp == 9 } then {
					spaces: spaces + 2;
					i: i + 1;
				} else {
					return spaces / 2;
				}
			}
		}
		return spaces / 2;
	}

	local Function is addListItem(String is marker, String is text, Int is nestLevel){
		local String is effMarker: marker;
		if { marker == '•' } then {
			if { nestLevel == 1 } then { effMarker: '◦'; }
			if { nestLevel >= 2 } then { effMarker: '▪'; }
		}
		local Node is itemNode: buildInlineNode(
			raw: text,
			scale: markdownTheme:bodyScale,
			bold: false,
			muted: false,
			prefixMarker: effMarker
		);
		itemNode:setPaddingPt(left: markdownTheme:listIndentPt * ((nestLevel + 1) as Float));
		addBlock(child: itemNode);
	}

	local Function of String is headingPrefix(Int is hl){
		if { hl == 1 } then { return '# '; }
		if { hl == 2 } then { return '## '; }
		if { hl == 3 } then { return '### '; }
		return '#### ';
	}

	local Function is preScanAnchors(Array of String is lines){
		knownAnchors:clear();
		local Boolean is inFence: false;
		local Int is i: 0;
		while { i < lines:length() } {
			local String is t: lines:get(index: i):trim();
			if { t:sStartsWith(prefix: '```') } then {
				inFence: !inFence;
			} else { if { !inFence } then {
				local Int is hl: headingLevel(trimmed: t);
				if { hl > 0 } then {
					local String is prefix: headingPrefix(hl: hl);
					local String is body: t:sliceRunes(start: prefix:runeCount(), end: t:runeCount()):trim();
					local String is slug: toAnchorSlug(headingText: body);
					if { slug != '' } then { knownAnchors:set(key: slug, value: true); }
				}
			} }
			i: i + 1;
		}
	}

	local Function of Int is rebuildSpecialBlock(Array of String is lines, Int is startI, Int is n, String is trimmed, String is lf, Boolean is isFirstBlock){
		local Int is i: startI;
		if { trimmed:sStartsWith(prefix: '<!--') } then {
			if { trimmed:sStartsWith(prefix: '<!-- @sig ') && trimmed:sContains(needle: '-->') } then {
				local Int is endC: trimmed:sFind(needle: '-->');
				pendingSigTag: trimmed:sliceRunes(start: 10, end: endC):trim();
			}
			if { trimmed:sStartsWith(prefix: '<!-- @icon ') && trimmed:sContains(needle: '-->') } then {
				local Int is endI: trimmed:sFind(needle: '-->');
				pendingHeadingIcon: trimmed:sliceRunes(start: 11, end: endI):trim();
			}
			while { i < n && !lines:get(index: i):sContains(needle: '-->') } { i: i + 1; }
			return i + 1;
		}
		local String is lang: trimmed:sliceRunes(start: 3, end: trimmed:runeCount()):trim();
		local String is code: '';
		i: i + 1;
		while { i < n && !lines:get(index: i):trim():sStartsWith(prefix: '```') } {
			code: if({ code == '' }, { lines:get(index: i) }, { code . lf . lines:get(index: i) });
			i: i + 1;
		}
		if { i < n } then { i: i + 1; }
		addCodeBlock(lang: lang, code: code);
		return i;
	}

	## Executes rebuild.
	Function is rebuild(){
		contentCol:clearChildren();
		anchorNodes:clear();
		knownAnchors:clear();
		sigEditorsByTag:clear();
		pendingSigTag: '';
		pendingHeadingIcon: '';
		local String is lf: String:fromCodePoint(code: 10);
		local String is crlf: String:fromCodePoint(code: 13) . lf;
		local String is src: markdown:current():sReplaceAll(search: crlf, replacement: lf);
		if { src:trim() == '' } then {
			markLayoutDirty();
			return;
		}

		local Array of String is lines: src:sSplit(delimiter: lf);
		preScanAnchors(lines: lines);
		local Int is n: lines:length();
		local Int is i: 0;
		local Boolean is isFirstBlock: true;

		while { i < n } {
			local String is line: lines:get(index: i);
			local String is trimmed: line:trim();

			if { trimmed:sStartsWith(prefix: '<!--') || trimmed:sStartsWith(prefix: '```') } then {
				local Boolean is wasFence: trimmed:sStartsWith(prefix: '```');
				i: rebuildSpecialBlock(lines: lines, startI: i, n: n, trimmed: trimmed, lf: lf, isFirstBlock: isFirstBlock);
				if { wasFence } then { isFirstBlock: false; }
			} else {
					local Int is hLevel: headingLevel(trimmed: trimmed);
					if { hLevel > 0 } then {
						addHeading(level: hLevel, text: trimmed, isFirst: isFirstBlock);
						isFirstBlock: false;
						i: i + 1;
					} else { if { isRuleLine(trimmed: trimmed) } then {
						addBlock(child: Line(orientation: Line:HORIZONTAL, thicknessPt: 1.0, color: markdownTheme:ruleColor));
						isFirstBlock: false;
						i: i + 1;
					} else { if { isTableLine(trimmed: trimmed) } then {
						i: parseAndAddTable(lines: lines, startI: i, n: n);
						isFirstBlock: false;
					} else { if { trimmed:sStartsWith(prefix: '>') } then {
						i: parseAndAddQuote(lines: lines, startI: i, n: n);
						isFirstBlock: false;
					} else { if { trimmed:sStartsWith(prefix: '- ') || trimmed:sStartsWith(prefix: '* ') || trimmed:sStartsWith(prefix: '+ ') } then {
						local String is itemText: trimmed:sliceRunes(start: 2, end: trimmed:runeCount()):trim();
						addListItem(marker: '•', text: itemText, nestLevel: listNestLevel(rawLine: line));
						isFirstBlock: false;
						i: i + 1;
					} else {
						local Int is ordEnd: orderedListPrefixEnd(trimmed: trimmed);
						if { ordEnd > 0 } then {
							local String is marker: trimmed:sliceRunes(start: 0, end: ordEnd - 1);
							local String is itemText: trimmed:sliceRunes(start: ordEnd, end: trimmed:runeCount()):trim();
							addListItem(marker: marker, text: itemText, nestLevel: listNestLevel(rawLine: line));
							isFirstBlock: false;
							i: i + 1;
						} else {
							i: parseAndAddParagraph(lines: lines, startI: i, n: n, trimmed: trimmed);
							isFirstBlock: false;
						}
					} } } } }
			}
		}

		markLayoutDirty();
	}

	local Function of Int is parseAndAddTable(Array of String is lines, Int is startI, Int is n){
		local Int is i: startI;
		local Array of Array of String is rows: Array();
		while { i < n && isTableLine(trimmed: lines:get(index: i):trim()) } {
			local String is tLine: lines:get(index: i):trim();
			if { !isTableSeparator(trimmed: tLine) } then { rows:add(item: parseTableCells(trimmed: tLine)); }
			i: i + 1;
		}
		addTable(rows: rows);
		return i;
	}

	local Function of Int is parseAndAddQuote(Array of String is lines, Int is startI, Int is n){
		local Int is i: startI;
		local String is qText: '';
		while { i < n && lines:get(index: i):trim():sStartsWith(prefix: '>') } {
			local String is qt: lines:get(index: i):trim();
			local String is piece: qt:sliceRunes(start: 1, end: qt:runeCount()):trim();
			if { piece != '' } then {
				qText: if({ qText == '' }, { piece }, { qText . ' ' . piece });
			}
			i: i + 1;
		}
		addQuote(text: qText);
		return i;
	}

	local Function of Int is parseAndAddParagraph(Array of String is lines, Int is startI, Int is n, String is trimmed){
		local Int is i: startI + 1;
		local Array of String is paraParts: Array();
		paraParts:add(item: trimmed);
		while { i < n && !isBlockStart(trimmed: lines:get(index: i):trim()) } {
			paraParts:add(item: lines:get(index: i):trim());
			i: i + 1;
		}
		local String is para: paraParts:join(separator: ' ');
		addBlock(child: buildInlineNode(
			raw: para,
			scale: markdownTheme:bodyScale,
			bold: false,
			muted: false,
			prefixMarker: ''
		));
		return i;
	}
}
