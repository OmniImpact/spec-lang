#! Package base:suit
#! Three-layer compositor: Layer 1 (2D UI), Layer 2 (offscreen Vulkan 3D), Layer 3 (lightweight 2D HUD overlay).

Class is LayerCompositor{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', SuitCanvas],
		['base', 'suit', LayerBuffer]
	];

	LayerBuffer is uiLayer: LayerBuffer(transparent: false);
	LayerBuffer is vulkanLayer: LayerBuffer(visible: false, transparent: false);
	LayerBuffer is overlayLayer: LayerBuffer(visible: false, transparent: true);

	local Int is lastUiGen: -1;
	local Int is lastVkGen: -1;
	local Int is lastOvGen: -1;
	local Int is lastW: -1;
	local Int is lastH: -1;
	local Boolean is lastVkVis: false;
	local Boolean is lastOvVis: false;

	## Initializes a new [LayerCompositor] instance.
	replace Function is init(){
		:uiLayer: LayerBuffer(transparent: false);
		:vulkanLayer: LayerBuffer(visible: false, transparent: false);
		:overlayLayer: LayerBuffer(visible: false, transparent: true);
	}

	## Composites visible layers in order (UI -> Vulkan -> Overlay) into [target].
	## Returns `true` if any layer changed since the previous composite (or [force] is `true`).
	Function of Boolean is composite(SuitCanvas is target, Boolean is force: false){
		local Int is ug: :uiLayer:currentGeneration();
		local Int is vg: :vulkanLayer:currentGeneration();
		local Int is og: :overlayLayer:currentGeneration();
		local Boolean is vv: :vulkanLayer:visible;
		local Boolean is ov: :overlayLayer:visible;
		local Int is tw: target:width;
		local Int is th: target:height;

		if({ !force && ug == :lastUiGen && vg == :lastVkGen && og == :lastOvGen && vv == :lastVkVis && ov == :lastOvVis && tw == :lastW && th == :lastH }, {
			return false;
		});

		:uiLayer:compositeInto(dst: target);
		if({ vv }, {
			:vulkanLayer:compositeInto(dst: target);
		});
		if({ ov }, {
			:overlayLayer:compositeInto(dst: target);
		});

		:lastUiGen: ug;
		:lastVkGen: vg;
		:lastOvGen: og;
		:lastVkVis: vv;
		:lastOvVis: ov;
		:lastW: tw;
		:lastH: th;
		return true;
	}

	## Releases all layer buffers.
	Function is dispose(){
		:uiLayer:dispose();
		:vulkanLayer:dispose();
		:overlayLayer:dispose();
	}
}
