#! Package base:fabric
#! Per-node animation channels (slide, scale, opacity, brightness, saturation, hover, press).

Class is AnimState{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', AnimTrack],
		['base', 'fabric', AnimEasing]
	];

	AnimTrack is offsetX: AnimTrack(initial: 0.0);
	AnimTrack is offsetY: AnimTrack(initial: 0.0);
	AnimTrack is scaleX: AnimTrack(initial: 1.0);
	AnimTrack is scaleY: AnimTrack(initial: 1.0);
	AnimTrack is opacity: AnimTrack(initial: 1.0);
	AnimTrack is brightness: AnimTrack(initial: 0.0);
	AnimTrack is saturation: AnimTrack(initial: 0.0);
	AnimTrack is hoverT: AnimTrack(initial: 0.0);
	AnimTrack is pressT: AnimTrack(initial: 0.0);

	## Returns `true` when is active.
	Function of Boolean is isActive(){
		return offsetX:active || offsetY:active || scaleX:active || scaleY:active || opacity:active || brightness:active || saturation:active || hoverT:active || pressT:active;
	}

	## Returns `true` when has transform.
	Function of Boolean is hasTransform(){
		return offsetX:current != 0.0 || offsetY:current != 0.0 || scaleX:current != 1.0 || scaleY:current != 1.0 || opacity:current != 1.0;
	}

	## Performs step ([nowMs]), returning `true` on success.
	Function of Boolean is step(Int is nowMs){
		local Boolean is running: false;
		if({ offsetX:step(nowMs: nowMs) }, { running: true; });
		if({ offsetY:step(nowMs: nowMs) }, { running: true; });
		if({ scaleX:step(nowMs: nowMs) }, { running: true; });
		if({ scaleY:step(nowMs: nowMs) }, { running: true; });
		if({ opacity:step(nowMs: nowMs) }, { running: true; });
		if({ brightness:step(nowMs: nowMs) }, { running: true; });
		if({ saturation:step(nowMs: nowMs) }, { running: true; });
		if({ hoverT:step(nowMs: nowMs) }, { running: true; });
		if({ pressT:step(nowMs: nowMs) }, { running: true; });
		return running;
	}
}
