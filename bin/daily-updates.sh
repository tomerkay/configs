#!/bin/sh
ZSH="$HOME/.oh-my-zsh"
export ZSH

# cron's PATH omits /opt/homebrew/bin, so every brew call exited 127.
PATH="/opt/homebrew/bin:$PATH"
export PATH

CLAUDE="$HOME/.local/bin/claude"
PLUGINS_FILE="$HOME/.claude/plugins/installed_plugins.json"
MARKETPLACES_FILE="$HOME/.claude/plugins/known_marketplaces.json"
PLUGIN_CACHE="$HOME/.claude/plugins/cache"
LOG_FILE="$(cd "$(dirname "$0")/.." && pwd)/daily-updates.log"
BREW_FORMULAE="crusoe k9s gh glab uv kubectx py-spy argocd pomerium/tap/pomerium-cli agent-browser"
GO_PIN_REPO="$HOME/repos/data-path"
LINT_REPO="https://github.com/golangci/golangci-lint"
LINT_BIN="$HOME/.local/bin/golangci-lint"

STEP_ERR=$(mktemp)
trap 'rm -f "$STEP_ERR"' EXIT

# Keeps the step's stderr in a file as well as passing it on, so step_reason can
# read it even when the step ran inside a command substitution.
run_step() {
	"$@" 2>"$STEP_ERR"
	step_status=$?
	cat "$STEP_ERR" >&2
	return "$step_status"
}

# git, brew, gvm, curl and claude print the cause on the first line that names an
# error and follow it with generic advice, so that line beats the last one.
step_reason() {
	grep -m1 -iE 'error|fatal|fail|ssh:|curl:' "$STEP_ERR" ||
		grep -v '^[[:space:]]*$' "$STEP_ERR" | tail -n 1
}

# A formula can keep older kegs until cleanup runs, so take the last (newest) column.
brew_version() {
	brew list --versions "$1" 2>/dev/null | awk '{print $NF}'
}

# $1 is the plugin id, $2 the project path of a project-scope install or empty for
# the user one.
plugin_version() {
	jq -r --arg p "$1" --arg dir "$2" \
		'.plugins[$p][] | select((.projectPath // "") == $dir) | .version' \
		"$PLUGINS_FILE" 2>/dev/null
}

plugin_project_dirs() {
	jq -r --arg p "$1" '.plugins[$p][] | select(.scope == "project") | .projectPath' \
		"$PLUGINS_FILE" 2>/dev/null
}

# A marketplace added from a local directory or file loads its plugins in place,
# so a pull or a re-copy has nothing to fetch for it.
fetched_marketplaces() {
	jq -r 'to_entries[] | select(.value.source.source != "directory" and
		.value.source.source != "file") | .key' "$MARKETPLACES_FILE" 2>/dev/null
}

# $1 is a marketplace name.
marketplace_plugins() {
	jq -r --arg m "$1" '.plugins | keys[] | select(endswith("@" + $m))' "$PLUGINS_FILE" 2>/dev/null
}

# $5 is the cause, printed only when $4 is a failing exit code.
report() {
	if [ "$2" = "$3" ]; then
		result="not updated ($2)"
	else
		result="updated $2 -> $3"
	fi
	if [ "$4" -eq 0 ]; then
		echo "$1: $result"
	else
		echo "$1: FAILED: ${5:-no error output} (exit $4) - $result"
	fi
}

report_status() {
	if [ "$2" -eq 0 ]; then
		echo "$1: ok"
	else
		echo "$1: FAILED: ${3:-no error output} (exit $2)"
	fi
}

# A linked worktree's .git is a file naming the main checkout, whose own .git is a
# directory. `plugin update --scope project` run in a worktree updates the main
# checkout's record and leaves the worktree's own where it is, and `plugin install`
# refuses a record that exists, so nothing moves a worktree's record.
worktree_record() {
	[ -f "$1/.git" ]
}

# $1 is the plugin id, $2 the record's project path. A session started there
# recreates a missing record at the current version.
drop_plugin_record() {
	tmp=$(mktemp "$PLUGINS_FILE.XXXXXX") || return 1
	if jq --arg p "$1" --arg dir "$2" \
		'.plugins[$p] |= map(select((.projectPath // "") != $dir))' "$PLUGINS_FILE" > "$tmp" &&
		mv "$tmp" "$PLUGINS_FILE"; then
		return 0
	fi
	rm -f "$tmp"
	return 1
}

# The user install is the copy every directory gets, so a project record that ends
# the run on another version is a failure, whatever its own update said. A plugin
# installed only for projects has no user copy to measure against. $1 is the
# plugin id.
plugin_report() {
	user_before=$(plugin_version "$1" "")
	user_after=
	if [ -n "$user_before" ]; then
		# The update's own output belongs in the cron log, not in the captured report.
		run_step "$CLAUDE" plugin update "$1" >&2
		user_status=$?
		user_after=$(plugin_version "$1" "")
		report "$1" "$user_before" "$user_after" "$user_status" "$(step_reason)"
	fi
	plugin_project_dirs "$1" | while IFS= read -r dir; do
		label="$1 (${dir##*/})"
		before=$(plugin_version "$1" "$dir")
		drop_why=
		if [ ! -d "$dir" ]; then
			drop_why="its directory is gone"
		elif worktree_record "$dir"; then
			if [ "$before" = "$user_after" ]; then
				report "$label" "$before" "$before" 0
				continue
			fi
			drop_why="a stale worktree record, recreated by the next session there"
		fi
		if [ -n "$drop_why" ]; then
			if drop_plugin_record "$1" "$dir"; then
				echo "$label: dropped $before, $drop_why"
			else
				echo "$label: FAILED: could not drop $before, $drop_why"
			fi
			continue
		fi
		echo "project-scope update in $dir:" >&2
		# stdin is the list of project paths this loop reads.
		(cd "$dir" 2>"$STEP_ERR" && run_step "$CLAUDE" plugin update --scope project "$1" </dev/null) >&2
		status=$?
		after=$(plugin_version "$1" "$dir")
		if [ "$status" -eq 0 ] && [ -n "$user_after" ] && [ "$after" != "$user_after" ]; then
			echo "$label: FAILED: on $after while the user install is on $user_after"
		else
			report "$label" "$before" "$after" "$status" "$(step_reason)"
		fi
	done
}

# A running session keeps reading the copy it started on, and marks it with a file
# in .in_use named by its pid that holds the pid's start time in UTC, so a marker
# whose pid was reused by another process does not count.
plugin_copy_in_use() {
	for marker in "$1"/.in_use/*; do
		[ -f "$marker" ] || continue
		started=$(jq -r '.procStart // empty' "$marker" 2>/dev/null | tr -s ' ')
		running=$(TZ=UTC ps -o lstart= -p "${marker##*/}" 2>/dev/null | tr -s ' ' | sed 's/ $//')
		[ -n "$running" ] && [ "$running" = "$started" ] && return 0
	done
	return 1
}

# Claude Code stamps a copy no install points at with .orphaned_at but never
# deletes it, so every plugin release leaves a full copy behind. A copy is named
# <plugin>/<version> in the report, since versions repeat across plugins.
prune_plugin_cache() {
	label="plugin cache"
	if ! installed=$(jq -r '.plugins[][].installPath' "$PLUGINS_FILE" 2>&1); then
		echo "$label: FAILED: could not read $PLUGINS_FILE: $installed"
		return
	fi
	removed= in_use= failed=
	for dir in "$PLUGIN_CACHE"/*/*/*/; do
		dir=${dir%/}
		[ -f "$dir/.orphaned_at" ] || continue
		echo "$installed" | grep -qxF "$dir" && continue
		copy="${dir%/*}"
		copy="${copy##*/}/${dir##*/}"
		if plugin_copy_in_use "$dir"; then
			in_use="$in_use $copy"
		elif rm -rf "$dir"; then
			removed="$removed $copy"
		else
			failed="$failed $copy"
		fi
	done
	result="removed${removed:- nothing}"
	[ -n "$in_use" ] && result="$result; kept in use by a running session:$in_use"
	if [ -n "$failed" ]; then
		echo "$label: FAILED: could not remove$failed - $result"
	else
		echo "$label: $result"
	fi
}

# A subshell body, so its cd leaves the script's directory alone.
install_lint() (
	cd "$lint_dir" &&
		curl -sSfLO "$LINT_REPO/releases/download/v$lint_latest/$lint_asset.tar.gz" &&
		curl -sSfLO "$LINT_REPO/releases/download/v$lint_latest/golangci-lint-$lint_latest-checksums.txt" &&
		grep " $lint_asset.tar.gz\$" "golangci-lint-$lint_latest-checksums.txt" | shasum -a 256 -c &&
		tar -xzf "$lint_asset.tar.gz" &&
		mkdir -p "$(dirname "$LINT_BIN")" &&
		mv "$lint_asset/golangci-lint" "$LINT_BIN"
)

# The data-path remote is reachable from here only over the tailnet; without it the
# fetch waits out ssh's connect timeout and fails.
tailscale_state=$(tailscale status --json 2>/dev/null | jq -r .BackendState 2>/dev/null)
if [ "$tailscale_state" != Running ]; then
	echo "tailscale is ${tailscale_state:-not answering}: start it, data-path cannot be fetched" >&2
fi

omz_before=$(git -C "$ZSH" rev-parse --short HEAD 2>/dev/null)
claude_before=$("$CLAUDE" --version 2>/dev/null)

# brew's own auto-update only fires once every 24h, which a daily cron can miss,
# leaving the upgrades to resolve against a stale tap index.
run_step brew update
brew_update_status=$?
brew_update_reason=$(step_reason)

# `omz update` is a zsh function, absent outside an interactive shell; upgrade.sh is
# the unattended entry point (-i would make it prompt).
run_step zsh -f "$ZSH/tools/upgrade.sh" -v default
omz_status=$?
omz_reason=$(step_reason)

# check_for_upgrade.sh prompts again 13 days after this stamp, so cron has to write it.
echo "LAST_EPOCH=$(( $(date +%s) / 86400 ))" > "$ZSH/cache/.zsh-update"

run_step "$CLAUDE" update
claude_status=$?
claude_reason=$(step_reason)

# An installed plugin is a frozen copy pinned to its plugin.json version, so the
# marketplace pull alone changes nothing until `plugin update` re-copies it. Each
# scope is its own copy, and the default update touches only the user one. A
# plugin whose marketplace did not pull keeps its copy and is not re-copied.
plugins_report=$(
	for marketplace in $(fetched_marketplaces); do
		run_step "$CLAUDE" plugin marketplace update "$marketplace" >&2
		marketplace_status=$?
		report_status "$marketplace marketplace" "$marketplace_status" "$(step_reason)"
		[ "$marketplace_status" -eq 0 ] || continue
		for plugin in $(marketplace_plugins "$marketplace"); do
			plugin_report "$plugin"
		done
	done
)
plugin_cache_report=$(prune_plugin_cache)

go_before=$(ls "$HOME/.gvm/gos" | tr '\n' ' ')
if [ "$tailscale_state" = Running ]; then
	# The pin is read from origin/main, so whatever branch the checkout is on does not
	# change it. BatchMode makes a fetch that would prompt for a passphrase fail instead
	# of hanging the cron.
	go_stage="fetching data-path origin/main"
	run_step env GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=15' \
		git -C "$GO_PIN_REPO" fetch -q origin main
	go_status=$?
	if [ "$go_status" -eq 0 ]; then
		go_stage="reading .go-version from data-path origin/main"
		go_pin=$(run_step git -C "$GO_PIN_REPO" show origin/main:.go-version)
		go_status=$?
	fi
	if [ "$go_status" -eq 0 ]; then
		go_stage="switching gvm and ~/.local/bin to $go_pin"
		# gvm is a set of bash functions; -B installs the prebuilt binary, which needs no
		# go1.4 bootstrap. Go writes the module cache read-only, which gvm uninstall's
		# rm -rf cannot remove.
		run_step bash -c '
			. "$HOME/.gvm/scripts/gvm" || exit 1
			[ -d "$GVM_ROOT/gos/$1" ] || gvm install "$1" -B || exit 1
			gvm use "$1" --default >/dev/null || exit 1
			# A process started before a pin change keeps a PATH to the version the loop
			# below uninstalls; these links resolve go to the pin from any PATH that
			# carries ~/.local/bin.
			for bin in go gofmt; do
				ln -sfn "$GVM_ROOT/gos/$1/bin/$bin" "$HOME/.local/bin/$bin" || exit 1
			done
			for v in $(ls "$GVM_ROOT/gos"); do
				[ "$v" = "$1" ] && continue
				chmod -R u+w "$GVM_ROOT/pkgsets/$v" 2>/dev/null
				gvm uninstall "$v" || exit 1
			done
		' _ "$go_pin" >&2
		go_status=$?
		# A tmux server hands every new pane the GOROOT it started with, which the
		# uninstall above can delete; with it unset, gvm in .zshrc sets the pin's.
		tmux set-environment -gu GOROOT 2>/dev/null
	fi
	go_reason="$go_stage: $(step_reason)"
fi
go_after=$(ls "$HOME/.gvm/gos" | tr '\n' ' ')

# Homebrew's formula depends on its own go, a second toolchain beside the gvm pin.
# The release binary has no such dependency and runs whichever go is on PATH.
lint_before=$("$LINT_BIN" version --short 2>/dev/null)
lint_after=$lint_before
lint_stage="looking up the latest release"
lint_latest=$(run_step curl -sSfL -o /dev/null -w '%{url_effective}' "$LINT_REPO/releases/latest")
lint_status=$?
lint_latest=${lint_latest##*/v}
if [ "$lint_status" -eq 0 ] && [ "$lint_latest" != "$lint_before" ]; then
	lint_stage="installing v$lint_latest"
	lint_asset="golangci-lint-$lint_latest-$(uname -s | tr '[:upper:]' '[:lower:]')-$(uname -m | sed 's/x86_64/amd64/')"
	lint_dir=$(mktemp -d)
	run_step install_lint >&2
	lint_status=$?
	rm -rf "$lint_dir"
	lint_after=$("$LINT_BIN" version --short 2>/dev/null)
fi
lint_reason="$lint_stage: $(step_reason)"

brew_report=$(
	for f in $BREW_FORMULAE; do
		before=$(brew_version "$f")
		# brew's own output belongs in the cron log, not in the captured report.
		run_step brew upgrade -y "$f" >&2
		status=$?
		reason=$(step_reason)
		after=$(brew_version "$f")
		report "$f" "$before" "$after" "$status" "$reason"
	done
)

omz_after=$(git -C "$ZSH" rev-parse --short HEAD 2>/dev/null)
claude_after=$("$CLAUDE" --version 2>/dev/null)

body=$(
	if [ "$tailscale_state" = Running ]; then
		echo "tailscale: ok"
	else
		echo "tailscale: FAILED: ${tailscale_state:-not answering}"
	fi
	report "oh-my-zsh" "$omz_before" "$omz_after" "$omz_status" "$omz_reason"
	report "claude" "$claude_before" "$claude_after" "$claude_status" "$claude_reason"
	[ -n "$plugins_report" ] && echo "$plugins_report"
	echo "$plugin_cache_report"
	if [ "$tailscale_state" = Running ]; then
		report "go (data-path pin)" "$go_before" "$go_after" "$go_status" "$go_reason"
	else
		echo "go (data-path pin): skipped, tailscale is down - not updated ($go_before)"
	fi
	report "golangci-lint" "$lint_before" "$lint_after" "$lint_status" "$lint_reason"
	report_status "brew update" "$brew_update_status" "$brew_update_reason"
	echo "$brew_report"
)

names_matching() {
	echo "$body" | grep -- "$1" | sed 's/: .*//' | paste -sd, - | sed 's/,/, /g'
}

failed=$(names_matching ': FAILED')
updated=$(names_matching ': updated ')
dropped=$(names_matching ': dropped ')
if [ -n "$failed" ]; then
	summary="FAILED: $failed"
else
	summary="all ok"
fi
if [ -n "$updated" ]; then
	summary="$summary; updated: $updated"
else
	summary="$summary; nothing updated"
fi
[ -n "$dropped" ] && summary="$summary; dropped: $dropped"

# Reasons are free text that can hold the summary's own separators, so each failure
# gets a line of its own.
failures=$(echo "$body" | grep ': FAILED: ' |
	sed -E 's/ - (not )?updated .*$//; s/: FAILED: /: /; s/^/failed: /')

{
	echo "last run: $(date '+%Y-%m-%d %H:%M:%S %Z')"
	echo "summary: $summary"
	[ -n "$failures" ] && echo "$failures"
	echo "$body"
	echo "============================================================"
} >> "$LOG_FILE"
