#! Package specifide:model
#! Typed event parsed from flat NDJSON lines emitted by `spec` and `specbuild`.

## Parsed headless build/compile NDJSON event carrying stage, item, pass, shard, metric, or summary data.
Class is BuildEvent{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'data', Json],
		['base', 'struct', Map]
	];

	String is eventType: '';
	String is origin: '';
	String is phase: '';
	String is label: '';
	String is detail: '';
	String is kind: '';
	String is name: '';
	String is path: '';
	String is status: '';
	String is severity: '';
	String is source: '';
	String is code: '';
	String is file: '';
	String is message: '';
	String is formatted: '';
	String is output: '';
	String is error: '';
	String is activePass: '';
	String is activeItem: '';
	String is dest: '';
	String is lib: '';
	String is step: '';
	String is rawJson: '';

	Int is n: 0;
	Int is total: 0;
	Int is index: 0;
	Int is lineNum: 0;
	Int is col: 0;
	Int is ms: 0;
	Int is irLines: 0;
	Int is bytes: 0;
	Int is cpuPct: 0;
	Int is avgCpuPct: 0;
	Int is peakCpuPct: 0;
	Int is memKb: 0;
	Int is avgMemKb: 0;
	Int is peakMemKb: 0;
	Int is activeThreads: 0;
	Int is maxThreads: 0;
	Int is elapsedMs: 0;
	Int is exitCode: 0;
	Int is classes: 0;
	Int is methods: 0;
	Int is specLines: 0;
	Int is loadMs: 0;
	Int is checkMs: 0;
	Int is genMs: 0;
	Int is ccMs: 0;
	Int is binKb: 0;
	Int is totalMs: 0;
	Int is functionsVisited: 0;
	Boolean is ok: false;
	Boolean is cancelled: false;

	## Parses a single NDJSON [rawLine] into a typed [BuildEvent].
	held Function of BuildEvent is parseJsonLine(String is rawLine){
		local String is trimmed: rawLine:trim();
		local BuildEvent is ev: (rawJson: trimmed);
		if { trimmed == '' || !trimmed:startsWith(prefix: '{') } then {
			ev:eventType: 'raw';
			ev:label: trimmed;
			return ev;
		}
		local Json is j: ();
		local Map of Any is obj: Map();
		try {
			obj: j:parseObjectText(text: trimmed);
		} guard { (SpecError is _err) of Any
			ev:eventType: 'raw';
			ev:label: trimmed;
			return ev;
		}
		ev:eventType: j:getString(obj: obj, key: 'type');
		ev:origin: j:getString(obj: obj, key: 'origin');
		ev:phase: j:getString(obj: obj, key: 'phase');
		ev:label: j:getString(obj: obj, key: 'label');
		ev:detail: j:getString(obj: obj, key: 'detail');
		ev:kind: j:getString(obj: obj, key: 'kind');
		ev:name: j:getString(obj: obj, key: 'name');
		ev:path: j:getString(obj: obj, key: 'path');
		ev:status: j:getString(obj: obj, key: 'status');
		ev:severity: j:getString(obj: obj, key: 'severity');
		ev:source: j:getString(obj: obj, key: 'source');
		ev:code: j:getString(obj: obj, key: 'code');
		ev:file: j:getString(obj: obj, key: 'file');
		ev:message: j:getString(obj: obj, key: 'message');
		ev:formatted: j:getString(obj: obj, key: 'formatted');
		ev:output: j:getString(obj: obj, key: 'output');
		ev:error: j:getString(obj: obj, key: 'error');
		ev:activePass: j:getString(obj: obj, key: 'activePass');
		ev:activeItem: j:getString(obj: obj, key: 'activeItem');
		ev:dest: j:getString(obj: obj, key: 'dest');
		ev:lib: j:getString(obj: obj, key: 'lib');
		ev:step: j:getString(obj: obj, key: 'step');
		ev:n: j:getInt(obj: obj, key: 'n', default: 0);
		ev:total: j:getInt(obj: obj, key: 'total', default: 0);
		ev:index: j:getInt(obj: obj, key: 'index', default: 0);
		ev:lineNum: j:getInt(obj: obj, key: 'line', default: 0);
		ev:col: j:getInt(obj: obj, key: 'col', default: 0);
		ev:ms: j:getInt(obj: obj, key: 'ms', default: 0);
		ev:irLines: j:getInt(obj: obj, key: 'irLines', default: 0);
		ev:bytes: j:getInt(obj: obj, key: 'bytes', default: 0);
		ev:cpuPct: j:getInt(obj: obj, key: 'cpuPct', default: 0);
		ev:avgCpuPct: j:getInt(obj: obj, key: 'avgCpuPct', default: 0);
		ev:peakCpuPct: j:getInt(obj: obj, key: 'peakCpuPct', default: 0);
		ev:memKb: j:getInt(obj: obj, key: 'memKb', default: 0);
		ev:avgMemKb: j:getInt(obj: obj, key: 'avgMemKb', default: 0);
		ev:peakMemKb: j:getInt(obj: obj, key: 'peakMemKb', default: 0);
		ev:activeThreads: j:getInt(obj: obj, key: 'activeThreads', default: 0);
		ev:maxThreads: j:getInt(obj: obj, key: 'maxThreads', default: 0);
		ev:elapsedMs: j:getInt(obj: obj, key: 'elapsedMs', default: 0);
		ev:exitCode: j:getInt(obj: obj, key: 'exitCode', default: 0);
		ev:classes: j:getInt(obj: obj, key: 'classes', default: 0);
		ev:methods: j:getInt(obj: obj, key: 'methods', default: 0);
		ev:specLines: j:getInt(obj: obj, key: 'specLines', default: 0);
		ev:loadMs: j:getInt(obj: obj, key: 'loadMs', default: 0);
		ev:checkMs: j:getInt(obj: obj, key: 'checkMs', default: 0);
		ev:genMs: j:getInt(obj: obj, key: 'genMs', default: 0);
		ev:ccMs: j:getInt(obj: obj, key: 'ccMs', default: 0);
		ev:binKb: j:getInt(obj: obj, key: 'binKb', default: 0);
		ev:totalMs: j:getInt(obj: obj, key: 'totalMs', default: 0);
		ev:functionsVisited: j:getInt(obj: obj, key: 'functionsVisited', default: 0);
		ev:ok: j:getBool(obj: obj, key: 'ok', default: false);
		ev:cancelled: j:getBool(obj: obj, key: 'cancelled', default: false);
		if { ev:eventType == '' } then {
			ev:eventType: 'raw';
			ev:label: trimmed;
		}
		return ev;
	}
}
