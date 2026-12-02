#! Package suitshowcase:view
#! 3D & Vulkan view: embedded offscreen Vulkan 3D viewports (spinning cube + sphere-in-cube) with live material & rotation controls.

Class is VulkanView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', Color],
		['base', 'suit', 'layout', [Node, Row, Column, Padding]],
		['base', 'scrap', [Label, Slider, Panel, ColorSwatchDropdown, ScrollView, VulkanViewport]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local VulkanViewport is cubeView: VulkanViewport(
			widthPt: 200.0,
			heightPt: 200.0,
			sphereInCube: false,
			speedMult: vm:speedMult,
			tooltip: 'Spinning Vulkan 3D cube (transparent background)'
		);

		local Color is initSphereCol: Color(r: 175, g: 178, b: 184);
		local VulkanViewport is sphereCubeView: VulkanViewport(
			widthPt: 200.0,
			heightPt: 200.0,
			sphereInCube: true,
			sphereColor: initSphereCol,
			tooltip: 'Gray sphere inside inward-facing colored Vulkan cube room'
		);

		local Slider is speedSlider: Slider(
			minVal: 0.2,
			maxVal: 4.0,
			value: vm:speedMult,
			step: 0.1,
			onChange: local Function(Float is v){
				vm:speedMult: v;
				cubeView:speedMult: v;
				vm:requestRedraw();
			}
		);

		local ColorSwatchDropdown is sphereColorPicker: ColorSwatchDropdown(
			color: initSphereCol,
			onChange: local Function(Color is nextCol){
				sphereCubeView:setSphereColor(next: nextCol);
				vm:requestRedraw();
			}
		);

		local Label is specLbl: Label(text: '55%', muted: true);
		local Slider is specSlider: Slider(
			minVal: 0.0,
			maxVal: 100.0,
			value: 55.0,
			step: 1.0,
			onChange: local Function(Float is v){
				sphereCubeView:setSpecularity(next: v / 100.0);
				specLbl:setText(next: ((v as Int) as String) . '%');
				vm:requestRedraw();
			}
		);

		local Label is reflLbl: Label(text: '25%', muted: true);
		local Slider is reflSlider: Slider(
			minVal: 0.0,
			maxVal: 100.0,
			value: 25.0,
			step: 1.0,
			onChange: local Function(Float is v){
				sphereCubeView:setReflectivity(next: v / 100.0);
				reflLbl:setText(next: ((v as Int) as String) . '%');
				vm:requestRedraw();
			}
		);

		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: '3D & Vulkan (Offscreen Viewports)', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Offscreen Vulkan 3D viewports composited over Suit2 panels with transparent backgrounds.', muted: true),
						Row(
							children: Array([
								Column(gapPt: 6.0, children: Array([
									Label(text: 'Spinning 3D Cube', bold: true),
									Panel(child: cubeView),
									Row(children: Array([Label(text: 'Speed:'), speedSlider]), gapPt: 8.0, flexFlags: Array([false, true]))
								])),
								Column(gapPt: 6.0, children: Array([
									Label(text: 'Sphere in Colored Cube Room', bold: true),
									Panel(child: sphereCubeView),
									Row(children: Array([Label(text: 'Sphere Color:'), sphereColorPicker]), gapPt: 8.0),
									Row(children: Array([Label(text: 'Specularity:'), specSlider, specLbl]), gapPt: 8.0, flexFlags: Array([false, true, false])),
									Row(children: Array([Label(text: 'Reflectivity:'), reflSlider, reflLbl]), gapPt: 8.0, flexFlags: Array([false, true, false]))
								]))
							]),
							gapPt: 16.0
						)
					])
				)
			),
			horizontal: true,
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
