#! Package base:tooling:lint
#! Applies non-overlapping [LintFix] instances and produces a unified [Patch].

## Merges fixes from one or more lint rules without overlapping conflicts and
## builds a standard unified [Patch] for preview, `.patch` export, or saving.
Class is FixApplier{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	replace [[String]] is using: [
		['base', 'core', Result],
		['base', 'text', [TextEdit, Patch]],
		['base', 'tooling', 'lint', [LintFix, LintFixFileResult]],
		['base', 'struct', Array],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	## Applies [fixes] to [source], skipping any fix whose edits overlap an
	## already-accepted edit, and returns a [LintFixFileResult] with a unified [Patch].
	Function of LintFixFileResult is applyFixes(String is path, String is source, [LintFix] is fixes){
		local [TextEdit] is acceptedEdits: [];
		local [LintFix] is applied: [];
		local [LintFix] is skipped: [];

		times(count: fixes:length(), worker: local Function(Int is fi){
			local LintFix is fix: fixes:get(index: fi);
			if({ fix:edits:length() == 0 }, { return; });
			if({ :canAccept(existing: acceptedEdits, candidate: fix:edits) }, {
				times(count: fix:edits:length(), worker: local Function(Int is ei){
					acceptedEdits:push(item: fix:edits:get(index: ei));
				});
				applied:push(item: fix);
			}, {
				skipped:push(item: fix);
			});
		});

		local String is updated: source;
		if({ acceptedEdits:length() > 0 }, {
			match(on: TextEdit():applyAll(source: source, edits: acceptedEdits), when: [
				Result:Ok: local Function(String is nextText){
					updated: nextText;
				},
				Result:Err: local Function(Any is _err){
					# Fallback: keep original if an unexpected bounds error occurs
					applied: [];
				}
			]);
		});

		local Patch is patch: Patch():diff(
			oldPath: "a/{{path}}",
			newPath: "b/{{path}}",
			original: source,
			updated: updated
		);

		return LintFixFileResult(
			path: path,
			originalSource: source,
			updatedSource: updated,
			patch: patch,
			appliedFixes: applied,
			skippedFixes: skipped
		);
	}

	local Function of Boolean is canAccept([TextEdit] is existing, [TextEdit] is candidate){
		# Check candidate edits against each other first
		local Int is cn: candidate:length();
		local Int is i: 0;
		while({ i < cn }, {
			local TextEdit is a: candidate:get(index: i);
			local Int is j: i + 1;
			while({ j < cn }, {
				local TextEdit is b: candidate:get(index: j);
				if({ :spansOverlap(a: a, b: b) }, { return false; });
				j++;
			});
			local Int is k: 0;
			while({ k < existing:length() }, {
				if({ :spansOverlap(a: a, b: existing:get(index: k)) }, { return false; });
				k++;
			});
			i++;
		});
		return true;
	}

	local Function of Boolean is spansOverlap(TextEdit is a, TextEdit is b){
		local TextEdit is util: TextEdit();
		if({ util:compare(a: a, b: b) <= 0 }, {
			return util:overlaps(a: a, b: b);
		});
		return util:overlaps(a: b, b: a);
	}
}
