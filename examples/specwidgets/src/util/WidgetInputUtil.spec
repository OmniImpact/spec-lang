#! Package specwidgets:util
#! Maps toolkit key codes and modifier bitmasks into pure [WidgetNavKey] intents.

## View-boundary mapper translating [KeyCode] and [KeyMod] values for [ICanvasCoordinator].
Class is WidgetInputUtil{
	replace [String] is namespace: ['specwidgets', 'util'];

	merge [[String]] is using: [
		['base', 'suit', [KeyCode, KeyMod]],
		['specwidgets', 'model', WidgetNavKey]
	];

	## Maps a raw [KeyCode] integer [key] into a pure [WidgetNavKey] enum value.
	held Function of WidgetNavKey is mapNavKey(Int is key){
		if { key == KeyCode:LEFT } then { return WidgetNavKey:LEFT; }
		if { key == KeyCode:RIGHT } then { return WidgetNavKey:RIGHT; }
		if { key == KeyCode:UP } then { return WidgetNavKey:UP; }
		if { key == KeyCode:DOWN } then { return WidgetNavKey:DOWN; }
		return WidgetNavKey:NONE;
	}

	## Returns `true` when Ctrl or Super is currently held according to [KeyMod].
	held Function of Boolean is isCurrentZoomModHeld(){
		local Int is mods: KeyMod:shared:currentMods;
		return KeyMod:hasCtrl(mods: mods) || KeyMod:hasSuper(mods: mods);
	}
}
