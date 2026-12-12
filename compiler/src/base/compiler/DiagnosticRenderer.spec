#! Package base:compiler
#! Standard renderer for compiler diagnostics across all compilation phases.

## Formats compiler diagnostics with stable [ErrorCode] headers, `From:` location lines,
## source-context snippets with caret underlines, `╠`/`╚` trace spines, and `Note:` hints.
Class is DiagnosticRenderer{
	replace [String] is namespace: ['base', 'compiler'];

	merge [[String]] is using: [
		['base', 'compiler', ErrorCode],
		['base', 'sys', [SourceLocation, StackFrame]],
		['base', 'sys', [as Ansi(), as File()]],
		['base', 'struct', Array]
	];

	## Enables ANSI terminal colors when true.
	Boolean is color: false;

	local Function of String is style(Int is fgCode, String is text, Boolean is isBold: false){
		if { !color || text == '' } then { return text; }
		local String is prefix: if({ isBold }, { Ansi:bold() }, { '' });
		return prefix . Ansi:fg256(code: fgCode) . text . Ansi:reset();
	}

	local Function of String is repeatStr(String is s, Int is count){
		if { count <= 0 } then { return ''; }
		local Array of String is parts: Array();
		repeat count {
			parts:add(item: s);
		}
		return parts:join(separator: '');
	}

	local Function of String is padLeft(String is text, Int is width){
		local Int is need: width - text:length();
		if { need <= 0 } then { return text; }
		return repeatStr(s: ' ', count: need) . text;
	}

	local Function of String is formatLocBracket(Int is line, Int is col){
		if { line <= 0 } then { return ''; }
		if { col > 0 } then { return "[{{line}}:{{col}}]"; }
		return "[{{line}}]";
	}

	local Function of Int is visualColOffset(String is rawLine, Int is oneBasedCol){
		if { oneBasedCol <= 1 } then { return 0; }
		local Int is limit: oneBasedCol - 1;
		if { limit > rawLine:length() } then { limit: rawLine:length(); }
		local Int is vis: 0;
		local Int is i: 0;
		while { i < limit } {
			if { rawLine:substring(start: i, end: i + 1) == "\t" } then {
				vis: vis + 2;
			} else {
				vis: vis + 1;
			}
			i++;
		}
		return vis;
	}

	local Function is appendSourceContext(Array of String is out, SourceLocation is loc){
		local String is filePath: loc:getFile();
		local Int is line: loc:getLine();
		if { filePath == '' || line <= 0 || !File:fileExists(path: filePath) } then { return; }
		local String is content: File:fileRead(path: filePath, default: '');
		if { content == '' } then { return; }

		local Array of String is lines: content:split(delimiter: "\n");
		if { line > lines:length() } then { return; }

		local Int is startLine: if({ line > 1 }, { line - 1 }, { 1 });
		local Int is endLine: if({ line < lines:length() }, { line + 1 }, { lines:length() });
		local Int is numWidth: "{{endLine}}":length();
		local String is blankNum: repeatStr(s: ' ', count: numWidth);

		local Int is ln: startLine;
		while { ln <= endLine } {
			local String is raw: lines:get(index: ln - 1, default: '');
			local String is expanded: raw:replaceAll(search: "\t", replacement: '  ');
			local String is numStr: padLeft(text: "{{ln}}", width: numWidth);
			if { ln == line } then {
				local String is gutter: style(fgCode: 196, text: '>', isBold: true);
				out:add(item: "  {{gutter}} {{style(fgCode: 245, text: numStr)}} {{style(fgCode: 240, text: '|')}} {{expanded}}");
				local Int is col: loc:getCol();
				if { col > 0 } then {
					local Int is visOffset: visualColOffset(rawLine: raw, oneBasedCol: col);
					local Int is spanLen: if({ loc:getLength() > 0 }, { loc:getLength() }, { 1 });
					if { spanLen > 80 } then { spanLen: 80; }
					local String is carets: repeatStr(s: '^', count: spanLen);
					local String is pad: repeatStr(s: ' ', count: visOffset);
					out:add(item: "    {{blankNum}} {{style(fgCode: 240, text: '|')}} {{pad}}{{style(fgCode: 196, text: carets, isBold: true)}}");
				}
			} else {
				out:add(item: "    {{style(fgCode: 244, text: numStr)}} {{style(fgCode: 240, text: '|')}} {{style(fgCode: 245, text: expanded)}}");
			}
			ln++;
		}
	}

	local Function of String is formatFrameSymbol(StackFrame is f){
		local String is cn: f:getClassName();
		local String is mn: f:getMethodName();
		if { cn != '' && mn != '' } then { return "`{{cn}}:{{mn}}()`"; }
		if { cn != '' } then { return "`{{cn}}`"; }
		if { mn != '' } then { return "`{{mn}}()`"; }
		return '';
	}

	## Renders a complete diagnostic block with header, `From:`, source context, `Trace:`, and `Note:`.
	Function of String is render(
		ErrorCode is code,
		String is message,
		SourceLocation is location,
		Array of StackFrame is trace,
		String is note: '',
		String is className: '',
		String is methodName: ''
	){
		local Array of String is out: Array();
		local String is tag: "[{{code:kindLabel()}} {{code:value()}}]";
		out:add(item: "{{style(fgCode: 196, text: tag, isBold: true)}} {{message}}");

		local String is filePath: location:getFile();
		local String is locBracket: formatLocBracket(line: location:getLine(), col: location:getCol());
		local String is symCtx: '';
		if { className != '' && methodName != '' } then {
			symCtx: " in `{{className}}:{{methodName}}()`";
		} else if { className != '' } then {
			symCtx: " in `{{className}}`";
		} else if { methodName != '' } then {
			symCtx: " in `{{methodName}}()`";
		}

		if { filePath != '' || locBracket != '' || symCtx != '' } then {
			local String is locPart: if({ filePath != '' && locBracket != '' }, { "{{filePath}} {{locBracket}}" }, {
				if({ filePath != '' }, { filePath }, { locBracket })
			});
			out:add(item: "  {{style(fgCode: 244, text: 'From:')}} {{style(fgCode: 117, text: locPart)}}{{symCtx}}");
		}

		appendSourceContext(out: out, loc: location);

		if { trace:length() > 0 } then {
			out:add(item: "  {{style(fgCode: 244, text: 'Trace:')}}");
			times trace:length() { (Int is ti)
				local StackFrame is f: trace:get(index: ti);
				local String is spine: if({ ti + 1 < trace:length() }, { '  ╠ ' }, { '  ╚ ' });
				local SourceLocation is fl: f:getLocation();
				local String is fLoc: formatLocBracket(line: fl:getLine(), col: fl:getCol());
				local String is fSym: formatFrameSymbol(f: f);
				local String is fFile: fl:getFile();
				local Array of String is segs: Array();
				if { fLoc != '' } then { segs:add(item: fLoc); }
				if { fSym != '' } then { segs:add(item: fSym); }
				if { fFile != '' } then { segs:add(item: "in `{{fFile}}`"); }
				out:add(item: "  {{style(fgCode: 240, text: spine)}}{{segs:join(separator: ' ')}}");
			}
		}

		if { note != '' } then {
			out:add(item: "  {{style(fgCode: 221, text: 'Note:', isBold: true)}} {{note}}");
		}

		return out:join(separator: String:newline());
	}
}
