#! Package base:scrap
#! Reusable dot-grid drag gripper indicator (`DOT_PX = 2`, `STEP_PX = 4`, matching segment grippers).

Class is Gripper{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext]
	];

	held Int is DOT_PX: 2;
	held Int is STEP_PX: 4;
	held Gripper is shared: Gripper();

	Function of Int is gridWidthPx(Int is cols: 2){
		if({ cols <= 0 }, { return 0; });
		return (cols - 1) * Gripper:STEP_PX + Gripper:DOT_PX;
	}

	Function of Int is gridHeightPx(Int is rows: 3){
		if({ rows <= 0 }, { return 0; });
		return (rows - 1) * Gripper:STEP_PX + Gripper:DOT_PX;
	}

	## Draws a [cols] x [rows] dot gripper starting at ([x], [y]).
	Function is draw(DrawContext is ctx, Int is x, Int is y, Int is color, Int is cols: 2, Int is rows: 3){
		local Int is r: 0;
		while({ r < rows }, {
			local Int is c: 0;
			while({ c < cols }, {
				ctx:fillRect(
					x: x + c * Gripper:STEP_PX,
					y: y + r * Gripper:STEP_PX,
					w: Gripper:DOT_PX,
					h: Gripper:DOT_PX,
					color: color
				);
				c: c + 1;
			});
			r: r + 1;
		});
	}

	## Draws a [cols] x [rows] dot gripper centered inside ([x], [y], [w], [h]).
	Function is drawCentered(DrawContext is ctx, Int is x, Int is y, Int is w, Int is h, Int is color, Int is cols: 2, Int is rows: 3){
		local Int is gw: :gridWidthPx(cols: cols);
		local Int is gh: :gridHeightPx(rows: rows);
		:draw(ctx: ctx, x: x + (w - gw) / 2, y: y + (h - gh) / 2, color: color, cols: cols, rows: rows);
	}
}
