#! Package base:fabric
#! Composable stack of [ImageEffect] processors for still images and decoded video frames.

Class is ImageEffectStack{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', [ImageEffect, PixelCanvas]],
		['base', 'sys', as Mem()]
	];

	local [ImageEffect] is chain: [];

	## Appends [effect] to the end of the stack.
	Function is add(ImageEffect is effect){
		chain:push(item: effect);
	}

	## Removes all effects from the stack.
	Function is clear(){
		chain: [];
	}

	## Returns the ordered list of effects in this stack.
	Function of [ImageEffect] is effects(){
		return chain;
	}

	## Returns `true` when the stack is empty or every effect is currently bypassed.
	Function of Boolean is isAllBypassed(){
		local Int is i: 0;
		while { i < chain:length() } {
			if { !chain:get(index: i):isBypassed() } then { return false; }
			i++;
		}
		return true;
	}

	## Applies all non-bypassed effects in order directly to [canvas].
	Function is applyInPlace(PixelCanvas is canvas){
		if { isAllBypassed() || canvas:pixelsAddr() == 0 } then { return; }
		local Int is i: 0;
		while { i < chain:length() } {
			local ImageEffect is fx: chain:get(index: i);
			if { !fx:isBypassed() } then {
				fx:apply(canvas: canvas);
			}
			i++;
		}
	}

	## Copies [src] into [dst] (matching dimensions required) and applies all non-bypassed effects.
	Function is applyCopy(PixelCanvas is src, PixelCanvas is dst){
		if { src:pixelsAddr() == 0 || dst:pixelsAddr() == 0 } then { return; }
		if { src:width != dst:width || src:height != dst:height } then { return; }
		local Int is bytes: src:width * src:height * 4;
		if { bytes <= 0 } then { return; }
		Mem:copy(dst: dst:pixelsAddr(), src: src:pixelsAddr(), bytes: bytes);
		applyInPlace(canvas: dst);
	}
}
