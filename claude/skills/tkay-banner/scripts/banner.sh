#!/bin/sh
# Prints the Claude Code status line from the session JSON on stdin.

if ! command -v jq >/dev/null 2>&1; then
  echo "banner: jq is not installed"
  exit 0
fi

input=$(cat)

field() {
  printf '%s' "$input" | jq -r "$1"
}

record_cost() {
  config="$HOME/.config/tkay-banner.json"
  [ -f "$config" ] || return 0
  # The id becomes part of a file name, so one that is not a plain id is refused.
  session_id=$(field 'select((.cost.total_cost_usd // 0) > 0) | .session_id // "" | select(test("^[A-Za-z0-9-]+$"))')
  [ -n "$session_id" ] || return 0
  cost=$(field '.cost.total_cost_usd')
  jq -r '.cost_file_dirs[]' "$config" | {
    # An empty IFS keeps a folder with a space in its name whole while its pattern still expands.
    IFS=
    while read -r dir_pattern; do
      for cost_file in $dir_pattern/session-cost-"$session_id"; do
        if [ -f "$cost_file" ]; then
          printf '%s\n' "$cost" > "$cost_file"
        fi
      done
    done
  }
}

project_dir=$(field '.workspace.project_dir // empty')
transcript=$(field '.transcript_path // empty')
branch=$(git -C "${project_dir:-.}" branch --show-current 2>/dev/null)
compactions=$(grep -c '"subtype":"compact_boundary"' "$transcript" 2>/dev/null)

record_cost

# A reply streamed in parts repeats its message id on every part, each carrying the reply's whole usage.
token_sum='
  [.[] | select(.type == "assistant" and .message.usage) | {id: .message.id, usage: .message.usage}]
  | unique_by(.id)
  | map(.usage | (.input_tokens // 0) + (.cache_creation_input_tokens // 0) + (.cache_read_input_tokens // 0) + (.output_tokens // 0))
  | add // 0'
session_tokens=$(jq -s "$token_sum" "$transcript" 2>/dev/null)
agent_tokens=$(find "${transcript%.jsonl}/subagents" -name 'agent-*.jsonl' -exec cat {} + 2>/dev/null | jq -s "$token_sum" 2>/dev/null)

printf '%s' "$input" | jq -r \
  --arg branch "$branch" \
  --arg compactions "$compactions" \
  --arg session_tokens "${session_tokens:-0}" \
  --arg agent_tokens "${agent_tokens:-0}" '
  def millions: (tonumber / 100000 | round) / 10 | tostring + "M";
  def dollars:
    (. * 100 | round) as $cents
    | "$\($cents / 100 | floor).\($cents % 100 | tostring | if length < 2 then "0" + . else . end)";
  def context:
    if (.total_input_tokens // 0) == 0 then null
    else "ctx \(.total_input_tokens / 1000 | round)k/\(.context_window_size / 1000 | round)k \(.total_input_tokens * 100 / .context_window_size | round)%"
    end;
  def cache:
    .prompt_cache
    | if . == null or .caching_observed != true then null
      elif .warm == true and (.expires_at // 0) > now then "cache warm until \(.expires_at | strflocaltime("%H:%M"))"
      else "cache cold"
      end;
  [
    (.workspace.project_dir | split("/") | last),
    ($branch | select(. != "")),
    (.session_name // empty),
    .model.display_name,
    (.context_window | context),
    ($compactions | select(. != "" and . != "0") | "compact \(.)"),
    ($session_tokens | select(. != "0") | "tokens \(millions)"),
    (select($agent_tokens != "0") | ($session_tokens | tonumber) + ($agent_tokens | tonumber) | tostring | "with agents \(millions)"),
    (.cost.total_cost_usd | select(. != null and . > 0) | dollars),
    cache,
    .effort.level
  ]
  | map(values)
  | join(" · ")'
