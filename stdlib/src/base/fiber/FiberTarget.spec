#! Package base:fiber
#! Lightweight raster target descriptor for [base:fiber] and [base:loom] operations.

## Describes a raw ARGB8888 pixel buffer and effective clip/opacity bounds.
Class is FiberTarget{
	replace [String] is namespace: ['base', 'fiber'];

	Int is pixelsPtr: 0;
	Int is width: 0;
	Int is height: 0;
	Boolean is hasClip: false;
	Int is clipX: 0;
	Int is clipY: 0;
	Int is clipW: 0;
	Int is clipH: 0;

	## Returns `true` when the backing buffer pointer and dimensions are valid.
	Function of Boolean is isValid(){
		return pixelsPtr != 0 && width > 0 && height > 0;
	}

	## Returns the clamped minimum X coordinate (`0` or `clipX`).
	Function of Int is minX(){
		local Int is x0: if({ hasClip && clipX > 0 }, { clipX }, { 0 });
		if { x0 > width } then { return width; }
		return x0;
	}

	## Returns the clamped minimum Y coordinate (`0` or `clipY`).
	Function of Int is minY(){
		local Int is y0: if({ hasClip && clipY > 0 }, { clipY }, { 0 });
		if { y0 > height } then { return height; }
		return y0;
	}

	## Returns the clamped exclusive maximum X coordinate (`width` or `clipX + clipW`).
	Function of Int is maxX(){
		local Int is x1: width;
		if { hasClip && clipX + clipW < x1 } then { x1: clipX + clipW; }
		if { x1 < 0 } then { return 0; }
		return x1;
	}

	## Returns the clamped exclusive maximum Y coordinate (`height` or `clipY + clipH`).
	Function of Int is maxY(){
		local Int is y1: height;
		if { hasClip && clipY + clipH < y1 } then { y1: clipY + clipH; }
		if { y1 < 0 } then { return 0; }
		return y1;
	}

	## Returns `true` when ([x], [y]) is inside both the buffer and active clip bounds.
	Function of Boolean is contains(Int is x, Int is y){
		return x >= minX() && x < maxX() && y >= minY() && y < maxY();
	}
}
