#! Package base:scrap
#! Single diff-based edit operation stored in [UndoHistory] for editable text widgets.

Class is TextEditOp{
	replace [String] is namespace: ['base', 'scrap'];

	Int is offset: 0;
	Int is line: 0;
	Int is col: 0;
	String is deletedText: '';
	String is insertedText: '';
	Int is kind: 0;
	Int is timestampMs: 0;
	String is label: 'Edit';
	String is changeType: 'Edit';
	String is changeSummary: '';

	Int is beforeCursor: 0;
	Int is beforeAnchor: 0;
	Int is afterCursor: 0;
	Int is afterAnchor: 0;

	Int is beforeLine: 0;
	Int is beforeCol: 0;
	Int is beforeAnchorLine: 0;
	Int is beforeAnchorCol: 0;
	Boolean is beforeHasSel: false;

	Int is afterLine: 0;
	Int is afterCol: 0;
	Int is afterAnchorLine: 0;
	Int is afterAnchorCol: 0;
	Boolean is afterHasSel: false;
}
