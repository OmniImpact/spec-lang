#! Package base:stitch
#! Reactive [Button] extending `base:scrap:Button` with [TextEmitter] auto-binding.

Class of Button is Button{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Button],
		['base', 'signal', TextEmitter]
	];

	## Initializes a [Button] with a static [label].
	replace Function is init(
		String is label: '',
		Boolean is enabled: true,
		Boolean is selected: false,
		Boolean is compact: false,
		Boolean is expand: false,
		Boolean is closable: false,
		String is dragPayload: '',
		Float is padXPt: -1.0,
		Float is padYPt: -1.0,
		Function is onClick: local Function(){},
		Function is onClose: local Function(){}
	){
		:label: label;
		:enabled: enabled;
		:selected: selected;
		:compact: compact;
		:expand: expand;
		:closable: closable;
		:dragPayload: dragPayload;
		:padXPt: padXPt;
		:padYPt: padYPt;
		:onClick: onClick;
		:onClose: onClose;
	}

	## Initializes a [Button] whose label stays bound to [label].
	replace Function is init(
		TextEmitter is label,
		Boolean is enabled: true,
		Boolean is selected: false,
		Boolean is compact: false,
		Boolean is expand: false,
		Boolean is closable: false,
		String is dragPayload: '',
		Float is padXPt: -1.0,
		Float is padYPt: -1.0,
		Function is onClick: local Function(){},
		Function is onClose: local Function(){}
	){
		:label: label:current();
		:enabled: enabled;
		:selected: selected;
		:compact: compact;
		:expand: expand;
		:closable: closable;
		:dragPayload: dragPayload;
		:padXPt: padXPt;
		:padYPt: padYPt;
		:onClick: onClick;
		:onClose: onClose;
		label:collect(onEmit: local Function(String is next){
			:label: next;
			:invalidate();
		});
	}
}
