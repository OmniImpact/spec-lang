#! Package base:sys
#! Pure-Spec Vulkan rendering wrapper backed by `base:sys:vulkan:VkContext` and `DynLib`.

Class is Vulkan{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', CStructBuf],
		['base', 'sys', 'vulkan', VkContext]
	];

	VkContext is ctx: ();

	## Creates a Vulkan context attached to native [displayHandle] and [surfaceHandle].
	Function of Boolean is create(
		Int is displayHandle,
		Int is surfaceHandle,
		Int is width,
		Int is height,
		Int is vertSpvAddr,
		Int is vertSpvBytes,
		Int is fragSpvAddr,
		Int is fragSpvBytes
	){
		return ctx:create(
			displayHandle: displayHandle,
			surfaceHandle: surfaceHandle,
			width: width,
			height: height,
			vertSpvPtr: vertSpvAddr,
			vertSpvBytes: vertSpvBytes,
			fragSpvPtr: fragSpvAddr,
			fragSpvBytes: fragSpvBytes
		);
	}

	## Creates a headless offscreen Vulkan context with optional hardware MSAA ([samples]: `1` or `4`).
	Function of Boolean is createOffscreen(
		Int is width,
		Int is height,
		Int is vertSpvAddr,
		Int is vertSpvBytes,
		Int is fragSpvAddr,
		Int is fragSpvBytes,
		Int is samples: 1
	){
		return ctx:create(
			displayHandle: 0,
			surfaceHandle: 0,
			width: width,
			height: height,
			vertSpvPtr: vertSpvAddr,
			vertSpvBytes: vertSpvBytes,
			fragSpvPtr: fragSpvAddr,
			fragSpvBytes: fragSpvBytes,
			samples: samples
		);
	}

	## Uploads vertex and index buffers for the active mesh.
	Function of Boolean is setMesh(Int is vertAddr, Int is vertBytes, Int is idxAddr, Int is idxBytes, Int is idxCount){
		return ctx:setMesh(vertPtr: vertAddr, vertBytes: vertBytes, idxPtr: idxAddr, idxBytes: idxBytes, idxCount: idxCount);
	}

	## Renders a frame with the given 64-byte column-major `mat4` push constant at [mvpF32Addr].
	Function of Boolean is render(Int is mvpF32Addr, Int is width, Int is height){
		return ctx:render(mvpPtr: mvpF32Addr, w: width, h: height);
	}

	## Uploads vertex and index buffers for a secondary translucent mesh (offscreen mode).
	Function of Boolean is setBlendMesh(Int is vertAddr, Int is vertBytes, Int is idxAddr, Int is idxBytes, Int is idxCount){
		return ctx:setBlendMesh(vertPtr: vertAddr, vertBytes: vertBytes, idxPtr: idxAddr, idxBytes: idxBytes, idxCount: idxCount);
	}

	## Uploads a 24-byte/vertex (`xyz + rgb`) vertex buffer for 3D line-list primitives (pass `0` to clear).
	Function of Boolean is setLines(Int is vertAddr, Int is vertBytes, Int is vertCount){
		return ctx:setLines(vertPtr: vertAddr, vertBytes: vertBytes, vertCount: vertCount);
	}

	## Uploads a 24-byte/vertex (`xyz + rgb`) vertex buffer for always-on-top 3D overlay lines (pass `0` to clear).
	Function of Boolean is setOverlayLines(Int is vertAddr, Int is vertBytes, Int is vertCount){
		return ctx:setOverlayLines(vertPtr: vertAddr, vertBytes: vertBytes, vertCount: vertCount);
	}

	## Sets the alpha opacity (`0.0..1.0`) for always-on-top overlay lines when an alpha shader is active.
	Function of Boolean is setOverlayLineAlpha(Float is alpha){
		return ctx:setOverlayLineAlpha(alpha: alpha);
	}

	## Replaces the overlay line fragment shader (e.g. `ShaderPresets:colorAlpha()`) for translucent grid lines.
	Function of Boolean is setOverlayLineShader(Int is fragSpvAddr, Int is fragSpvBytes){
		return ctx:setOverlayLineShader(fragSpvPtr: fragSpvAddr, fragSpvBytes: fragSpvBytes);
	}

	## Configures the 3D alpha-blended translucent triangle pipeline (`ShaderPresets:colorRgba()`).
	Function of Boolean is setTranslucentPipeline(Int is vertSpvAddr, Int is vertSpvBytes, Int is fragSpvAddr, Int is fragSpvBytes){
		return ctx:setTranslucentPipeline(
			vertSpvPtr: vertSpvAddr, vertSpvBytes: vertSpvBytes, fragSpvPtr: fragSpvAddr, fragSpvBytes: fragSpvBytes
		);
	}

	## Uploads 28-byte/vertex (`xyz + rgba`) buffers for alpha-blended 3D triangles (pass `0` to clear).
	Function of Boolean is setTranslucentMesh(Int is vertAddr, Int is vertBytes, Int is idxAddr, Int is idxBytes, Int is idxCount){
		return ctx:setTranslucentMesh(
			vertPtr: vertAddr, vertBytes: vertBytes, idxPtr: idxAddr, idxBytes: idxBytes, idxCount: idxCount
		);
	}

	## Uploads vertex and index buffers for selected-object GPU silhouette masking (pass `0` to clear).
	Function of Boolean is setSelectionMesh(Int is vertAddr, Int is vertBytes, Int is idxAddr, Int is idxBytes, Int is idxCount){
		return ctx:setSelectionMesh(vertPtr: vertAddr, vertBytes: vertBytes, idxPtr: idxAddr, idxBytes: idxBytes, idxCount: idxCount);
	}

	## Sets the RGBA accent color and pixel radius for the GPU selection outer-edge outline pass.
	Function of Boolean is setSelectionOutline(Float is r, Float is g, Float is b, Float is a: 1.0, Float is radiusPx: 1.8){
		return ctx:setSelectionOutline(r: r, g: g, b: b, a: a, radiusPx: radiusPx);
	}

	## Configures the GPU selection mask and fullscreen outer-edge outline shader pipeline.
	Function of Boolean is setEdgeOutlinePipeline(Int is vertSpvAddr, Int is vertSpvBytes, Int is fragSpvAddr, Int is fragSpvBytes){
		return ctx:setEdgeOutlinePipeline(
			vertSpvPtr: vertSpvAddr, vertSpvBytes: vertSpvBytes,
			fragSpvPtr: fragSpvAddr, fragSpvBytes: fragSpvBytes
		);
	}

	## Renders an offscreen frame and copies BGRA8 pixels to [outPixelsAddr].
	Function of Boolean is renderToPixels(Int is mvpF32Addr, Int is outPixelsAddr, Int is width, Int is height){
		return ctx:renderToPixels(mvpPtr: mvpF32Addr, outBgraPtr: outPixelsAddr, w: width, h: height);
	}

	## Uploads an ARGB8888 2D overlay buffer at [pixelsAddr] to composite over the 3D scene.
	Function of Boolean is setOverlay(Int is pixelsAddr, Int is width, Int is height){
		return ctx:setOverlay(pixelsAddr: pixelsAddr, w: width, h: height);
	}

	## Constrains the 3D render viewport and scissor to ([x], [y], [w], [h]).
	Function of Boolean is setViewport(Int is x, Int is y, Int is w, Int is h){
		return ctx:setViewport(x: x, y: y, w: w, h: h);
	}

	## Configures the 2D overlay pipeline from Spec-built SPIR-V shaders and fullscreen quad vertices.
	Function of Boolean is setOverlayPipeline(
		Int is vertSpvAddr,
		Int is vertSpvBytes,
		Int is fragSpvAddr,
		Int is fragSpvBytes,
		Int is quadAddr,
		Int is quadBytes
	){
		return ctx:setOverlayPipeline(
			vertSpvPtr: vertSpvAddr,
			vertSpvBytes: vertSpvBytes,
			fragSpvPtr: fragSpvAddr,
			fragSpvBytes: fragSpvBytes,
			quadPtr: quadAddr,
			quadBytes: quadBytes
		);
	}

	## Sets the 3D renderpass background clear color.
	Function of Boolean is setClearColor(Float is r, Float is g, Float is b, Float is a: 1.0){
		return ctx:setClearColor(r: r, g: g, b: b, a: a);
	}

	## Destroys the Vulkan context and releases GPU resources.
	Function is shutdown(){
		ctx:destroy();
	}

	## Returns `true` if a Vulkan context is active.
	Function of Boolean is isCreated(){
		return ctx:active;
	}

	## Configures the two-pass 3D falloff-grid line pipelines (visible + occluded show-through).
	Function of Boolean is setGridFalloffPipeline(Int is vertSpvAddr, Int is vertSpvBytes, Int is fragSpvAddr, Int is fragSpvBytes){
		return ctx:setGridFalloffPipeline(
			vertSpvPtr: vertSpvAddr, vertSpvBytes: vertSpvBytes,
			fragSpvPtr: fragSpvAddr, fragSpvBytes: fragSpvBytes
		);
	}

	## Updates the 3D falloff-grid fragment shader parameters (camera-depth band, radial fade, and occluded alpha scale).
	Function is setGridFalloffParams(
		Float is eyeX, Float is eyeY, Float is eyeZ, Float is bandDepth,
		Float is fwdX, Float is fwdY, Float is fwdZ, Float is invNear,
		Float is focusX, Float is focusY, Float is focusZ, Float is invFar,
		Float is alphaScale, Float is invRadSq, Float is occludedScale: 0.28
	){
		ctx:setGridFalloffParams(
			eyeX: eyeX, eyeY: eyeY, eyeZ: eyeZ, bandDepth: bandDepth,
			fwdX: fwdX, fwdY: fwdY, fwdZ: fwdZ, invNear: invNear,
			focusX: focusX, focusY: focusY, focusZ: focusZ, invFar: invFar,
			alphaScale: alphaScale, invRadSq: invRadSq, occludedScale: occludedScale
		);
	}

	## Returns the last Vulkan error message, or `''`.
	Function of String is lastError(){
		return ctx:lastError();
	}

	## Packs a Spec `Float` (`f64`) as IEEE-754 `f32` at [dstAddr] + [byteOffset].
	Function is packF32(Int is dstAddr, Int is byteOffset, Float is val){
		CStructBuf:packF32At(dstAddr: dstAddr, byteOffset: byteOffset, val: val);
	}
}
