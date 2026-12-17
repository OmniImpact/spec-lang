#! Package specedit:model
#! Pure SpecEdit user settings model serialized/deserialized deterministically via [JsonMapper].

Class is SettingsModel{
	replace [String] is namespace: ['specedit', 'model'];

	merge [[String]] is using: [
		['base', 'data', [JsonMapOptions, JsonMapper]],
		['base', 'fabric', ThemePreset],
		['base', 'math', as Math()],
		['specedit', 'util', SpecEditNumerics]
	];

	ThemePreset is themePreset: ThemePreset:LIGHT;
	Float is docTextDeltaPt: SpecEditNumerics:DOC_DELTA_DEFAULT_PT;
	Float is baseTextPt: 10.0;
	Int is uiZoomPct: SpecEditNumerics:DEFAULT_UI_ZOOM_PCT;
	Boolean is defaultMonospace: false;
	Boolean is defaultWrap: false;
	Boolean is defaultShowFileTree: false;
	Int is undoLimit: SpecEditNumerics:UNDO_LIMIT_DEFAULT;
	Boolean is hasPersistedConfig: false;

	Function of Float is zoomFactor(){
		return toFloat(value: uiZoomPct) / 100.0;
	}

	## Deserializes settings from JSON [raw], returning `true` when non-empty.
	Function of Boolean is loadFromJson(String is raw){
		if { raw == '' } then {
			hasPersistedConfig: false;
			return false;
		}
		hasPersistedConfig: true;
		local SpecEditSettingsData is data: ();
		JsonMapper():deserializeInto(text: raw, target: data, options: JsonMapOptions(strict: false));
		local String is presetStr: data:theme:toLower();
		themePreset: if({ presetStr == 'dark' }, { ThemePreset:DARK }, { ThemePreset:LIGHT });
		docTextDeltaPt: data:docTextDeltaPt;
		local Float is bpt: data:baseTextPt;
		baseTextPt: if({ bpt < 8.0 }, { 8.0 }, { if({ bpt > 20.0 }, { 20.0 }, { bpt }) });
		local Int is zp: data:uiZoomPct;
		uiZoomPct: if({ zp == 70 || zp == 100 || zp == 115 || zp == 130 }, { zp }, { 100 });
		defaultMonospace: data:defaultMonospace;
		defaultWrap: data:defaultWrap;
		defaultShowFileTree: data:defaultShowFileTree;
		local Int is ul: data:undoLimit;
		if { ul < SpecEditNumerics:UNDO_LIMIT_MIN } then { ul: SpecEditNumerics:UNDO_LIMIT_MIN; }
		if { ul > SpecEditNumerics:UNDO_LIMIT_MAX } then { ul: SpecEditNumerics:UNDO_LIMIT_MAX; }
		undoLimit: ul;
		return true;
	}

	## Serializes the current settings into a JSON string.
	Function of String is toJsonString(){
		local SpecEditSettingsData is data: (
			theme: if({ themePreset == ThemePreset:DARK }, { 'dark' }, { 'light' }),
			docTextDeltaPt: docTextDeltaPt,
			baseTextPt: baseTextPt,
			uiZoomPct: uiZoomPct,
			defaultMonospace: defaultMonospace,
			defaultWrap: defaultWrap,
			defaultShowFileTree: defaultShowFileTree,
			undoLimit: undoLimit
		);
		return JsonMapper():serialize(source: data);
	}
}

Class is SpecEditSettingsData{
	replace [String] is namespace: ['specedit', 'model'];

	String is theme: 'light';
	Float is docTextDeltaPt: 0.0;
	Float is baseTextPt: 10.0;
	Int is uiZoomPct: 100;
	Boolean is defaultMonospace: false;
	Boolean is defaultWrap: false;
	Boolean is defaultShowFileTree: false;
	Int is undoLimit: 100;
}
