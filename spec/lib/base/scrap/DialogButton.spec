#! Package base:scrap
#! Button descriptor (title, description tooltip, primary flag, and click callback) for [Dialog:compose].

Class is DialogButton{
	replace [String] is namespace: ['base', 'scrap'];

	String is title: 'OK';
	String is description: '';
	Boolean is primary: false;
	Function is onClick: local Function(){};

	## Initializes a new [DialogButton] instance with [title], [description], [primary], [onClick].
	replace Function is init(
		String is title: 'OK',
		String is description: '',
		Boolean is primary: false,
		Function is onClick: local Function(){}
	){
		:title: title;
		:description: description;
		:primary: primary;
		:onClick: onClick;
	}
}
