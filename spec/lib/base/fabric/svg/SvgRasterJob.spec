#! Package base:fabric:svg
#! Background SVG rasterization job request queued from the UI thread to [SvgRenderer:workerLoop].

Class is SvgRasterJob{
	replace [String] is namespace: ['base', 'fabric', 'svg'];

	String is cacheKey: '';
	String is svgSrc: '';
	Int is widthPx: 0;
	Int is heightPx: 0;
	Boolean is isStop: false;

	## Initializes a new [SvgRasterJob] instance with [cacheKey], [svgSrc], [widthPx], [heightPx], ....
	replace Function is init(
		String is cacheKey: '',
		String is svgSrc: '',
		Int is widthPx: 0,
		Int is heightPx: 0,
		Boolean is isStop: false
	){
		:cacheKey: cacheKey;
		:svgSrc: svgSrc;
		:widthPx: widthPx;
		:heightPx: heightPx;
		:isStop: isStop;
	}
}
