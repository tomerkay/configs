#!/bin/sh
# Runs the tests of every tkay-* hook that imports command_parser or
# hook_support, the modules the skills' hooks share, all at once. Prints one
# line per hook, what a failing one printed, and each hook that has no tests
# in its own file; exits 1 when a test fails.
#
# Given a skills folder, it tests the hooks in that one: a copy that holds a
# staged module, before the module is copied into place.

skills=$(cd "${1:-$(dirname "$0")/../skills}" && pwd) || exit 2

# Each hook's output is held until it ends, so two never mix.
run_tests() {
  output=$(python3 "$@" 2>&1)
  status=$?
  name=${1#"$skills"/}
  if [ "$status" -eq 0 ]; then
    echo "passed: $name"
  else
    printf 'FAILED: %s (exit %s)\n%s\n' "$name" "$status" "$(echo "$output" | grep -v '^ok ')"
  fi
  return "$status"
}

pids=
for hook in "$skills"/tkay-*/hooks/*.py; do
  # A linked module is tested where it lives, once.
  [ -L "$hook" ] && continue
  grep -qE '^(from|import) (command_parser|hook_support)' "$hook" || continue
  if [ "${hook##*/test_}" != "$hook" ]; then
    run_tests "$hook" &
  elif grep -q -e '--selftest' "$hook"; then
    run_tests "$hook" --selftest &
  else
    echo "no tests of its own: ${hook#"$skills"/}"
    continue
  fi
  pids="$pids $!"
done

if [ -z "$pids" ]; then
  echo "no hook with tests under $skills"
  exit 2
fi

failed=0
for pid in $pids; do
  wait "$pid" || failed=1
done
exit $failed
