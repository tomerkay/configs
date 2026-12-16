#!/bin/sh
# Checks the tkay-* skills beside this repo's .claude folder: every file under
# a skill's references/ is named in that skill's SKILL.md, and no link inside
# a skill is broken. Prints each failure and exits 1 when there is one.

skills=$(cd "$(dirname "$0")/../skills" && pwd) || exit 2
failed=0

for skill in "$skills"/tkay-*; do
  for link in $(find "$skill" -type l ! -exec test -e {} \; -print); do
    echo "broken link: ${link#"$skills"/}"
    failed=1
  done
  [ -d "$skill/references" ] || continue
  for reference in "$skill"/references/*; do
    [ -e "$reference" ] || continue
    name=${reference##*/}
    if ! grep -qF "references/$name" "$skill/SKILL.md"; then
      echo "not named in SKILL.md: ${reference#"$skills"/}"
      failed=1
    fi
  done
done

exit $failed
