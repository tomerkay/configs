#!/bin/sh
# Checks the tkay-* skills beside this repo's .claude folder: every file under
# a skill's references/ is named in that skill's SKILL.md, no link inside a
# skill is broken, and no SKILL.md or reference is too long to be read whole.
# Prints each failure and exits 1 when there is one.
#
# Given files as arguments, it checks only their size: run it on the staged
# copies of a change before they are copied into place, so a file that is too
# long is refused while nothing has changed.

# A file read returns a long file in pages, and a session follows only the
# rules on the page it got. The limit is the page a read returns, in tokens,
# times the bytes one token of this repo's prose takes, less a margin for a
# file whose text packs more tokens into a byte.
limit=65000

too_long() {
  size=$(wc -c < "$1" | tr -d ' ')
  [ "$size" -le "$limit" ] && return 1
  echo "too long: $2 is $size bytes, over the limit of $limit: it needs fewer tokens, so one read returns it whole"
}

failed=0

if [ $# -gt 0 ]; then
  for file in "$@"; do
    if [ ! -f "$file" ]; then
      echo "not a file: $file"
      failed=1
    elif too_long "$file" "$file"; then
      failed=1
    fi
  done
  exit $failed
fi

skills=$(cd "$(dirname "$0")/../skills" && pwd) || exit 2

for skill in "$skills"/tkay-*; do
  for link in $(find "$skill" -type l ! -exec test -e {} \; -print); do
    echo "broken link: ${link#"$skills"/}"
    failed=1
  done
  # A linked file is checked where it lives, once.
  if [ ! -L "$skill/SKILL.md" ] && too_long "$skill/SKILL.md" "${skill#"$skills"/}/SKILL.md"; then
    failed=1
  fi
  [ -d "$skill/references" ] || continue
  for reference in "$skill"/references/*; do
    [ -e "$reference" ] || continue
    name=${reference##*/}
    if ! grep -qF "references/$name" "$skill/SKILL.md"; then
      echo "not named in SKILL.md: ${reference#"$skills"/}"
      failed=1
    fi
    if [ ! -L "$reference" ] && too_long "$reference" "${reference#"$skills"/}"; then
      failed=1
    fi
  done
done

exit $failed
