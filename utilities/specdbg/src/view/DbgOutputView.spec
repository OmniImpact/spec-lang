#! Package specdbg:view
#! Terminal text and structured JSON output presenter for [SpecDbg].

Class is DbgOutputView{
	replace [String] is namespace: ['specdbg', 'view'];

	merge [[String]] is using: [
		['base', 'data', JsonMapper],
		['base', 'struct', Array],
		['base', 'sys', as Output()],
		['base', 'tooling', 'debug', [DapClient, DapFrame, DapStopEvent, DapVariable]],
		['specdbg', 'util', DbgFormat]
	];

	JsonMapper is jsonMapper: ();
	String is runningFrom: '';
	String is explicitSourceDir: '';
	String is detectedSourceDir: '';
	String is breakCondition: '';
	Int is defaultMaxFrames: 30;

	## Prints local variables for [frameId] with tree-formatted indentation.
	Function is printLocalsForFrame(
		DapClient is client,
		Int is frameId,
		Int is depth: 0,
		Boolean is hasNextTopGroup: false,
		Boolean is hasChild: false
	){
		local Array of DapVariable is vars: client:locals(frameId: frameId);
		times vars:length() { (Int is i)
			local DapVariable is v: vars:get(index: i);
			Output:line(DbgFormat:shared:formatLocalLine(
				depth: depth,
				hasNextTopGroup: hasNextTopGroup,
				hasChild: hasChild,
				name: v:name,
				typeName: v:typeName,
				value: v:value
			));
		}
	}

	local Function of Boolean is sliceHasNextTopGroup(Array of Int is depths, Int is pos, Boolean is hasMore){
		if { hasMore } then { return true; }
		local Int is j: pos + 1;
		while { j < depths:length() } {
			if { depths:get(index: j, default: 0) == 0 } then { return true; }
			j: j + 1;
		}
		return false;
	}

	local Function is printFrameSlice(
		DapClient is client,
		Array of DapFrame is frames,
		Int is startIndex,
		Int is count,
		Boolean is hasMore,
		Int is remaining,
		Boolean is includeTopLocals
	){
		local Array of Int is depths: DbgFormat:shared:computeClassDepths(frames: frames, startIndex: startIndex, count: count);
		times count { (Int is i)
			local Int is fi: startIndex + i;
			local DapFrame is f: frames:get(index: fi);
			local Int is d: depths:get(index: i, default: 0);
			local Boolean is hasChild: i + 1 < count && depths:get(index: i + 1, default: 0) > d;
			local Boolean is hasNextTop: sliceHasNextTopGroup(depths: depths, pos: i, hasMore: hasMore);
			Output:line(DbgFormat:shared:formatClassFrameLine(
				displayIndex: fi,
				frame: f,
				sourceDir: detectedSourceDir,
				depth: d,
				hasChild: hasChild,
				hasNextTopGroup: hasNextTop
			));
			if { includeTopLocals && i == 0 } then {
				printLocalsForFrame(client: client, frameId: f:id, depth: d, hasNextTopGroup: hasNextTop, hasChild: hasChild);
			}
		}
		if { hasMore && remaining > 0 } then {
			Output:line(DbgFormat:shared:formatTruncatedLine(remaining: remaining));
		}
	}

	local Function is printLocalStacktrace(DapClient is client, Array of DapFrame is frames){
		if { frames:length() == 0 } then { return; }
		if { DbgFormat:shared:isLocalFrame(frame: frames:get(index: 0), sourceDir: detectedSourceDir) } then { return; }
		local Int is firstLocal: -1;
		local Int is i: 1;
		while { i < frames:length() && firstLocal < 0 } {
			if { DbgFormat:shared:isLocalFrame(frame: frames:get(index: i), sourceDir: detectedSourceDir) } then {
				firstLocal: i;
			}
			i: i + 1;
		}
		if { firstLocal < 0 } then { return; }
		local Int is endLocal: firstLocal;
		while { endLocal + 1 < frames:length() && DbgFormat:shared:isLocalFrame(frame: frames:get(index: endLocal + 1), sourceDir: detectedSourceDir) } {
			endLocal: endLocal + 1;
		}
		Output:line('Local Stacktrace:');
		printFrameSlice(
			client: client,
			frames: frames,
			startIndex: firstLocal,
			count: (endLocal - firstLocal) + 1,
			hasMore: false,
			remaining: 0,
			includeTopLocals: false
		);
		local DapFrame is triggerFrame: frames:get(index: firstLocal);
		local Array of String is localSrc: DbgFormat:shared:formatSourceContext(filePath: triggerFrame:file, line: triggerFrame:line, radius: 1);
		times localSrc:length() { (Int is si)
			Output:line(localSrc:get(index: si));
		}
	}

	## Prints up to [maxFrames] stack frames from [frames].
	Function is printBacktraceFrames(DapClient is client, Array of DapFrame is frames, Int is maxFrames, Boolean is includeTopLocals){
		local Int is count: if({ maxFrames > 0 && frames:length() > maxFrames }, { maxFrames }, { frames:length() });
		local Int is total: if({ client:lastTotalFrames > frames:length() }, { client:lastTotalFrames }, { frames:length() });
		printFrameSlice(
			client: client,
			frames: frames,
			startIndex: 0,
			count: count,
			hasMore: total > count,
			remaining: total - count,
			includeTopLocals: includeTopLocals
		);
	}

	## Prints arguments, `self` fields, and locals for [frameId].
	Function is printFrameState(DapClient is client, Int is frameId){
		local Array of DapVariable is vars: client:locals(frameId: frameId);
		if { vars:length() == 0 } then { return; }
		Output:line('Arguments & Locals:');
		times vars:length() { (Int is i)
			local DapVariable is v: vars:get(index: i);
			if { v:name == 'self' } then {
				local String is rtRaw: client:runtimeTypeName(varName: 'self', frameId: frameId);
				local String is rtName: DbgFormat:shared:demangleTypeName(rawName: rtRaw);
				local String is hdrType: if({ rtName != '' }, { rtName }, { DbgFormat:shared:demangleTypeName(rawName: v:typeName) });
				if { hdrType != '' } then {
					Output:line("  self = {{hdrType}} at {{v:value}}");
				} else {
					Output:line("  self = {{v:value}}");
				}
				if { v:variablesReference > 0 } then {
					local Array of DapVariable is fields: client:expandVariable(
						variablesReference: v:variablesReference,
						frameId: frameId,
						parentExpr: 'self'
					);
					local Int is fCount: fields:length();
					local Int is startIdx: if({ fCount > 10 }, { fCount - 10 }, { 0 });
					if { startIdx > 0 } then {
						Output:line("    ... ({{startIdx}} inherited field(s))");
					}
					local Int is fi: startIdx;
					while { fi < fCount } {
						local DapVariable is fv: fields:get(index: fi);
						Output:line("    .{{fv:name}} = {{fv:value}}");
						fi: fi + 1;
					}
				}
			} else {
				if { v:typeName != '' } then {
					Output:line("  {{v:name}} : {{v:typeName}} = {{v:value}}");
				} else {
					Output:line("  {{v:name}} = {{v:value}}");
				}
			}
		}
	}

	## Prints a full stop/crash report for [ev], optionally including local and full backtraces.
	Function is printStopReport(DapClient is client, DapStopEvent is ev, Boolean is includeBacktrace){
		local String is appName: DbgFormat:shared:detectAppName(sourceDir: detectedSourceDir, programPath: runningFrom);
		local String is ts: DbgFormat:shared:currentTimestamp();
		if { ev:exited } then {
			Output:line("SPECDBG: `{{appName}}` exited at {{ts}} (reason: {{ev:reason}}, code: {{ev:exitCode}})");
			return;
		}
		if { !ev:stopped } then {
			Output:line("SPECDBG: `{{appName}}` timed out at {{ts}} waiting for stop event");
			return;
		}
		local Int is fetchLevels: if({ defaultMaxFrames > 64 }, { defaultMaxFrames }, { 64 });
		local Array of DapFrame is frames: client:stackTrace(threadId: ev:threadId, levels: fetchLevels);
		detectedSourceDir: DbgFormat:shared:detectSourceDir(frames: frames, explicitDir: explicitSourceDir);
		appName: DbgFormat:shared:detectAppName(sourceDir: detectedSourceDir, programPath: runningFrom);
		local Boolean is isCrash: ev:reason == 'signal' || ev:reason == 'exception';
		local String is verb: if({ isCrash }, { 'has crashed' }, { 'stopped' });
		local Int is topFrameId: if({ frames:length() > 0 }, { frames:get(index: 0):id }, { -1 });
		local String is desc: client:describeStop(ev: ev, topFrameId: topFrameId, frames: frames);

		Output:line("SPECDBG: `{{appName}}` {{verb}} on thread {{ev:threadId}} at {{ts}}");
		Output:line("Running From: `{{runningFrom}}`");
		Output:line("Source Directory: `{{detectedSourceDir}}`");
		if { frames:length() > 0 } then {
			local DapFrame is top: frames:get(index: 0);
			Output:line("From: `{{DbgFormat:shared:formatFromLocation(frame: top, sourceDir: detectedSourceDir)}}`");
		}
		Output:line("Reason: {{ev:reason}}");
		Output:line("Description: {{desc}}");
		if { frames:length() > 0 } then {
			local DapFrame is topFrame: frames:get(index: 0);
			local Array of String is srcLines: DbgFormat:shared:formatSourceContext(filePath: topFrame:file, line: topFrame:line, radius: 2);
			if { srcLines:length() > 0 } then {
				Output:line('Source:');
				times srcLines:length() { (Int is si)
					Output:line(srcLines:get(index: si));
				}
			}
			printFrameState(client: client, frameId: topFrame:id);
		}
		if { includeBacktrace && frames:length() > 0 } then {
			printLocalStacktrace(client: client, frames: frames);
			Output:line('Full Stacktrace:');
			printBacktraceFrames(client: client, frames: frames, maxFrames: defaultMaxFrames, includeTopLocals: false);
		}
	}

	## Prints a backtrace for [threadId] up to [maxFrames].
	Function is printBacktrace(DapClient is client, Int is threadId, Int is maxFrames: 30){
		local Int is fetchLevels: if({ maxFrames > 64 }, { maxFrames }, { 64 });
		local Array of DapFrame is frames: client:stackTrace(threadId: threadId, levels: fetchLevels);
		if { detectedSourceDir == '' } then {
			detectedSourceDir: DbgFormat:shared:detectSourceDir(frames: frames, explicitDir: explicitSourceDir);
		}
		printBacktraceFrames(client: client, frames: frames, maxFrames: maxFrames, includeTopLocals: false);
	}

	## Prints one breakpoint trace hit in `--trace` mode.
	Function is printTraceHit(DapClient is client, DapStopEvent is ev, Int is hitNum, Int is maxHits){
		local Int is levels: if({ detectedSourceDir == '' }, { 32 }, { 8 });
		local Array of DapFrame is frames: client:stackTrace(threadId: ev:threadId, levels: levels);
		local String is ts: DbgFormat:shared:currentTimestamp();
		if { detectedSourceDir == '' } then {
			detectedSourceDir: DbgFormat:shared:detectSourceDir(frames: frames, explicitDir: explicitSourceDir);
			local String is appName: DbgFormat:shared:detectAppName(sourceDir: detectedSourceDir, programPath: runningFrom);
			Output:line("SPECDBG: `{{appName}}` trace session (max {{maxHits}} hit(s)) at {{ts}}");
			Output:line("Running From: `{{runningFrom}}`");
			Output:line("Source Directory: `{{detectedSourceDir}}`");
			if { breakCondition != '' } then {
				Output:line("Condition: `{{breakCondition}}`");
			}
		}
		Output:line('');
		Output:line("Hit #{{hitNum}} on thread {{ev:threadId}} at {{ts}}");
		if { frames:length() == 0 } then {
			Output:line("Reason: {{ev:reason}}");
			return;
		}
		local DapFrame is top: frames:get(index: 0);
		local String is sym: DbgFormat:shared:demangleSymbol(rawName: top:name);
		Output:line("From: `{{DbgFormat:shared:formatFromLocation(frame: top, sourceDir: detectedSourceDir)}}`");
		if { frames:length() > 1 } then {
			local DapFrame is caller: frames:get(index: 1);
			Output:line("Call: `{{sym}}` <- `{{DbgFormat:shared:demangleSymbol(rawName: caller:name)}}`");
		} else {
			Output:line("Call: `{{sym}}`");
		}
		local Array of String is srcLines: DbgFormat:shared:formatSourceContext(filePath: top:file, line: top:line, radius: 1);
		if { srcLines:length() > 0 } then {
			Output:line('Source:');
			times srcLines:length() { (Int is si)
				Output:line(srcLines:get(index: si));
			}
		}
		printFrameState(client: client, frameId: top:id);
	}

	## Emits a single-line structured JSON triage report for `--json` mode.
	Function is emitJsonReport(DapClient is client, DapStopEvent is ev, Int is activeFrameId, Array of String is cmdOutputs){
		local Int is fetchLevels: if({ defaultMaxFrames > 64 }, { defaultMaxFrames }, { 64 });
		local Array of DapFrame is frames: if({ ev:stopped }, { client:stackTrace(threadId: ev:threadId, levels: fetchLevels) }, { Array() });
		detectedSourceDir: DbgFormat:shared:detectSourceDir(frames: frames, explicitDir: explicitSourceDir);
		local String is appName: DbgFormat:shared:detectAppName(sourceDir: detectedSourceDir, programPath: runningFrom);
		local Int is topFrameId: if({ frames:length() > 0 }, { frames:get(index: 0):id }, { -1 });
		local String is desc: if({ ev:stopped }, { client:describeStop(ev: ev, topFrameId: topFrameId, frames: frames) }, { ev:description });

		local DbgJsonReport is report: ();
		report:app: appName;
		report:runningFrom: runningFrom;
		report:sourceDir: detectedSourceDir;
		report:stop: DbgJsonStop(
			stopped: ev:stopped,
			exited: ev:exited,
			reason: ev:reason,
			exitCode: ev:exitCode,
			threadId: ev:threadId,
			description: desc
		);
		times frames:length() { (Int is i)
			local DapFrame is f: frames:get(index: i);
			report:frames:add(item: DbgJsonFrame(
				index: i,
				name: f:name,
				symbol: DbgFormat:shared:demangleSymbol(rawName: f:name),
				file: f:file,
				relFile: DbgFormat:shared:relativePath(baseDir: detectedSourceDir, targetPath: f:file),
				line: f:line,
				column: f:column
			));
		}
		if { frames:length() > 0 } then {
			local Array of DapVariable is vars: client:locals(frameId: activeFrameId);
			times vars:length() { (Int is i)
				local DapVariable is v: vars:get(index: i);
				report:locals:add(item: DbgJsonLocal(name: v:name, type: v:typeName, value: v:value));
			}
		}
		report:commands: cmdOutputs;
		report:output: client:lastOutput;
		Output:line(jsonMapper:serialize(source: report));
	}
}

Class is DbgJsonFrame{
	replace [String] is namespace: ['specdbg', 'view'];

	Int is index: 0;
	String is name: '';
	String is symbol: '';
	String is file: '';
	String is relFile: '';
	Int is line: 0;
	Int is column: 0;
}

Class is DbgJsonLocal{
	replace [String] is namespace: ['specdbg', 'view'];

	String is name: '';
	String is type: '';
	String is value: '';
}

Class is DbgJsonStop{
	replace [String] is namespace: ['specdbg', 'view'];

	Boolean is stopped: false;
	Boolean is exited: false;
	String is reason: '';
	Int is exitCode: 0;
	Int is threadId: -1;
	String is description: '';
}

Class is DbgJsonReport{
	replace [String] is namespace: ['specdbg', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specdbg', 'view', [DbgJsonFrame, DbgJsonLocal, DbgJsonStop]]
	];

	String is app: '';
	String is runningFrom: '';
	String is sourceDir: '';
	DbgJsonStop is stop: ();
	Array of DbgJsonFrame is frames: Array();
	Array of DbgJsonLocal is locals: Array();
	Array of String is commands: Array();
	String is output: '';
}
