#! Package base:scrap
#! Decoded flat view of a sum-type [InputEvent] for concise, type-safe widget event handling.

Class is ParsedEvent{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'suit', [InputEvent, MouseButton]]
	];

	Int is kind: 0;
	Int is x: 0;
	Int is y: 0;
	Int is button: 0;
	Boolean is pressed: false;
	Int is axis: 0;
	Int is delta: 0;
	Boolean is precise: false;
	Int is key: 0;
	Int is mods: 0;
	Int is codepoint: 0;

	## True when [button] is the primary/left mouse button (`MouseButton:LEFT` 272 on Linux evdev or 1).
	Function of Boolean is isLeftButton(){
		return :button == MouseButton:LEFT:value() || :button == 1;
	}

	## True when [button] is the secondary/right mouse button (`MouseButton:RIGHT` 273 on Linux evdev or 2/3).
	Function of Boolean is isRightButton(){
		return :button == MouseButton:RIGHT:value() || :button == 2 || :button == 3;
	}

	## Computes/returns from (`ParsedEvent`) from [ev].
	held Function of ParsedEvent is from(InputEvent is ev){
		local ParsedEvent is out: ParsedEvent();
		out:kind: ev:ordinal();
		Conditional:match(on: ev, when: [
			InputEvent:PointerMotion: local Function(Int is x, Int is y){
				out:x: x;
				out:y: y;
			},
			InputEvent:PointerButton: local Function(Int is button, Boolean is pressed, Int is x, Int is y){
				out:button: button;
				out:pressed: pressed;
				out:x: x;
				out:y: y;
			},
			InputEvent:PointerAxis: local Function(Int is axis, Int is delta, Boolean is precise){
				out:axis: axis;
				out:delta: delta;
				out:precise: precise;
			},
			InputEvent:Key: local Function(Int is key, Boolean is pressed, Int is mods){
				out:key: key;
				out:pressed: pressed;
				out:mods: mods;
			},
			InputEvent:TextChar: local Function(Int is codepoint, Int is mods){
				out:codepoint: codepoint;
				out:mods: mods;
			},
			else: local Function(){
				local Int is _noop: 0;
			}
		]);
		return out;
	}
}
