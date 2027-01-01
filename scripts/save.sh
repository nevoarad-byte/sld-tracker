#!/usr/bin/env bash
set -euo pipefail
git config user.name "sld-tracker"
git config user.email "actions@users.noreply.github.com"
git add data
git diff --cached --quiet && exit 0
git commit -qm "prices: $(ls data/days | wc -l) days"
git pull -q --rebase && git push -q
