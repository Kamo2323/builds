#!/bin/bash
cd "$(dirname "$0")"; for p in ${@:-low legs neck body}; do python form.py $p & done; wait
