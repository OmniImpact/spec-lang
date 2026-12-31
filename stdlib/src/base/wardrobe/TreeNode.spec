#! Package base:wardrobe
#! Generic tree item model for [TreeView].

Class is TreeNode{
	replace [String] is namespace: ['base', 'wardrobe'];

	replace [[String]] is using: [
		['base', 'struct', Array]
	];

	String is id: '';
	String is label: '';
	Boolean is expandable: false;
	Boolean is expanded: false;
	Boolean is loaded: false;
	String is iconSvg: '';
	Boolean is hasToggle: false;
	Boolean is toggled: true;
	Boolean is canDropInto: false;
	Boolean is canActivate: true;
	String is badgeText: '';
	Boolean is badgeClickable: false;
	Boolean is selected: false;
	Int is swatchArgb: 0;
	String is hoverActionText: '';
	Array of TreeNode is children: Array();
	Array of String is columns: Array();

	## Initializes a new [TreeNode] instance with [id], [label], [expandable], [expanded], ....
	replace Function is init(
		String is id: '',
		String is label: '',
		Boolean is expandable: false,
		Boolean is expanded: false,
		Boolean is loaded: false,
		String is iconSvg: '',
		Boolean is hasToggle: false,
		Boolean is toggled: true,
		Boolean is canDropInto: false,
		Boolean is canActivate: true,
		String is badgeText: '',
		Boolean is badgeClickable: false,
		Boolean is selected: false,
		Int is swatchArgb: 0,
		String is hoverActionText: '',
		Array of TreeNode is children: Array(),
		Array of String is columns: Array()
	){
		:id: id;
		:label: label;
		:expandable: expandable || (children:length() > 0);
		:expanded: expanded;
		:loaded: loaded;
		:iconSvg: iconSvg;
		:hasToggle: hasToggle;
		:toggled: toggled;
		:canDropInto: canDropInto;
		:canActivate: canActivate;
		:badgeText: badgeText;
		:badgeClickable: badgeClickable;
		:selected: selected;
		:swatchArgb: swatchArgb;
		:hoverActionText: hoverActionText;
		:children: children;
		:columns: columns;
	}
}
