#!/bin/sh
# Spec two-tier review hook for Antigravity (.agents/hooks.json).
# Tracks edited .spec files and nudges Tier 1 (flash_lite) on PostInvocation
# and Tier 2 (flash) on Stop, without looping or linting on every edit.

set -eu

PAYLOAD=$(cat)

# Extract a simple JSON string field value: extract_str "key"
extract_str() {
	printf '%s' "$PAYLOAD" | sed -n "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"]*\)\".*/\1/p" | head -n 1
}

# Extract a .spec path from toolCall args: extract_spec_path "key"
extract_spec_path() {
	printf '%s' "$PAYLOAD" | sed -n "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"\([^\"]*\.spec\)\".*/\1/p" | head -n 1
}

# Check if a boolean field is true: is_true "key"
is_true() {
	printf '%s' "$PAYLOAD" | grep -q "\"$1\"[[:space:]]*:[[:space:]]*true"
}

# Escape a string for safe JSON output
json_escape() {
	printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g' | tr '\n' ' '
}

EVENT=$(extract_str "hookEventName")
CONV_ID=$(extract_str "conversationId")
[ -n "$CONV_ID" ] || CONV_ID="default"
# Sanitize conversationId for safe filename use
SAFE_ID=$(printf '%s' "$CONV_ID" | tr -cd 'A-Za-z0-9_-')
[ -n "$SAFE_ID" ] || SAFE_ID="default"

STATE_DIR="/tmp/spec-review-hooks"
mkdir -p "$STATE_DIR"
IDIOM_FILE="$STATE_DIR/$SAFE_ID.idiom"
TURN_FILE="$STATE_DIR/$SAFE_ID.turn"
CKPT_FILE="$STATE_DIR/$SAFE_ID.checkpoint"

add_unique_line() {
	target="$1"
	line="$2"
	if [ ! -f "$target" ] || ! grep -Fqx -- "$line" "$target"; then
		printf '%s\n' "$line" >> "$target"
	fi
}

join_files() {
	target="$1"
	awk 'BEGIN{first=1} NF{if(!first) printf ", "; printf "%s", $0; first=0}' "$target"
}

case "$EVENT" in
	PostToolUse)
		if printf '%s' "$PAYLOAD" | grep -q '"toolCall"[[:space:]]*:[[:space:]]*{[^}]*"name"[[:space:]]*:[[:space:]]*"\(invoke_subagent\|send_message\)"'; then
			if printf '%s' "$PAYLOAD" | grep -q 'spec-idiom-reviewer'; then
				rm -f "$IDIOM_FILE"
			fi
			if printf '%s' "$PAYLOAD" | grep -q 'spec-checkpoint-reviewer'; then
				rm -f "$TURN_FILE"
				: > "$CKPT_FILE"
			fi
		else
			FILE_PATH=$(extract_spec_path "Path")
			[ -n "$FILE_PATH" ] || FILE_PATH=$(extract_spec_path "TargetFile")
			[ -n "$FILE_PATH" ] || FILE_PATH=$(extract_spec_path "path")
			[ -n "$FILE_PATH" ] || FILE_PATH=$(extract_spec_path "file_path")
			if [ -n "$FILE_PATH" ]; then
				add_unique_line "$IDIOM_FILE" "$FILE_PATH"
				add_unique_line "$TURN_FILE" "$FILE_PATH"
				rm -f "$CKPT_FILE"
			fi
		fi
		printf '{}\n'
		;;

	PostInvocation)
		if [ -s "$IDIOM_FILE" ]; then
			FILES=$(json_escape "$(join_files "$IDIOM_FILE")")
			rm -f "$IDIOM_FILE"
			printf '{"injectSteps":[{"systemMessage":{"systemMessage":"[spec-arch-review] Spec files were edited (%s). Activate the spec-arch-review skill and run the Tier 1 flash_lite reviewer (spec-idiom-reviewer) on these files for CIMV architecture, stdlib widget reuse, and Spec idioms. Skip only if you just applied a trivial fix from this reviewer and are moving directly to Tier 2."}}]}\n' "$FILES"
		else
			printf '{}\n'
		fi
		;;

	Stop)
		TERM_REASON=$(extract_str "terminationReason")
		if [ "$TERM_REASON" != "NO_TOOL_CALL" ] || is_true "continuationActive"; then
			printf '{}\n'
			exit 0
		fi
		if [ -s "$TURN_FILE" ] && [ ! -f "$CKPT_FILE" ]; then
			FILES=$(json_escape "$(join_files "$TURN_FILE")")
			rm -f "$TURN_FILE"
			: > "$CKPT_FILE"
			printf '{"decision":"continue","reason":"[spec-arch-review] Before finishing, run bin/speclint and the Tier 2 flash checkpoint reviewer (spec-checkpoint-reviewer) from the spec-arch-review skill on the modified Spec files (%s) to verify architecture, idioms, speclint cleanliness, resource/memory leaks, and edge-case bugs."}\n' "$FILES"
		else
			printf '{}\n'
		fi
		;;

	*)
		printf '{}\n'
		;;
esac
