#! Package base:suit
#! Base contract for self-describing fills exposing their property schema map and value ranges.

Class is Fill{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'fabric', [Color, FillStyle, SolidFill]],
		['base', 'suit', FillPropSpec]
	];

	## Display name of this fill style (e.g. `'Color'`).
	Function of String is name(){
		return 'Fill';
	}

	## Map of property key -> [FillPropSpec] describing accepted properties and their valid ranges.
	Function of Map of String to FillPropSpec is propertySpecs(){
		local Map of String to FillPropSpec is specs: [:];
		return specs;
	}

	## Reads a color property by [key].
	Function of Color is getColorProp(String is key){
		return Color();
	}

	## Assigns a color property by [key].
	Function is setColorProp(String is key, Color is value){
	}

	## Reads a numeric property by [key].
	Function of Float is getFloatProp(String is key){
		return 0.0;
	}

	## Assigns a numeric property by [key] (clamped to the property's range).
	Function is setFloatProp(String is key, Float is value){
	}

	## Reads an integer property by [key].
	Function of Int is getIntProp(String is key){
		return 0;
	}

	## Assigns an integer property by [key].
	Function is setIntProp(String is key, Int is value){
		local Int is _noop: 0;
	}

	## Converts this fill into a renderable [FillStyle].
	Function of FillStyle is toFillStyle(){
		return SolidFill();
	}
}
