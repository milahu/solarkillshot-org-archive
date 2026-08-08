#!/bin/sh

cd "$(dirname "$0")"

# for github-pages
touch .nojekyll

args=(
  circle-so-scraper
  --output .
  --cookies cookies.solarkillshot.org.txt
  --max-pages 99999999999999
  https://www.solarkillshot.org/
)

exec "${args[@]}"
