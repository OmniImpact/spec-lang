#! specunit: suite
#! Unit tests for `utilities/specbind` C header layout & symbol template filling.

Class of SpecUnitTest is TestSpecBind{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'sys', [as Dir(), as File(), as Process(), as Uri()]],
		['specbind', SpecBindEngine]
	];

	replace [Str] is testGroup: ['utilities', 'specbind'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testExtractsStructOffsetsEnumsAndSymbols(){
		local String is tmpDir: "{{Uri:systemTempDir()}}/specbind_test_{{Process:getPid()}}";
		Dir:makeDirAll(path: tmpDir);

		local String is headerSrc: '''
#include <stdint.h>
#define DEMO_MAGIC 42
#define DEMO_NEG (-7)
typedef enum {
	DEMO_KIND_A = 1,
	DEMO_KIND_B = 9
} DemoKind;
typedef struct {
	int32_t num;
	int32_t den;
} DemoRational;
typedef struct {
	uint8_t tag;
	int32_t width;
	DemoRational tb;
} DemoFrame;
int demo_decode_fn(const DemoFrame* f);
''';
		local String is hdrPath: "{{tmpDir}}/demo_hdr.h";
		File:fileWrite(path: hdrPath, content: headerSrc);

		local String is bindJson: '''
{
	"headers": ["demo_hdr.h"],
	"enums": ["DEMO_MAGIC", "DEMO_NEG", "DEMO_KIND_A", "DEMO_KIND_B"],
	"sizes": ["DemoRational", "DemoFrame"],
	"structs": {
		"DemoFrame": ["tag", "width", "tb.num", "tb.den"]
	},
	"functions": ["demo_decode_fn"]
}
''';
		local String is bindPath: "{{tmpDir}}/bindings.json";
		File:fileWrite(path: bindPath, content: bindJson);

		local String is tplSrc: '''
Class is DemoAbi{
	{{ENUM_CONSTANTS}}
	{{STRUCT_LAYOUTS}}
	{{FUNCTION_SYMBOLS}}
}
''';
		local String is tplPath: "{{tmpDir}}/DemoAbi.spec.tpl";
		local String is outPath: "{{tmpDir}}/DemoAbi.spec";
		File:fileWrite(path: tplPath, content: tplSrc);

		local SpecBindEngine is eng: ();
		local Boolean is ok: eng:generate(
			bindingsPath: bindPath, templatePath: tplPath, outputPath: outPath, includeDirs: [tmpDir]
		);
		Assert:isTrue(ok);
		local String is out: File:fileRead(path: outPath, default: '');
		Assert:isTrue(out:contains(needle: 'held Int is DEMO_MAGIC: 42;'));
		Assert:isTrue(out:contains(needle: 'held Int is DEMO_NEG: -7;'));
		Assert:isTrue(out:contains(needle: 'held Int is DEMO_KIND_B: 9;'));
		Assert:isTrue(out:contains(needle: 'held Int is SIZE_DEMORATIONAL: 8;'));
		Assert:isTrue(out:contains(needle: 'held Int is SIZE_DEMOFRAME: 16;'));
		Assert:isTrue(out:contains(needle: 'held Int is OFF_DEMOFRAME_TAG: 0;'));
		Assert:isTrue(out:contains(needle: 'held Int is OFF_DEMOFRAME_WIDTH: 4;'));
		Assert:isTrue(out:contains(needle: 'held Int is OFF_DEMOFRAME_TB_NUM: 8;'));
		Assert:isTrue(out:contains(needle: 'held Int is OFF_DEMOFRAME_TB_DEN: 12;'));
		Assert:isTrue(out:contains(needle: "held String is SYM_DEMO_DECODE_FN: 'demo_decode_fn';"));

		File:fileRemove(path: hdrPath);
		File:fileRemove(path: bindPath);
		File:fileRemove(path: tplPath);
		File:fileRemove(path: outPath);
	}
}
