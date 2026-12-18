#!/bin/sh
# Builds fanta-listone.zip for claude.ai (Customize -> Skills -> Upload a skill).
set -e
cd "$(dirname "$0")/skill"
rm -f ../fanta-listone.zip
zip -rq ../fanta-listone.zip fanta-listone -x '*/__pycache__/*' '*.DS_Store'
echo "Built fanta-listone.zip"
