#!/usr/bin/env bash
timeout 20 git ls-remote --tags https://github.com/uber/h3.git > "$HOME/h3-tags.txt" 2> "$HOME/h3-tags.err"
echo "ls-remote rc=$?"
wc -l < "$HOME/h3-tags.txt"
head -3 "$HOME/h3-tags.err"
grep 'v4\.1' "$HOME/h3-tags.txt" | head -5
timeout 10 curl -sI https://codeload.github.com/uber/h3/tar.gz/refs/tags/v4.1.0 | head -3
echo "curl rc=$?"
apt-cache show libh3-dev 2>/dev/null | grep -E '^(Version|Depends|Size)' | head -5