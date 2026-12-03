#! Package base:suit
#! Solid color fill supporting two colors (`colorA`, `colorB`) and a `mix` percentage (`0`..`100`).

Class of Fill is ColorFill{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'fabric', [Color, FillStyle, SolidFill]],
		['base', 'suit', [Fill, FillPropKind, FillPropSpec]]
	];

	Color is colorA: Color(r: 238, g: 238, b: 238, a: 255);
	Color is colorB: Color(r: 238, g: 238, b: 238, a: 255);
	Float is mix: 0.0;

	## Initializes a new [ColorFill] instance with [colorA].
	replace Function is init(
		Color is colorA: Color(r: 238, g: 238, b: 238, a: 255),
		Color is colorB: Color(r: 238, g: 238, b: 238, a: 255),
		Float is mix: 0.0
	){
		:colorA: colorA;
		:colorB: colorB;
		:setMix(value: mix);
	}

	local Function of Float is clampMix(Float is value){
		if({ value < 0.0 }, { return 0.0; });
		if({ value > 100.0 }, { return 100.0; });
		return value;
	}

	## Sets [mix] clamped to `0.0`..`100.0`.
	Function is setMix(Float is value){
		:mix: :clampMix(value: value);
	}

	## Computes the mixed [Color] between [colorA] (`mix=0`) and [colorB] (`mix=100`).
	Function of Color is resolvedColor(){
		local Float is t: :clampMix(value: :mix) / 100.0;
		if({ t <= 0.0 }, { return :colorA; });
		if({ t >= 1.0 }, { return :colorB; });
		return :colorA:mix(other: :colorB, t: t);
	}

	## Computes/returns name (`String`).
	replace Function of String is name(){
		return 'Color';
	}

	## Computes/returns property specs (`Map of String to FillPropSpec`).
	replace Function of Map of String to FillPropSpec is propertySpecs(){
		local Map of String to FillPropSpec is specs: [:];
		specs:set(key: 'colorA', value: FillPropSpec(key: 'colorA', label: 'Color A', kind: FillPropKind:COLOR));
		specs:set(key: 'colorB', value: FillPropSpec(key: 'colorB', label: 'Color B', kind: FillPropKind:COLOR));
		specs:set(key: 'mix', value: FillPropSpec(key: 'mix', label: 'Mix', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 100.0, step: 1.0));
		return specs;
	}

	## Returns color prop for [key].
	replace Function of Color is getColorProp(String is key){
		if({ key == 'colorA' }, { return :colorA; });
		if({ key == 'colorB' }, { return :colorB; });
		return Color();
	}

	## Sets color prop using [key], [value].
	replace Function is setColorProp(String is key, Color is value){
		if({ key == 'colorA' }, { :colorA: value; });
		if({ key == 'colorB' }, { :colorB: value; });
	}

	## Returns float prop for [key].
	replace Function of Float is getFloatProp(String is key){
		if({ key == 'mix' }, { return :mix; });
		return 0.0;
	}

	## Sets float prop using [key], [value].
	replace Function is setFloatProp(String is key, Float is value){
		if({ key == 'mix' }, { :setMix(value: value); });
	}

	## Computes/returns to fill style (`FillStyle`).
	replace Function of FillStyle is toFillStyle(){
		return SolidFill(colorA: :resolvedColor());
	}
}
