#! Package base:wardrobe
#! Generic editor widget for a [Material], with a segmented field list on the left
#! (`Background`, `Edge`, `Layer`, `Anchor`) and the corresponding field editor on the right.

Class of Node is MaterialEditor{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'signal', TextEmitter],
		['base', 'fabric', [Color, StrokeStyle, FillMode]],
		['base', 'suit', [Material, MaterialBlendMode, MaterialBlendShape, Fill, ColorFill, PatternFill, FillPropKind, FillPropSpec]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Row, Column, Grid, NavRoute, NavStack, Align, Center]],
		['base', 'scrap', [Accordion, Label, Button, Switch, Slider, ScrollView, SelectDropdown, ColorSwatchDropdown, SectionV]],
		['base', 'wardrobe', MaterialSwatch]
	];

	Material is material: Material();
	Array of Material is anchorChoices: Array();
	Boolean is textPreview: false;
	Boolean is showSwatch: true;
	Boolean is compactColorPicker: false;
	Function is onChange: local Function(){};
	SectionV is fieldList: SectionV();
	MaterialSwatch is swatch: MaterialSwatch();

	local Row is splitRow: Row(gapPt: 10.0);
	local NavStack is editorStack: NavStack();

	## Initializes a new [MaterialEditor] instance with [material].
	replace Function is init(
		Material is material: Material(),
		Array of Material is anchorChoices: Array(),
		Boolean is textPreview: false,
		Boolean is showSwatch: true,
		Boolean is compactColorPicker: false,
		Function is onChange: local Function(){}
	){
		:material: material;
		:anchorChoices: anchorChoices;
		:textPreview: textPreview;
		:showSwatch: showSwatch;
		:compactColorPicker: compactColorPicker;
		:onChange: onChange;

		editorStack: NavStack(
			route: TextEmitter(initial: 'background'),
			routes: Array([
				NavRoute(name: 'background', child: buildBackgroundEditor()),
				NavRoute(name: 'edge', child: buildEdgeEditor()),
				NavRoute(name: 'layer', child: buildLayerEditor()),
				NavRoute(name: 'anchor', child: buildAnchorEditor())
			])
		);

		local Array of String is routeNames: Array(['background', 'edge', 'layer', 'anchor']);
		fieldList: SectionV(
			segmented: true,
			options: Array(['Background', 'Edge', 'Layer', 'Anchor']),
			selectedIndex: 0,
			onSelect: local Function(Int is idx){
				if { idx >= 0 && idx < routeNames:length() } then {
					editorStack:replaceRoute(name: routeNames:get(index: idx, default: 'background'));
					:onChange();
				}
			}
		);

		swatch: MaterialSwatch(
			material: material,
			textPreview: textPreview || material:name == 'foreground'
		);

		local Column is leftCol: Column();
		leftCol:addChild(child: fieldList);

		splitRow: Row(gapPt: 10.0, crossAlign: Align:STRETCH);
		splitRow:addChildFlex(child: leftCol, expand: false);
		splitRow:addChildFlex(child: editorStack, expand: true);
		if { showSwatch } then {
			splitRow:addChildFlex(child: Center(child: swatch), expand: false);
		}
		addChild(child: splitRow);
	}

	local Function of String is fmtFloat(Float is v){
		local Int is scaled: if({ v >= 0.0 }, { (v * 100.0 + 0.5) as Int }, { (v * 100.0 - 0.5) as Int });
		local Boolean is neg: scaled < 0;
		local Int is absS: if({ neg }, { 0 - scaled }, { scaled });
		local Int is whole: absS / 100;
		local Int is frac: absS % 100;
		local String is fracStr: if({ frac < 10 }, { "0{{frac}}" }, { frac as String });
		local String is sign: if({ neg }, { '-' }, { '' });
		return "{{sign}}{{whole}}.{{fracStr}}";
	}

	local Function of Node is makeFloatCtrl(
		Float is val,
		Float is minVal,
		Float is maxVal,
		Float is step,
		Function is onUpdate
	){
		local Label is valLbl: Label(text: fmtFloat(v: val), muted: true);
		local Slider is sl: Slider(
			minVal: minVal,
			maxVal: maxVal,
			value: val,
			step: step,
			onChange: local Function(Float is v){
				valLbl:setText(next: fmtFloat(v: v));
				onUpdate(v);
				onChange();
			}
		);
		return Row(
			children: Array([sl, valLbl]),
			gapPt: 8.0,
			flexFlags: Array([true, false])
		);
	}

	local Function of Node is makeColorCtrl(Color is col, Function is onUpdate){
		return ColorSwatchDropdown(
			color: col,
			linearPicker: compactColorPicker,
			compactPicker: compactColorPicker,
			showAlpha: true,
			onChange: local Function(Color is next){
				onUpdate(next);
				onChange();
			}
		);
	}

	local Function of Node is makeSwitchCtrl(Boolean is checked, Function is onUpdate){
		return Switch(
			checked: checked,
			onChange: local Function(Boolean is next){
				onUpdate(next);
				onChange();
			}
		);
	}

	local Function of Node is makeSelectCtrl(Array of String is options, Int is selectedIdx, Function is onUpdate){
		return SelectDropdown(
			options: options,
			selectedIndex: selectedIdx,
			onSelect: local Function(Int is idx){
				onUpdate(idx);
				onChange();
			}
		);
	}

	local Function of Node is makeIntCtrl(
		Int is val,
		Int is minVal,
		Int is maxVal,
		Function is onUpdate
	){
		local Label is valLbl: Label(text: val as String, muted: true);
		local Slider is sl: Slider(
			minVal: minVal as Float,
			maxVal: maxVal as Float,
			value: val as Float,
			step: 1.0,
			onChange: local Function(Float is v){
				local Int is iv: (v + 0.5) as Int;
				valLbl:setText(next: iv as String);
				onUpdate(iv);
				onChange();
			}
		);
		return Row(
			children: Array([sl, valLbl]),
			gapPt: 8.0,
			flexFlags: Array([true, false])
		);
	}

	local Function is addFormRow(Array of Node is cells, String is label, Node is ctrl){
		cells:add(item: Label(text: label, wrap: true, maxWidthPt: 82.0));
		cells:add(item: ctrl);
	}

	local Function of Grid is makeFormGrid(Array of Node is cells){
		return Grid(children: cells, columns: 2, colGapPt: 8.0, rowGapPt: 6.0, fitColumns: true);
	}

	local Function is rebuildFillProps(Column is propsCol, Fill is fillDef, Material is mat){
		propsCol:clearChildren();
		local Map of FillPropSpec is specs: fillDef:propertySpecs();
		local Array of String is orderedKeys: Array([
			'colorA', 'colorB', 'mix', 'bounds',
			'centerX', 'centerY',
			'grainWidth', 'grainHeight',
			'tileWidth', 'tileHeight',
			'scaleX', 'scaleY',
			'cloudWidth', 'cloudHeight',
			'cellWidth', 'cellHeight',
			'angleDeg',
			'blendWidth', 'colorVariation', 'contrast',
			'smooth', 'edgeSoftness', 'smoothness', 'borderBlend',
			'hueVariation', 'roughness', 'octaves', 'persistence', 'lacunarity',
			'jitter', 'distanceMetric', 'borderWidth', 'borderColor', 'seed'
		]);
		local Array of Node is mainCells: Array();
		local Array of Node is advCells: Array();
		local Int is i: 0;
		while { i < orderedKeys:length() } {
			local String is k: orderedKeys:get(index: i, default: '');
			if { specs:has(key: k) } then {
				local FillPropSpec is sp: specs:get(key: k, default: FillPropSpec());
				local Array of Node is targetCells: if({ sp:advanced }, { advCells }, { mainCells });
				if { sp:kind == FillPropKind:COLOR } then {
					addFormRow(cells: targetCells, label: sp:label . ':', ctrl: makeColorCtrl(col: fillDef:getColorProp(key: k), onUpdate: local Function(Color is next){
						fillDef:setColorProp(key: k, value: next);
						mat:background:fill: fillDef:toFillStyle();
					}));
				} else { if { sp:kind == FillPropKind:INT } then {
					if { sp:options:length() > 0 } then {
						addFormRow(
							cells: targetCells,
							label: sp:label . ':',
							ctrl: makeSelectCtrl(options: sp:options, selectedIdx: fillDef:getIntProp(key: k), onUpdate: local Function(Int is idx){
								fillDef:setIntProp(key: k, value: idx);
								mat:background:fill: fillDef:toFillStyle();
							})
						);
					} else {
						addFormRow(
							cells: targetCells,
							label: sp:label . ':',
							ctrl: makeIntCtrl(val: fillDef:getIntProp(key: k), minVal: sp:minVal as Int, maxVal: sp:maxVal as Int, onUpdate: local Function(Int is iv){
								fillDef:setIntProp(key: k, value: iv);
								mat:background:fill: fillDef:toFillStyle();
							})
						);
					}
				} else {
					addFormRow(
						cells: targetCells,
						label: sp:label . ':',
						ctrl: makeFloatCtrl(val: fillDef:getFloatProp(key: k), minVal: sp:minVal, maxVal: sp:maxVal, step: sp:step, onUpdate: local Function(Float is v){
							fillDef:setFloatProp(key: k, value: v);
							mat:background:fill: fillDef:toFillStyle();
						})
					);
				} }
			}
			i: i + 1;
		}
		if { mainCells:length() > 0 } then {
			propsCol:addChild(child: makeFormGrid(cells: mainCells));
		}
		if { advCells:length() > 0 } then {
			propsCol:addChild(child: Accordion(
				title: 'Advanced',
				expanded: false,
				child: makeFormGrid(cells: advCells),
				onToggle: local Function(Boolean is _e){ onChange(); }
			));
		}
		propsCol:markLayoutDirty();
	}

	local Function of Node is buildBackgroundEditor(){
		local Material is mat: material;
		local Array of FillMode is fillModes: Array([
			FillMode:SOLID, FillMode:LINEAR, FillMode:RADIAL, FillMode:GRAIN,
			FillMode:VORONOI, FillMode:CLOUDS, FillMode:NOISE, FillMode:PERLIN
		]);
		local FillMode is curMode: mat:background:fill:fillMode();
		local Int is fillModeIdx: 0;
		local Int is fi: 0;
		while { fi < fillModes:length() } {
			if { fillModes:get(index: fi) == curMode } then { fillModeIdx: fi; }
			fi: fi + 1;
		}

		local Fill is fillDef: PatternFill:fromFillStyle(fs: mat:background:fill);
		local Column is propsCol: Column(gapPt: 8.0);
		rebuildFillProps(propsCol: propsCol, fillDef: fillDef, mat: mat);

		local Array of MaterialBlendMode is modes: Array([
			MaterialBlendMode:NONE, MaterialBlendMode:NORMAL, MaterialBlendMode:MULTIPLY,
			MaterialBlendMode:SCREEN, MaterialBlendMode:OVERLAY
		]);
		local Int is modeIdx: 0;
		local Int is mi: 0;
		while { mi < modes:length() } {
			if { modes:get(index: mi) == mat:background:blendMode } then { modeIdx: mi; }
			mi: mi + 1;
		}

		local Array of MaterialBlendShape is shapes: Array([
			MaterialBlendShape:UNIFORM,
			MaterialBlendShape:LINEAR,
			MaterialBlendShape:RADIAL
		]);
		local Int is shapeIdx: 0;
		local Int is si: 0;
		while { si < shapes:length() } {
			if { shapes:get(index: si) == mat:background:blendShape } then { shapeIdx: si; }
			si: si + 1;
		}

		local Column is col: Column(gapPt: 8.0);
		col:setPaddingPt(top: 6.0, right: 10.0, bottom: 8.0, left: 6.0);
		col:addChild(child: Label(text: 'Background · ' . mat:name, bold: true));
		local Array of Node is typeCells: Array();
		addFormRow(cells: typeCells, label: 'Fill Type:', ctrl: makeSelectCtrl(
			options: Array(['Solid / Color', 'Linear', 'Radial', 'Grain', 'Voronoi', 'Clouds', 'Noise', 'Perlin']),
			selectedIdx: fillModeIdx,
			onUpdate: local Function(Int is idx){
				if { idx >= 0 && idx < fillModes:length() } then {
					local FillMode is m: fillModes:get(index: idx);
					local Color is ca: mat:background:fill:baseColorA();
					local Color is cb: mat:background:fill:baseColorB();
					if { ca:toArgb() == cb:toArgb() } then { cb: ca:darken(amount: 0.25); }
					local Fill is nextDef: PatternFill(mode: m, colorA: ca, colorB: cb) as Fill;
					if { m == FillMode:SOLID } then {
						nextDef: ColorFill(colorA: ca, colorB: cb, mix: 0.0) as Fill;
					}
					mat:background:fill: nextDef:toFillStyle();
					rebuildFillProps(propsCol: propsCol, fillDef: nextDef, mat: mat);
				}
			}
		));
		col:addChild(child: makeFormGrid(cells: typeCells));
		col:addChild(child: propsCol);
		local Array of Node is blendCells: Array();
		addFormRow(cells: blendCells, label: 'Blend Mode:', ctrl: makeSelectCtrl(
			options: Array(['None', 'Normal', 'Multiply', 'Screen', 'Overlay']),
			selectedIdx: modeIdx,
			onUpdate: local Function(Int is idx){
				if { idx >= 0 && idx < modes:length() } then { mat:background:blendMode: modes:get(index: idx); }
			}
		));
		addFormRow(cells: blendCells, label: 'Blend Shape:', ctrl: makeSelectCtrl(
			options: Array(['Uniform', 'Linear', 'Radial']),
			selectedIdx: shapeIdx,
			onUpdate: local Function(Int is idx){
				if { idx >= 0 && idx < shapes:length() } then { mat:background:blendShape: shapes:get(index: idx); }
			}
		));
		addFormRow(
			cells: blendCells,
			label: 'Opacity:',
			ctrl: makeFloatCtrl(val: mat:background:opacity, minVal: 0.0, maxVal: 1.0, step: 0.05, onUpdate: local Function(Float is v){
				mat:background:opacity: v;
			})
		);
		addFormRow(
			cells: blendCells,
			label: 'End Opacity:',
			ctrl: makeFloatCtrl(val: mat:background:endOpacity, minVal: 0.0, maxVal: 1.0, step: 0.05, onUpdate: local Function(Float is v){
				mat:background:endOpacity: v;
			})
		);
		addFormRow(
			cells: blendCells,
			label: 'Angle Deg:',
			ctrl: makeFloatCtrl(val: mat:background:angleDeg, minVal: 0.0, maxVal: 360.0, step: 5.0, onUpdate: local Function(Float is v){
				mat:background:angleDeg: v;
			})
		);
		addFormRow(
			cells: blendCells,
			label: 'Smooth:',
			ctrl: makeFloatCtrl(val: mat:background:smooth, minVal: 0.0, maxVal: 1.0, step: 0.05, onUpdate: local Function(Float is v){
				mat:background:smooth: v;
			})
		);
		addFormRow(cells: blendCells, label: 'Inherit Fill:', ctrl: makeSwitchCtrl(checked: mat:background:inheritFill, onUpdate: local Function(Boolean is next){
			mat:background:inheritFill: next;
		}));
		col:addChild(child: Accordion(
			title: 'Material Blending',
			expanded: false,
			child: makeFormGrid(cells: blendCells),
			onToggle: local Function(Boolean is _e){ onChange(); }
		));
		return ScrollView(child: col, horizontal: true, showEndCaps: true, showJumpButtons: true);
	}

	local Function of Node is buildEdgeEditor(){
		local Material is mat: material;
		local Array of StrokeStyle is styles: Array([
			StrokeStyle:NONE,
			StrokeStyle:SINGLE,
			StrokeStyle:DOUBLE,
			StrokeStyle:BEVEL,
			StrokeStyle:GROOVE,
			StrokeStyle:INSET,
			StrokeStyle:OUTSET
		]);
		local Int is styleIdx: 0;
		local Int is i: 0;
		while { i < styles:length() } {
			if { styles:get(index: i) == mat:edge:style } then { styleIdx: i; }
			i: i + 1;
		}

		local Column is col: Column(gapPt: 8.0);
		col:setPaddingPt(top: 6.0, right: 10.0, bottom: 8.0, left: 6.0);
		col:addChild(child: Label(text: 'Edge · ' . mat:name, bold: true));
		local Float is thickMax: if({ textPreview }, { 3.0 }, { 8.0 });
		local Float is thickStep: if({ textPreview }, { 0.05 }, { 0.25 });
		local Float is radMax: if({ textPreview }, { 8.0 }, { 24.0 });
		local Float is radStep: if({ textPreview }, { 0.1 }, { 0.5 });

		local Color is initSecCol: if({ mat:edge:hasSecondaryColor &&
			mat:edge:secondaryColor:alpha() > 0 }, { mat:edge:secondaryColor }, { Color(r: 90, g: 110, b: 140) });
		local ColorSwatchDropdown is primColorDd: ColorSwatchDropdown(
			color: mat:edge:color,
			linearPicker: compactColorPicker,
			compactPicker: compactColorPicker,
			showAlpha: true,
			onChange: local Function(Color is next){
				mat:edge:color: next;
				onChange();
			}
		);
		local ColorSwatchDropdown is secColorDd: ColorSwatchDropdown(
			color: initSecCol,
			linearPicker: compactColorPicker,
			compactPicker: compactColorPicker,
			showAlpha: true,
			onChange: local Function(Color is next){
				mat:edge:secondaryColor: next;
				mat:edge:hasSecondaryColor: true;
				onChange();
			}
		);
		local Switch is secSwitch: Switch(checked: mat:edge:hasSecondaryColor, onChange: local Function(Boolean is next){
			mat:edge:hasSecondaryColor: next;
			if { next && mat:edge:secondaryColor:alpha() == 0 } then {
				mat:edge:secondaryColor: initSecCol;
			}
			onChange();
		});
		local Array of Node is edgeCells: Array();
		addFormRow(cells: edgeCells, label: 'Style:', ctrl: makeSelectCtrl(
			options: Array(['None', 'Single', 'Double', 'Bevel', 'Groove', 'Inset', 'Outset']),
			selectedIdx: styleIdx,
			onUpdate: local Function(Int is idx){
				if { idx >= 0 && idx < styles:length() } then { mat:edge:style: styles:get(index: idx); }
			}
		));
		addFormRow(
			cells: edgeCells,
			label: 'Thickness Pt:',
			ctrl: makeFloatCtrl(val: mat:edge:thicknessPt, minVal: 0.0, maxVal: thickMax, step: thickStep, onUpdate: local Function(Float is v){
				mat:edge:thicknessPt: v;
				if { v > 0.0 && mat:edge:style == StrokeStyle:NONE } then { mat:edge:style: StrokeStyle:SINGLE; }
			})
		);
		addFormRow(cells: edgeCells, label: 'Primary Color:', ctrl: primColorDd);
		addFormRow(cells: edgeCells, label: 'Secondary Color:', ctrl: Row(children: Array([secColorDd, secSwitch]), gapPt: 8.0));
		addFormRow(
			cells: edgeCells,
			label: 'Corner Radius Pt:',
			ctrl: makeFloatCtrl(val: mat:edge:cornerRadiusPt, minVal: 0.0, maxVal: radMax, step: radStep, onUpdate: local Function(Float is v){
				mat:edge:cornerRadiusPt: v;
			})
		);
		addFormRow(
			cells: edgeCells,
			label: 'Inherit From Anchor:',
			ctrl: makeSwitchCtrl(checked: mat:edge:inheritFromAnchor, onUpdate: local Function(Boolean is next){
				mat:edge:inheritFromAnchor: next;
			})
		);
		col:addChild(child: makeFormGrid(cells: edgeCells));
		return ScrollView(child: col, horizontal: true, showEndCaps: true, showJumpButtons: true);
	}

	local Function of Node is buildLayerEditor(){
		local Material is mat: material;
		local Column is col: Column(gapPt: 8.0);
		col:setPaddingPt(top: 6.0, right: 10.0, bottom: 8.0, left: 6.0);
		col:addChild(child: Label(text: 'Layer · ' . mat:name, bold: true));

		local Float is blurMax: if({ textPreview }, { 6.0 }, { 24.0 });
		local Float is blurStep: if({ textPreview }, { 0.1 }, { 0.5 });
		local Float is offMax: if({ textPreview }, { 4.0 }, { 16.0 });
		local Float is offStep: if({ textPreview }, { 0.1 }, { 0.5 });
		local Float is spreadMax: if({ textPreview }, { 4.0 }, { 16.0 });

		col:addChild(child: Label(text: 'Drop Shadow', bold: true));
		local Array of Node is dsCells: Array();
		addFormRow(
			cells: dsCells,
			label: 'Shadow Blur Pt:',
			ctrl: makeFloatCtrl(val: mat:layer:shadowBlurPt, minVal: 0.0, maxVal: blurMax, step: blurStep, onUpdate: local Function(Float is v){
				mat:layer:shadowBlurPt: v;
			})
		);
		addFormRow(
			cells: dsCells,
			label: 'Shadow Grow Pt:',
			ctrl: makeFloatCtrl(val: mat:layer:shadowGrowPt, minVal: 0.0 - spreadMax, maxVal: spreadMax, step: blurStep, onUpdate: local Function(Float is v){
				mat:layer:shadowGrowPt: v;
			})
		);
		addFormRow(
			cells: dsCells,
			label: 'Shadow Offset X:',
			ctrl: makeFloatCtrl(val: mat:layer:shadowOffsetXPt, minVal: 0.0 - offMax, maxVal: offMax, step: offStep, onUpdate: local Function(Float is v){
				mat:layer:shadowOffsetXPt: v;
			})
		);
		addFormRow(
			cells: dsCells,
			label: 'Shadow Offset Y:',
			ctrl: makeFloatCtrl(val: mat:layer:shadowOffsetYPt, minVal: 0.0 - offMax, maxVal: offMax, step: offStep, onUpdate: local Function(Float is v){
				mat:layer:shadowOffsetYPt: v;
			})
		);
		addFormRow(cells: dsCells, label: 'Shadow Color:', ctrl: makeColorCtrl(col: mat:layer:shadowColor, onUpdate: local Function(Color is next){
			mat:layer:shadowColor: next;
		}));
		col:addChild(child: makeFormGrid(cells: dsCells));

		col:addChild(child: Label(text: 'Inner Shadow', bold: true));
		local Array of Node is isCells: Array();
		addFormRow(
			cells: isCells,
			label: 'Inner Blur Pt:',
			ctrl: makeFloatCtrl(val: mat:layer:innerShadowBlurPt, minVal: 0.0, maxVal: blurMax, step: blurStep, onUpdate: local Function(Float is v){
				mat:layer:innerShadowBlurPt: v;
			})
		);
		addFormRow(
			cells: isCells,
			label: 'Inner Offset X:',
			ctrl: makeFloatCtrl(val: mat:layer:innerShadowOffsetXPt, minVal: 0.0 - offMax, maxVal: offMax, step: offStep, onUpdate: local Function(Float is v){
				mat:layer:innerShadowOffsetXPt: v;
			})
		);
		addFormRow(
			cells: isCells,
			label: 'Inner Offset Y:',
			ctrl: makeFloatCtrl(val: mat:layer:innerShadowOffsetYPt, minVal: 0.0 - offMax, maxVal: offMax, step: offStep, onUpdate: local Function(Float is v){
				mat:layer:innerShadowOffsetYPt: v;
			})
		);
		addFormRow(cells: isCells, label: 'Inner Color:', ctrl: makeColorCtrl(col: mat:layer:innerShadowColor, onUpdate: local Function(Color is next){
			mat:layer:innerShadowColor: next;
		}));
		col:addChild(child: makeFormGrid(cells: isCells));

		col:addChild(child: Label(text: 'Outer Glow', bold: true));
		local Array of Node is ogCells: Array();
		addFormRow(
			cells: ogCells,
			label: 'Glow Blur Pt:',
			ctrl: makeFloatCtrl(val: mat:layer:glowBlurPt, minVal: 0.0, maxVal: blurMax, step: blurStep, onUpdate: local Function(Float is v){
				mat:layer:glowBlurPt: v;
				if { v > 0.0 && mat:layer:glowColor:alpha() == 0 } then { mat:layer:glowColor: Color(r: 100, g: 160, b: 255, a: 140); }
			})
		);
		addFormRow(
			cells: ogCells,
			label: 'Glow Spread Pt:',
			ctrl: makeFloatCtrl(val: mat:layer:glowSpreadPt, minVal: 0.0, maxVal: spreadMax, step: blurStep, onUpdate: local Function(Float is v){
				mat:layer:glowSpreadPt: v;
			})
		);
		addFormRow(cells: ogCells, label: 'Glow Color:', ctrl: makeColorCtrl(col: mat:layer:glowColor, onUpdate: local Function(Color is next){
			mat:layer:glowColor: next;
		}));
		col:addChild(child: makeFormGrid(cells: ogCells));

		col:addChild(child: Label(text: 'Inner Glow', bold: true));
		local Array of Node is igCells: Array();
		addFormRow(
			cells: igCells,
			label: 'Inner Glow Blur:',
			ctrl: makeFloatCtrl(val: mat:layer:innerGlowBlurPt, minVal: 0.0, maxVal: blurMax, step: blurStep, onUpdate: local Function(Float is v){
				mat:layer:innerGlowBlurPt: v;
			})
		);
		addFormRow(cells: igCells, label: 'Inner Glow Color:', ctrl: makeColorCtrl(col: mat:layer:innerGlowColor, onUpdate: local Function(Color is next){
			mat:layer:innerGlowColor: next;
		}));
		addFormRow(
			cells: igCells,
			label: 'Inherit From Anchor:',
			ctrl: makeSwitchCtrl(checked: mat:layer:inheritFromAnchor, onUpdate: local Function(Boolean is next){
				mat:layer:inheritFromAnchor: next;
			})
		);
		col:addChild(child: makeFormGrid(cells: igCells));
		return ScrollView(child: col, horizontal: true, showEndCaps: true, showJumpButtons: true);
	}

	local Function of Node is buildAnchorEditor(){
		local Material is mat: material;
		local Column is col: Column(gapPt: 8.0);
		col:setPaddingPt(top: 6.0, right: 10.0, bottom: 8.0, left: 6.0);
		col:addChild(child: Label(text: 'Anchor · ' . mat:name, bold: true));

		local String is curAnchor: if({ mat:hasAnchor() }, { mat:anchorMaterial():name }, { 'None' });
		local Label is statusLbl: Label(text: 'Current Anchor: ' . curAnchor, muted: true);
		col:addChild(child: statusLbl);

		if { anchorChoices:length() > 0 } then {
			local Array of String is optNames: Array(['(None)']);
			local Int is selIdx: 0;
			local Int is i: 0;
			while { i < anchorChoices:length() } {
				local Material is cand: anchorChoices:get(index: i);
				optNames:add(item: cand:name);
				if { mat:hasAnchor() && cand:name == mat:anchorMaterial():name } then {
					selIdx: i + 1;
				}
				i: i + 1;
			}
			local Array of Node is ancCells: Array();
			addFormRow(cells: ancCells, label: 'Anchor Material:', ctrl: makeSelectCtrl(
				options: optNames,
				selectedIdx: selIdx,
				onUpdate: local Function(Int is idx){
					if { idx == 0 } then {
						mat:clearAnchor();
						statusLbl:setText(next: 'Current Anchor: None');
					} else {
						local Material is chosen: anchorChoices:get(index: idx - 1);
						mat:setAnchor(anchor: chosen);
						statusLbl:setText(next: 'Current Anchor: ' . chosen:name);
					}
				}
			));
			col:addChild(child: makeFormGrid(cells: ancCells));
		} else {
			col:addChild(child: Button(label: 'Clear Anchor', onClick: local Function(){
				mat:clearAnchor();
				statusLbl:setText(next: 'Current Anchor: None');
				onChange();
			}));
		}
		return ScrollView(child: col, horizontal: true, showEndCaps: true, showJumpButtons: true);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		return splitRow:measure(c: c);
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		splitRow:arrange(bounds: bounds);
	}
}
