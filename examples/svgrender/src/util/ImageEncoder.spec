#! Package svgrender:util
#! Pure encoders converting [PixelCanvas] buffers to ASCII P3 PPM text or 24-bit BMP bytes.

## Stateless image encoder for `svgrender`.
Class is ImageEncoder{
	replace [String] is namespace: ['svgrender', 'util'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'struct', Array]
	];

	held Function is pushLe16(Array of Int is out, Int is v){
		out:add(item: v & 255);
		out:add(item: (v >> 8) & 255);
	}

	held Function is pushLe32(Array of Int is out, Int is v){
		out:add(item: v & 255);
		out:add(item: (v >> 8) & 255);
		out:add(item: (v >> 16) & 255);
		out:add(item: (v >> 24) & 255);
	}

	## Encodes [canvas] as an ASCII P3 PPM string.
	held Function of String is encodePpm(PixelCanvas is canvas){
		local Int is w: canvas:width;
		local Int is h: canvas:height;
		local Array of String is lines: Array(["P3\n{{w}} {{h}}\n255"]);
		times h { (Int is y)
			local Array of String is row: Array();
			times w { (Int is x)
				local Int is px: canvas:getPixel(x: x, y: y);
				local Int is r: (px >> 16) & 255;
				local Int is g: (px >> 8) & 255;
				local Int is b: px & 255;
				row:add(item: "{{r}} {{g}} {{b}}");
			}
			lines:add(item: row:join(separator: ' '));
		}
		local String is nl: "\n";
		return "{{lines:join(separator: nl)}}\n";
	}

	## Encodes [canvas] as an uncompressed 24-bit BMP byte array.
	held Function of Array of Int is encodeBmpBytes(PixelCanvas is canvas){
		local Int is w: canvas:width;
		local Int is h: canvas:height;
		local Int is rowBytes: w * 3;
		local Int is pad: (4 - (rowBytes % 4)) % 4;
		local Int is stride: rowBytes + pad;
		local Int is pixelDataSize: stride * h;
		local Int is fileSize: 54 + pixelDataSize;

		local Array of Int is out: Array();
		# BITMAPFILEHEADER (14 bytes)
		out:add(item: 66);
		out:add(item: 77);
		ImageEncoder:pushLe32(out: out, v: fileSize);
		ImageEncoder:pushLe16(out: out, v: 0);
		ImageEncoder:pushLe16(out: out, v: 0);
		ImageEncoder:pushLe32(out: out, v: 54);

		# BITMAPINFOHEADER (40 bytes)
		ImageEncoder:pushLe32(out: out, v: 40);
		ImageEncoder:pushLe32(out: out, v: w);
		ImageEncoder:pushLe32(out: out, v: h);
		ImageEncoder:pushLe16(out: out, v: 1);
		ImageEncoder:pushLe16(out: out, v: 24);
		ImageEncoder:pushLe32(out: out, v: 0);
		ImageEncoder:pushLe32(out: out, v: pixelDataSize);
		ImageEncoder:pushLe32(out: out, v: 2835);
		ImageEncoder:pushLe32(out: out, v: 2835);
		ImageEncoder:pushLe32(out: out, v: 0);
		ImageEncoder:pushLe32(out: out, v: 0);

		# Bottom-up BGR pixel rows
		local Int is y: h - 1;
		while { y >= 0 } {
			times w { (Int is x)
				local Int is px: canvas:getPixel(x: x, y: y);
				out:add(item: px & 255);
				out:add(item: (px >> 8) & 255);
				out:add(item: (px >> 16) & 255);
			}
			times pad { (Int is _p)
				out:add(item: 0);
			}
			y: y - 1;
		}
		return out;
	}
}
