#!/bin/bash
# Run one try of the LLM test.
#   Usage:  ./experiments/run-llm-test.sh 1 v2      (fact set 1 to 10, then the prompt version)
#
# Reads the system prompt ("## System prompt — v2") and fact set N ("## Fact sets") from llm-test.md,
# so the prompt lives in one place. Asks the model once in a fresh chat and prints the reply and timing.
# Needs LM Studio's command-line tool `lms`. Runs only on this laptop.

N="$1"
VERSION="$2"
if [[ ! "$N" =~ ^([1-9]|10)$ || -z "$VERSION" ]]; then
  echo "Usage: $0 <fact set 1-10> <prompt version, e.g. v2>"
  exit 1
fi

DIR="$(cd "$(dirname "$0")" && pwd)"
FILE="$DIR/llm-test.md"
MODEL="qwen2.5-1.5b-instruct"

# Print the Nth ```text block after the heading $1
block_after() {
  awk -v h="$1" -v n="$2" '
    $0 == h                 { found = 1; next }
    found && /^```text$/    { c++; if (c == n) { on = 1; next } }
    on && /^```$/           { exit }
    on
  ' "$FILE"
}

SYSTEM="$(block_after "## System prompt — $VERSION" 1)"
FACTS="$(block_after "## Fact sets" "$N")"

if [[ -z "$SYSTEM" ]]; then
  echo "No \"## System prompt — $VERSION\" found in llm-test.md"
  exit 1
fi

echo "── Model: $MODEL · prompt $VERSION"
echo "── Fact set $N"
echo "$FACTS"
echo "── Reply"
# --dont-fetch-catalog: stay offline; don't download LM Studio's online model list
lms chat "$MODEL" -s "$SYSTEM" -p "$FACTS" --stats --dont-fetch-catalog
