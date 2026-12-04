#! Package base:sys:thread
#! Disjoint horizontal row-slice descriptor (`RowSlice`) for lock-free parallel
#! rendering into non-overlapping regions of a 2D pixel or element buffer.

Class is RowSlice{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	Int is pixelsPtr: 0;
	Int is strideW: 0;
	Int is width: 0;
	Int is height: 0;
	Int is yStart: 0;
	Int is yEnd: 0;

	## Initializes a new [RowSlice] instance with [pixelsPtr], [strideW], [width], [height], ....
	replace Function is init(Int is pixelsPtr, Int is strideW: 0, Int is width: 0, Int is height: 0, Int is yStart: 0, Int is yEnd: 0){
		:pixelsPtr: pixelsPtr;
		:strideW: strideW;
		:width: width;
		:height: height;
		:yStart: yStart;
		:yEnd: yEnd;
	}

	## Partitions rows `[0..height)` into up to [chunks] non-overlapping [RowSlice] strips.
	held Function of Array of RowSlice is split(Int is pixelsPtr, Int is strideW, Int is width, Int is height, Int is chunks){
		local Array of RowSlice is out: Array();
		Conditional:if({ pixelsPtr == 0 || height <= 0 }, { return out; });
		local Int is n: Conditional:if({ chunks < 1 }, { 1 }, { chunks });
		Conditional:if({ n > height }, { n: height; });
		local Int is baseRows: height / n;
		local Int is rem: height % n;
		local Int is curY: 0;
		local Int is i: 0;
		Loops:while({ i < n }, {
			local Int is span: baseRows + Conditional:if({ i < rem }, { 1 }, { 0 });
			Conditional:if({ span > 0 }, {
				out:add(item: RowSlice(
					pixelsPtr: pixelsPtr,
					strideW: strideW,
					width: width,
					height: height,
					yStart: curY,
					yEnd: curY + span
				));
				curY: curY + span;
			});
			i: i + 1;
		});
		return out;
	}
}
