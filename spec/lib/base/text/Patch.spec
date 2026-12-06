#! Package base:text
#! Standard unified diff (patch) generator, parser, and applier.

## Represents a unified diff patch for a single file and provides static
## helpers to diff two strings, parse unified patches, and apply them.
##
## ```spec
## local Patch is p: Patch:diff(
## 	oldPath: 'a/Foo.spec',
## 	newPath: 'b/Foo.spec',
## 	original: "one\ntwo\nthree\n",
## 	updated: "one\nTWO\nthree\n"
## );
## local String is unified: p:toUnifiedString();
## ```
Class is Patch{
	replace [String] is namespace: ['base', 'text'];

	merge [[String]] is using: [
		['base', 'text', PatchHunk],
		['base', 'core', Result],
		['base', 'core', SpecError],
		['base', 'struct', Array],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	## Original file path (typically prefixed with `a/`).
	String is oldPath: 'a/file';

	## Updated file path (typically prefixed with `b/`).
	String is newPath: 'b/file';

	## Contiguous unified diff hunks.
	[PatchHunk] is hunks: [];

	## Returns `true` when this patch contains no hunks.
	Function of Boolean is isEmpty(){
		return hunks:length() == 0;
	}

	## Formats this patch in standard unified diff format (`git apply` compatible).
	Function of String is toUnifiedString(){
		if({ hunks:length() == 0 }, { return ''; });
		local String is out: "--- {{oldPath}}\n+++ {{newPath}}";
		times(count: hunks:length(), worker: local Function(Int is i){
			out: out . "\n" . hunks:get(index: i):toString();
		});
		return out . "\n";
	}

	## Formats this patch with ANSI colors for interactive terminal preview.
	Function of String is toColoredString(){
		if({ hunks:length() == 0 }, { return ''; });
		local String is bold: Ansi:bold();
		local String is reset: Ansi:reset();
		local String is cyan: Ansi:color256(code: 45, text: '');
		local String is red: Ansi:color256(code: 203, text: '');
		local String is green: Ansi:color256(code: 114, text: '');
		local String is dim: Ansi:color256(code: 245, text: '');
		local String is out: "{{bold}}--- {{oldPath}}{{reset}}\n{{bold}}+++ {{newPath}}{{reset}}";
		times(count: hunks:length(), worker: local Function(Int is hi){
			local PatchHunk is h: hunks:get(index: hi);
			out: out . "\n" . Ansi:color256(code: 45, text: "@@ -{{h:oldStart}},{{h:oldCount}} +{{h:newStart}},{{h:newCount}} @@");
			times(count: h:lines:length(), worker: local Function(Int is li){
				local String is ln: h:lines:get(index: li);
				local String is prefix: ln:charAt(index: 0, default: ' ');
				match(on: prefix, when: [
					'-': { out: out . "\n" . Ansi:color256(code: 203, text: ln); },
					'+': { out: out . "\n" . Ansi:color256(code: 114, text: ln); },
					else: { out: out . "\n" . Ansi:color256(code: 245, text: ln); }
				]);
			});
		});
		return out . "\n";
	}

	## Computes a unified diff [Patch] between [original] and [updated].
	Function of Patch is diff(String is oldPath, String is newPath, String is original, String is updated, Int is contextLines: 3){
		if({ original == updated }, {
			return Patch(oldPath: oldPath, newPath: newPath, hunks: []);
		});

		local [String] is aLines: :splitLines(text: original);
		local [String] is bLines: :splitLines(text: updated);
		local Int is aLen: aLines:length();
		local Int is bLen: bLines:length();

		# Trim common prefix and suffix to keep DP small on large files
		local Int is prefixLen: 0;
		while({ prefixLen < aLen && prefixLen < bLen && aLines:get(index: prefixLen) == bLines:get(index: prefixLen) }, {
			prefixLen++;
		});

		local Int is suffixLen: 0;
		while({
			suffixLen < (aLen - prefixLen) &&
			suffixLen < (bLen - prefixLen) &&
			aLines:get(index: aLen - 1 - suffixLen) == bLines:get(index: bLen - 1 - suffixLen)
		}, {
			suffixLen++;
		});

		# Build full edit operations: [kind, text, oldIdx, newIdx] stored as parallel arrays
		local [String] is opKind: [];
		local [String] is opText: [];
		local [Int] is opOldIdx: [];
		local [Int] is opNewIdx: [];

		times(count: prefixLen, worker: local Function(Int is pi){
			opKind:push(item: ' ');
			opText:push(item: aLines:get(index: pi));
			opOldIdx:push(item: pi);
			opNewIdx:push(item: pi);
		});

		local Int is midA: aLen - prefixLen - suffixLen;
		local Int is midB: bLen - prefixLen - suffixLen;
		:appendMiddleOps(
			aLines: aLines,
			bLines: bLines,
			aStart: prefixLen,
			bStart: prefixLen,
			midA: midA,
			midB: midB,
			opKind: opKind,
			opText: opText,
			opOldIdx: opOldIdx,
			opNewIdx: opNewIdx
		);

		times(count: suffixLen, worker: local Function(Int is si){
			local Int is ai: aLen - suffixLen + si;
			local Int is bi: bLen - suffixLen + si;
			opKind:push(item: ' ');
			opText:push(item: aLines:get(index: ai));
			opOldIdx:push(item: ai);
			opNewIdx:push(item: bi);
		});

		local [PatchHunk] is outHunks: :groupHunks(
			opKind: opKind,
			opText: opText,
			opOldIdx: opOldIdx,
			opNewIdx: opNewIdx,
			contextLines: contextLines
		);
		return Patch(oldPath: oldPath, newPath: newPath, hunks: outHunks);
	}

	local Function of [String] is splitLines(String is text){
		if({ text == '' }, { return []; });
		local Array of String is raw: text:split(delimiter: "\n");
		local [String] is out: [];
		local Int is limit: raw:length();
		if({ limit > 0 && raw:get(index: limit - 1) == '' && text:endsWith(suffix: "\n") }, {
			limit--;
		});
		times(count: limit, worker: local Function(Int is i){
			out:push(item: raw:get(index: i));
		});
		return out;
	}

	local Function is appendMiddleOps(
		[String] is aLines,
		[String] is bLines,
		Int is aStart,
		Int is bStart,
		Int is midA,
		Int is midB,
		[String] is opKind,
		[String] is opText,
		[Int] is opOldIdx,
		[Int] is opNewIdx
	){
		if({ midA == 0 && midB == 0 }, { return; });
		if({ midA == 0 }, {
			times(count: midB, worker: local Function(Int is j){
				opKind:push(item: '+');
				opText:push(item: bLines:get(index: bStart + j));
				opOldIdx:push(item: aStart);
				opNewIdx:push(item: bStart + j);
			});
			return;
		});
		if({ midB == 0 }, {
			times(count: midA, worker: local Function(Int is i){
				opKind:push(item: '-');
				opText:push(item: aLines:get(index: aStart + i));
				opOldIdx:push(item: aStart + i);
				opNewIdx:push(item: bStart);
			});
			return;
		});

		# Standard LCS DP table over the trimmed middle slice (rows = midA+1, cols = midB+1)
		local Int is cols: midB + 1;
		local [Int] is dp: [];
		times(count: (midA + 1) * cols, worker: local Function(Int is _k){
			dp:push(item: 0);
		});

		local Int is i: midA - 1;
		while({ i >= 0 }, {
			local Int is j: midB - 1;
			while({ j >= 0 }, {
				local Int is idx: i * cols + j;
				if({ aLines:get(index: aStart + i) == bLines:get(index: bStart + j) }, {
					dp:set(index: idx, item: dp:get(index: (i + 1) * cols + (j + 1)) + 1);
				}, {
					local Int is down: dp:get(index: (i + 1) * cols + j);
					local Int is right: dp:get(index: i * cols + (j + 1));
					dp:set(index: idx, item: if({ down >= right }, { down }, { right }));
				});
				j--;
			});
			i--;
		});

		local Int is ai: 0;
		local Int is bi: 0;
		while({ ai < midA && bi < midB }, {
			if({ aLines:get(index: aStart + ai) == bLines:get(index: bStart + bi) }, {
				opKind:push(item: ' ');
				opText:push(item: aLines:get(index: aStart + ai));
				opOldIdx:push(item: aStart + ai);
				opNewIdx:push(item: bStart + bi);
				ai++;
				bi++;
			}, {
				local Int is down: dp:get(index: (ai + 1) * cols + bi);
				local Int is right: dp:get(index: ai * cols + (bi + 1));
				if({ down >= right }, {
					opKind:push(item: '-');
					opText:push(item: aLines:get(index: aStart + ai));
					opOldIdx:push(item: aStart + ai);
					opNewIdx:push(item: bStart + bi);
					ai++;
				}, {
					opKind:push(item: '+');
					opText:push(item: bLines:get(index: bStart + bi));
					opOldIdx:push(item: aStart + ai);
					opNewIdx:push(item: bStart + bi);
					bi++;
				});
			});
		});
		while({ ai < midA }, {
			opKind:push(item: '-');
			opText:push(item: aLines:get(index: aStart + ai));
			opOldIdx:push(item: aStart + ai);
			opNewIdx:push(item: bStart + bi);
			ai++;
		});
		while({ bi < midB }, {
			opKind:push(item: '+');
			opText:push(item: bLines:get(index: bStart + bi));
			opOldIdx:push(item: aStart + ai);
			opNewIdx:push(item: bStart + bi);
			bi++;
		});
	}

	local Function of [PatchHunk] is groupHunks(
		[String] is opKind,
		[String] is opText,
		[Int] is opOldIdx,
		[Int] is opNewIdx,
		Int is contextLines
	){
		local [PatchHunk] is result: [];
		local Int is n: opKind:length();
		local Int is ctx: if({ contextLines < 0 }, { 0 }, { contextLines });
		local Int is pos: 0;

		while({ pos < n }, {
			# Find next non-context operation
			while({ pos < n && opKind:get(index: pos) == ' ' }, {
				pos++;
			});
			if({ pos < n }, {
				local Int is hunkStart: if({ pos - ctx > 0 }, { pos - ctx }, { 0 });
				local Int is lastChange: pos;
				local Int is scan: pos + 1;
				local Boolean is scanning: true;
				while({ scanning && scan < n }, {
					if({ opKind:get(index: scan) != ' ' }, {
						lastChange: scan;
						scan++;
					}, {
						if({ scan - lastChange <= ctx * 2 }, {
							scan++;
						}, {
							scanning: false;
						});
					});
				});
				local Int is hunkEnd: if({ lastChange + ctx < n - 1 }, { lastChange + ctx }, { n - 1 });

				local [String] is hLines: [];
				local Int is oldCount: 0;
				local Int is newCount: 0;
				local Int is k: hunkStart;
				while({ k <= hunkEnd }, {
					local String is kind: opKind:get(index: k);
					local String is txt: opText:get(index: k);
					hLines:push(item: kind . txt);
					if({ kind == ' ' || kind == '-' }, { oldCount++; });
					if({ kind == ' ' || kind == '+' }, { newCount++; });
					k++;
				});

				local Int is oldStart: opOldIdx:get(index: hunkStart) + 1;
				local Int is newStart: opNewIdx:get(index: hunkStart) + 1;
				if({ oldCount == 0 }, { oldStart: opOldIdx:get(index: hunkStart); });
				if({ newCount == 0 }, { newStart: opNewIdx:get(index: hunkStart); });

				result:push(item: PatchHunk(
					oldStart: oldStart,
					oldCount: oldCount,
					newStart: newStart,
					newCount: newCount,
					lines: hLines
				));
				pos: hunkEnd + 1;
			});
		});
		return result;
	}

	## Parses unified diff text (one or more files) into a list of [Patch] objects.
	Function of Result of [Patch] to String is parse(String is patchText){
		local [Patch] is patches: [];
		local Array of String is lines: patchText:split(delimiter: "\n");
		local Int is n: lines:length();
		local Int is i: 0;

		while({ i < n }, {
			local String is ln: lines:get(index: i);
			if({ ln:startsWith(prefix: '--- ') }, {
				local String is oldP: ln:substring(start: 4, end: ln:length()):trim();
				if({ i + 1 >= n || !lines:get(index: i + 1):startsWith(prefix: '+++ ') }, {
					return Result:Err(error: SpecError(
						kind: 'patch-parse',
						description: "Expected '+++' header after '---' at line {{i + 1}}."
					));
				});
				local String is newLine: lines:get(index: i + 1);
				local String is newP: newLine:substring(start: 4, end: newLine:length()):trim();
				i: i + 2;

				local [PatchHunk] is fileHunks: [];
				while({ i < n && lines:get(index: i):startsWith(prefix: '@@ ') }, {
					local String is hdr: lines:get(index: i);
					local PatchHunk is hunk: :parseHunkHeader(header: hdr);
					if({ hunk:oldStart < 0 }, {
						return Result:Err(error: SpecError(
							kind: 'patch-parse',
							description: "Invalid hunk header at line {{i + 1}}: {{hdr}}"
						));
					});
					i++;
					local Boolean is readingHunk: true;
					while({ readingHunk && i < n }, {
						local String is bodyLine: lines:get(index: i);
						if({ bodyLine:startsWith(prefix: '@@ ') || bodyLine:startsWith(prefix: '--- ') || bodyLine:startsWith(prefix: 'diff ') }, {
							readingHunk: false;
						}, {
							if({ bodyLine == "\\ No newline at end of file" }, {
								i++;
							}, {
								local String is ch: bodyLine:charAt(index: 0, default: '');
								if({ ch == ' ' || ch == '-' || ch == '+' }, {
									hunk:lines:push(item: bodyLine);
									i++;
								}, {
									if({ bodyLine == '' && i == n - 1 }, {
										i++;
									}, {
										readingHunk: false;
									});
								});
							});
						});
					});
					fileHunks:push(item: hunk);
				});
				patches:push(item: Patch(oldPath: oldP, newPath: newP, hunks: fileHunks));
			}, {
				i++;
			});
		});

		return Result:Ok(value: patches);
	}

	local Function of PatchHunk is parseHunkHeader(String is header){
		# Expect: @@ -oldStart[,oldCount] +newStart[,newCount] @@
		local Int is minusIdx: header:indexOf(search: '-', default: -1);
		local Int is plusIdx: header:indexOf(search: '+', default: -1);
		local Int is endAt: header:indexOf(search: ' @@', default: -1);
		if({ minusIdx < 0 || plusIdx < minusIdx || endAt < plusIdx }, {
			return PatchHunk(oldStart: -1);
		});
		local String is oldSpec: header:substring(start: minusIdx + 1, end: plusIdx):trim();
		local String is newSpec: header:substring(start: plusIdx + 1, end: endAt):trim();
		local [Int] is oldPair: :parseRangeSpec(spec: oldSpec);
		local [Int] is newPair: :parseRangeSpec(spec: newSpec);
		return PatchHunk(
			oldStart: oldPair:get(index: 0),
			oldCount: oldPair:get(index: 1),
			newStart: newPair:get(index: 0),
			newCount: newPair:get(index: 1),
			lines: []
		);
	}

	local Function of [Int] is parseRangeSpec(String is spec){
		local Int is comma: spec:indexOf(search: ',', default: -1);
		if({ comma < 0 }, {
			return [(spec as Int), 1];
		});
		local String is sPart: spec:substring(start: 0, end: comma):trim();
		local String is cPart: spec:substring(start: comma + 1, end: spec:length()):trim();
		return [(sPart as Int), (cPart as Int)];
	}

	## Applies all hunks of this [Patch] to [original] and returns the updated text.
	Function of Result of String to String is applyTo(String is original){
		if({ hunks:length() == 0 }, {
			return Result:Ok(value: original);
		});
		local Boolean is hadTrailingNl: original:endsWith(suffix: "\n");
		local [String] is src: :splitLines(text: original);
		local [String] is out: [];
		local Int is cursor: 0;

		local Int is hi: 0;
		while({ hi < hunks:length() }, {
			local PatchHunk is h: hunks:get(index: hi);
			local Int is targetIdx: if({ h:oldCount == 0 }, { h:oldStart }, { h:oldStart - 1 });
			if({ targetIdx < cursor || targetIdx > src:length() }, {
				return Result:Err(error: SpecError(
					kind: 'patch-mismatch',
					description: "Hunk {{hi + 1}} target line {{h:oldStart}} out of range."
				));
			});
			while({ cursor < targetIdx }, {
				out:push(item: src:get(index: cursor));
				cursor++;
			});

			local Int is li: 0;
			while({ li < h:lines:length() }, {
				local String is hLine: h:lines:get(index: li);
				local String is kind: hLine:charAt(index: 0, default: ' ');
				local String is body: if({ hLine:length() > 1 }, { hLine:substring(start: 1, end: hLine:length()) }, { '' });
				if({ kind == ' ' || kind == '-' }, {
					if({ cursor >= src:length() || src:get(index: cursor) != body }, {
						return Result:Err(error: SpecError(
							kind: 'patch-mismatch',
							description: "Hunk {{hi + 1}} context mismatch at line {{cursor + 1}}."
						));
					});
					if({ kind == ' ' }, {
						out:push(item: src:get(index: cursor));
					});
					cursor++;
				}, {
					if({ kind == '+' }, {
						out:push(item: body);
					});
				});
				li++;
			});
			hi++;
		});

		while({ cursor < src:length() }, {
			out:push(item: src:get(index: cursor));
			cursor++;
		});

		local String is joined: '';
		times(count: out:length(), worker: local Function(Int is oi){
			if({ oi > 0 }, { joined: joined . "\n"; });
			joined: joined . out:get(index: oi);
		});
		if({ hadTrailingNl && out:length() > 0 }, {
			joined: joined . "\n";
		});
		return Result:Ok(value: joined);
	}
}
