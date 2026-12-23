#! Package base:wardrobe
#! Build metadata model read from `specbuild`'s embedded `.specbuild/config.json` and `.specbuild/app-icon.svg`.

Class of JsonModel is AboutInfo{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'data', [JsonMapOptions, JsonMapper, JsonModel]],
		['base', 'sys', [Bundle, DateTime]]
	];

	String is name: '';
	String is displayName: '';
	String is version: '';
	String is description: '';
	String is category: '';
	String is icon: '';
	Boolean is physicalPixelDimensions: false;
	Int is buildTimestamp: 0;
	String is iconSvg: '';

	replace Function of [String] is jsonIgnored(){
		return ['iconSvg'];
	}

	replace Function of Boolean is jsonStrict(){
		return false;
	}

	## Deserializes [raw] JSON (as embedded in `.specbuild/config.json`) into an [AboutInfo].
	##
	## @param raw: Raw JSON string.
	## @return: Parsed [AboutInfo] (with empty defaults if [raw] is blank or invalid).
	held Function of AboutInfo is fromJson(String is raw){
		local AboutInfo is info: ();
		if { raw:trim() == '' } then { return info; }
		local Boolean is _ok: JsonMapper():deserializeInto(
			text: raw,
			target: info,
			options: JsonMapOptions(strict: false)
		):isOk();
		return info;
	}

	## Loads [AboutInfo] from the running executable's `SPECBNDL` trailer.
	##
	## @return: Populated [AboutInfo] (or empty defaults if not bundled).
	held Function of AboutInfo is fromBundle(){
		local Bundle is b: ();
		local String is cfg: b:readText(path: '.specbuild/config.json', default: '');
		local AboutInfo is info: AboutInfo:fromJson(raw: cfg);
		local String is svg: b:readText(path: '.specbuild/app-icon.svg', default: '');
		if { svg == '' && info:icon != '' } then {
			svg: b:readText(path: info:icon, default: '');
		}
		info:iconSvg: svg;
		return info;
	}

	## Returns [displayName] if non-empty, otherwise [name].
	Function of String is title(){
		if { displayName != '' } then { return displayName; }
		return name;
	}

	## Formats [buildTimestamp] (Unix epoch seconds) into a 24-hour local date and time (`YYYY-MM-DD HH:MM:SS`).
	##
	## @return: Formatted local timestamp string, or empty string when [buildTimestamp] is not set.
	Function of String is formattedBuildDate(){
		if { buildTimestamp <= 0 } then { return ''; }
		local DateTime is dt: DateTime():fromLocalEpochMs(epochMs: buildTimestamp * 1000);
		return "{{dt:formatDate()}} {{dt:formatTime()}}";
	}
}
