# `base:unicode`

Unicode Character Database (UCD) classification, General Category lookup, and case-mapping over 21-bit code points.

## Overview

[Unicode](Unicode.spec) provides code-point predicates (`isWhitespace`, `isDigit`, `isUpper`, `isLower`, `isLetter`, `isControl`, `isCombiningMark`), General Category tags (`category(cp:)` returning `'Lu'`, `'Ll'`, `'Nd'`, etc.), and case transforms (`toLowerCodePoint`, `toUpperCodePoint`, `foldCodePoint`) backing `base:core:String`.

## Example

```spec
merge [[String]] is using: [
	['base', 'unicode', Unicode]
];

local Unicode is uni: Unicode();
local Boolean is isAlpha: uni:isLetter(cp: 955); # 'λ' -> true
local String is cat: uni:category(cp: 955); # 'Ll'
local Int is upperA: uni:toUpperCodePoint(cp: 97); # 65 ('A')
```
