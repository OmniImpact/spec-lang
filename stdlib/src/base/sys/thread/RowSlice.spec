#! Package base:sys:thread
#! Disjoint horizontal pixel-band handle for parallel rasterization.

Class is RowSlice{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	local Int is basePtr: 0;
	local Int is strideBytes: 0;
	local Int is startRow: 0;
	local Int is rowCount: 0;
	local Int is width: 0;

	replace Function is init(Int is basePtr, Int is strideBytes, Int is startRow, Int is rowCount, Int is width){
		:basePtr: basePtr;
		:strideBytes: strideBytes;
		:startRow: startRow;
		:rowCount: rowCount;
		:width: width;
	}

	## Returns the starting row index of this slice.
	Function of Int is firstRow(){ return startRow; }

	## Returns the number of rows in this slice.
	Function of Int is count(){ return rowCount; }

	## Returns the pixel width of each row.
	Function of Int is pixelWidth(){ return width; }

	## Returns the byte address of row [y] (absolute row index within this slice).
	Function of Int is rowAddr(Int is y){
		return basePtr + y * strideBytes;
	}

	## Writes 32-bit packed pixel [rgba] at ([x], [y]) within this slice.
	Function is putPixel32(Int is x, Int is y, Int is rgba){
		if { y < startRow || y >= startRow + rowCount || x < 0 || x >= width } then { return; }
		Mem:storeI32(ptr: basePtr + y * strideBytes, byteOffset: x * 4, val: rgba);
	}
}
