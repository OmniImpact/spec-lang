#! Package suitshowcase:view
#! 3D & Vulkan view: embedded offscreen Vulkan 3D viewports (spinning cube + sphere-in-cube) with live material & rotation controls.

Class of SuitView is VulkanView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'fabric', Color],
		['base', 'stitch', SuitView],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is buildCubeCard(ShowcaseViewModel is vm){
		Column(gapPt: 6.0, children: Array([
			Label(text: 'Spinning 3D Cube', bold: true),
			Panel(
				child: VulkanViewport(
					widthPt: 200.0,
					heightPt: 200.0,
					sphereInCube: false,
					speedMult: vm:speedMult,
					tooltip: 'Spinning Vulkan 3D cube (transparent background)'
				)
			),
			Row(
				children: Array([
					Label(text: 'Speed:'),
					Slider(
						minVal: 0.2,
						maxVal: 4.0,
						value: vm:speedMult,
						step: 0.1,
						onChange: local Function(Float is v){ vm:setSpeedMult(v: v); }
					)
				]),
				gapPt: 8.0,
				flexFlags: Array([false, true])
			)
		]))
	}

	held Function of Node is buildSphereCard(ShowcaseViewModel is vm){
		local Color is initSphereCol: Color(r: 175, g: 178, b: 184);
		local VulkanViewport is sphereCubeView: VulkanViewport(
			widthPt: 200.0,
			heightPt: 200.0,
			sphereInCube: true,
			sphereColor: initSphereCol,
			tooltip: 'Gray sphere inside inward-facing colored Vulkan cube room'
		);
		local TextEmitter is specEm: TextEmitter(initial: '55%');
		local TextEmitter is reflEm: TextEmitter(initial: '25%');

		Column(gapPt: 6.0, children: Array([
			Label(text: 'Sphere in Colored Cube Room', bold: true),
			Panel(child: sphereCubeView),
			Row(
				children: Array([
					Label(text: 'Sphere Color:'),
					ColorSwatchDropdown(
						color: initSphereCol,
						onChange: local Function(Color is nextCol){
							sphereCubeView:setSphereColor(next: nextCol);
							vm:requestRedraw();
						}
					)
				]),
				gapPt: 8.0
			),
			Row(
				children: Array([
					Label(text: 'Specularity:'),
					Slider(
						minVal: 0.0,
						maxVal: 100.0,
						value: 55.0,
						step: 1.0,
						onChange: local Function(Float is v){
							sphereCubeView:setSpecularity(next: v / 100.0);
							specEm:emit(value: ((v as Int) as String) . '%');
						}
					),
					Label(text: specEm, muted: true)
				]),
				gapPt: 8.0,
				flexFlags: Array([false, true, false])
			),
			Row(
				children: Array([
					Label(text: 'Reflectivity:'),
					Slider(
						minVal: 0.0,
						maxVal: 100.0,
						value: 25.0,
						step: 1.0,
						onChange: local Function(Float is v){
							sphereCubeView:setReflectivity(next: v / 100.0);
							reflEm:emit(value: ((v as Int) as String) . '%');
						}
					),
					Label(text: reflEm, muted: true)
				]),
				gapPt: 8.0,
				flexFlags: Array([false, true, false])
			)
		]))
	}

	held Function of Node is build(ShowcaseViewModel is vm){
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
								VulkanView:buildCubeCard(vm: vm),
								VulkanView:buildSphereCard(vm: vm)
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
