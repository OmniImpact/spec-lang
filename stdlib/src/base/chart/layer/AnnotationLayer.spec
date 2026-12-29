#! Package base:chart:layer
#! Horizontal threshold/reference annotation layer using typed [ChartColor].

## Draws labeled dashed horizontal reference lines across the chart plot area.
Class of IChartLayer is AnnotationLayer{
	replace [String] is namespace: ['base', 'chart', 'layer'];

	merge [[String]] is using: [
		['base', 'chart', [ChartAnnotation, ChartViewport, IChartLayer]],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'struct', Array],
		['base', 'suit', Theme]
	];

	String is name: 'annotations';
	Boolean is visible: true;
	Array of ChartAnnotation is annotations: Array();
	local Function() is dirtyCb: local Function(){};

	## Initializes an [AnnotationLayer] with [annotations].
	replace Function is init(
		String is name: 'annotations',
		Boolean is visible: true,
		Array of ChartAnnotation is annotations: Array()
	){
		:name: name;
		:visible: visible;
		:annotations: annotations;
	}

	replace Function of String is layerName(){ name }
	replace Function of Boolean is isVisible(){ visible }
	## Requests a chart redraw via the callback registered by [bindDirty].
	Function is markDirty(){
		local Function() is cb: dirtyCb;
		cb();
	}

	replace Function is setVisible(Boolean is next){
		visible: next;
		markDirty();
	}
	replace Function is bindDirty(Function() is onDirty){ dirtyCb: onDirty; }
	## Subclass hook called during [dispose] before clearing the dirty callback.
	Function is onLayerDispose(){}

	replace Function is dispose(){
		onLayerDispose();
		dirtyCb: local Function(){};
	}
	replace Function of String is hoverText(Int is _relX, ChartViewport is _vp){ return ''; }
	replace Function of Boolean is stepAnimation(Int is _nowMs){ return false; }

	replace Function is draw(DrawContext is ctx, ChartViewport is vp, Theme is theme){
		if { !visible || vp:plotW <= 0 || vp:plotH <= 0 } then { return; }
		local Int is ph: (9.0 * vp:scaleFactor + 0.5) as Int;
		if { ph < 9 } then { ph: 9; }
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		times annotations:length() { (Int is i)
			local ChartAnnotation is a: annotations:get(index: i);
			local Int is y: (vp:yForValue(value: a:value) + 0.5) as Int;
			local Color is col: ChartViewport:resolveColor(theme: theme, color: a:color);
			local Int is lineCol: col:withAlphaByte(a: 210):toArgb();
			local Int is dashX: vp:plotX;
			while { dashX < vp:plotX + vp:plotW } {
				local Int is segW: 4;
				if { dashX + segW > vp:plotX + vp:plotW } then { segW: vp:plotX + vp:plotW - dashX; }
				ctx:fillRect(x: dashX, y: y, w: segW, h: 1, color: lineCol);
				dashX: dashX + 7;
			}
			if { a:label:length() > 0 } then {
				local Int is tw: DrawContext:measureWidth(text: a:label, pixelHeight: ph);
				local Int is lx: vp:plotX + vp:plotW - tw - 4;
				local Int is ly: y - th - 2;
				if { ly < vp:plotY + 1 } then { ly: y + 2; }
				ctx:drawText(x: lx, y: ly, text: a:label, color: col:withAlphaByte(a: 255):toArgb(), pixelHeight: ph);
			}
		}
	}
}
