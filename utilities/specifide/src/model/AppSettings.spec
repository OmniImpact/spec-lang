#! Package specifide:model
#! User-level IDE settings model serialized deterministically via [JsonMapper].

## Holds Specifide appearance and editor defaults persisted in `specifide/settings.json`.
Class is AppSettings{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'data', [JsonMapOptions, JsonMapper]],
		['base', 'fabric', ThemePreset],
		['base', 'math', as Math()]
	];

	held Int is UNDO_LIMIT_MIN: 10;
	held Int is UNDO_LIMIT_MAX: 1000;
	held Float is BASE_TEXT_MIN_PT: 8.0;
	held Float is BASE_TEXT_MAX_PT: 20.0;
	held Float is DOC_DELTA_MIN_PT: -4.0;
	held Float is DOC_DELTA_MAX_PT: 12.0;

	ThemePreset is themePreset: ThemePreset:DARK;
	Float is baseTextPt: 10.0;
	Float is docTextDeltaPt: 0.0;
	Int is uiZoomPct: 100;
	Boolean is defaultMonospace: true;
	Boolean is defaultWrap: false;
	Boolean is defaultLineNumbers: true;
	Boolean is defaultShowHidden: false;
	Int is undoLimit: 200;

	## Returns the UI zoom multiplier derived from [uiZoomPct].
	Function of Float is zoomFactor(){
		return toFloat(value: uiZoomPct) / 100.0;
	}

	## Resets appearance settings to defaults.
	Function is resetAppearance(){
		themePreset: ThemePreset:DARK;
		baseTextPt: 10.0;
		docTextDeltaPt: 0.0;
		uiZoomPct: 100;
	}

	## Deserializes settings from JSON [raw], returning `true` when non-empty and valid.
	Function of Boolean is loadFromJson(String is raw){
		if { raw:trim() == '' } then { return false; }
		local AppSettingsData is data: ();
		try {
			JsonMapper():deserializeInto(text: raw, target: data, options: JsonMapOptions(strict: false));
		} guard { (SpecError is _err) of Any
			return false;
		}
		local String is presetStr: data:theme:toLower();
		themePreset: if({ presetStr == 'light' }, { ThemePreset:LIGHT }, { ThemePreset:DARK });
		local Float is bpt: data:baseTextPt;
		baseTextPt: if({ bpt < AppSettings:BASE_TEXT_MIN_PT }, { AppSettings:BASE_TEXT_MIN_PT }, {
			if({ bpt > AppSettings:BASE_TEXT_MAX_PT }, { AppSettings:BASE_TEXT_MAX_PT }, { bpt })
		});
		local Float is ddt: data:docTextDeltaPt;
		docTextDeltaPt: if({ ddt < AppSettings:DOC_DELTA_MIN_PT }, { AppSettings:DOC_DELTA_MIN_PT }, {
			if({ ddt > AppSettings:DOC_DELTA_MAX_PT }, { AppSettings:DOC_DELTA_MAX_PT }, { ddt })
		});
		local Int is zp: data:uiZoomPct;
		uiZoomPct: if({ zp == 70 || zp == 100 || zp == 115 || zp == 130 }, { zp }, { 100 });
		defaultMonospace: data:defaultMonospace;
		defaultWrap: data:defaultWrap;
		defaultLineNumbers: data:defaultLineNumbers;
		defaultShowHidden: data:defaultShowHidden;
		local Int is ul: data:undoLimit;
		if { ul < AppSettings:UNDO_LIMIT_MIN } then { ul: AppSettings:UNDO_LIMIT_MIN; }
		if { ul > AppSettings:UNDO_LIMIT_MAX } then { ul: AppSettings:UNDO_LIMIT_MAX; }
		undoLimit: ul;
		return true;
	}

	## Serializes the current settings into a JSON string.
	Function of String is toJsonString(){
		local AppSettingsData is data: (
			theme: if({ themePreset == ThemePreset:LIGHT }, { 'light' }, { 'dark' }),
			baseTextPt: baseTextPt,
			docTextDeltaPt: docTextDeltaPt,
			uiZoomPct: uiZoomPct,
			defaultMonospace: defaultMonospace,
			defaultWrap: defaultWrap,
			defaultLineNumbers: defaultLineNumbers,
			defaultShowHidden: defaultShowHidden,
			undoLimit: undoLimit
		);
		return JsonMapper():serialize(source: data);
	}
}

## Flat DTO mapped by [JsonMapper] for [AppSettings].
Class is AppSettingsData{
	replace [String] is namespace: ['specifide', 'model'];

	String is theme: 'dark';
	Float is baseTextPt: 10.0;
	Float is docTextDeltaPt: 0.0;
	Int is uiZoomPct: 100;
	Boolean is defaultMonospace: true;
	Boolean is defaultWrap: false;
	Boolean is defaultLineNumbers: true;
	Boolean is defaultShowHidden: false;
	Int is undoLimit: 200;
}
