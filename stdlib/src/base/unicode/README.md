# `base:unicode`

Unicode character classification, category lookup, and case conversion across the full Unicode range.

## Overview

[Unicode](Unicode.spec) provides character checks (`isWhitespace`, `isDigit`, `isUpper`, `isLower`, `isLetter`, `isControl`, `isCombiningMark`), Unicode category tags (`category(cp:)` returning `'Lu'`, `'Ll'`, `'Nd'`, etc.), and case conversions (`toLowerCodePoint`, `toUpperCodePoint`, `foldCodePoint`) backing `base:core:String`.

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
