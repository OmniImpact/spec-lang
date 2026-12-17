#! Package suitshowcase:view
#! 3D & Vulkan view: embedded offscreen Vulkan 3D viewports (spinning cube + sphere-in-cube) with live material & rotation controls.

Class of SuitView is VulkanView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['suitshowcase', 'coordinator', 'interfaces', IVulkanCoordinator]
	];

	held Function of Node is buildCubeCard(IVulkanCoordinator is coord){
		Column(gapPt: 6.0, children: Array([
			Label(text: 'Spinning 3D Cube', bold: true),
			Panel(
				child: VulkanViewport(
					widthPt: 200.0,
					heightPt: 200.0,
					sphereInCube: false,
					speedMult: coord:speedMult(),
					tooltip: 'Spinning Vulkan 3D cube (transparent background)'
				)
			),
			Row(
				children: Array([
					Label(text: 'Speed:'),
					Slider(
						minVal: 0.2,
						maxVal: 4.0,
						value: coord:speedMult(),
						step: 0.1,
						onChange: coord:setSpeedMult
					)
				]),
				gapPt: 8.0,
				flexFlags: Array([false, true])
			)
		]))
	}

	held Function of Node is buildSphereCard(IVulkanCoordinator is coord){
		local VulkanViewport is sphereCubeView: (
			widthPt: 200.0,
			heightPt: 200.0,
			sphereInCube: true,
			sphereColor: coord:initialSphereColor(),
			specularity: coord:specularity(),
			reflectivity: coord:reflectivity(),
			tooltip: 'Gray sphere inside inward-facing colored Vulkan cube room'
		);

		Column(gapPt: 6.0, children: Array([
			Label(text: 'Sphere in Colored Cube Room', bold: true),
			Panel(child: sphereCubeView),
			Row(
				children: Array([
					Label(text: 'Sphere Color:'),
					ColorSwatchDropdown(
						color: coord:initialSphereColor(),
						onChange: sphereCubeView:setSphereColor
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
						onChange: coord:setSpecularity
					),
					Label(text: coord:specularityText(), muted: true)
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
						onChange: coord:setReflectivity
					),
					Label(text: coord:reflectivityText(), muted: true)
				]),
				gapPt: 8.0,
				flexFlags: Array([false, true, false])
			)
		]))
	}

	held Function of Node is build(IVulkanCoordinator is coord){
		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: '3D & Vulkan (Offscreen Viewports)', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Offscreen Vulkan 3D viewports composited over Suit panels with transparent backgrounds.', muted: true),
						Row(
							children: Array([
								VulkanView:buildCubeCard(coord: coord),
								VulkanView:buildSphereCard(coord: coord)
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
