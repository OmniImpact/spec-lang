#! Package base:fabric
#! Reusable line-width style component in logical points (pt).

Class is LineWidthStyle{
	replace [String] is namespace: ['base', 'fabric'];

	Float is widthPt: 0.7;
	Boolean is hasWidth: false;

	## Initializes a new [LineWidthStyle] instance with [widthPt].
	replace Function is init(Float is widthPt: -1.0){
		if { widthPt >= 0.0 } then {
			:widthPt: widthPt;
			hasWidth: true;
		} else {
			:widthPt: 0.7;
			hasWidth: false;
		}
	}

	## Returns width pt.
	Function of Float is getWidthPt(){ return widthPt; }
	## Returns `true` when is width set.
	Function of Boolean is isWidthSet(){ return hasWidth; }
}
