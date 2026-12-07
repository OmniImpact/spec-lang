#! Package base:scrap
#! Button descriptor (title, description tooltip, primary flag, and click callback) for [Dialog:compose].

Class is DialogButton{
	replace [String] is namespace: ['base', 'scrap'];

	String is title: 'OK';
	String is description: '';
	Boolean is primary: false;
	Function is onClick: local Function(){};
}
