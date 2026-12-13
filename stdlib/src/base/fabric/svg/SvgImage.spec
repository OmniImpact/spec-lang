#! Package base:fabric:svg
#! Parsed raster image element inside an [SvgDoc].

Class is SvgImage{
	replace [String] is namespace: ['base', 'fabric', 'svg'];

	Float is x: 0.0;
	Float is y: 0.0;
	Float is w: 0.0;
	Float is h: 0.0;
	Float is opacity: 1.0;
	String is href: '';
	Int is zOrder: 0;
	Int is pixelW: 0;
	Int is pixelH: 0;
	Int is argbAddr: 0;
}
