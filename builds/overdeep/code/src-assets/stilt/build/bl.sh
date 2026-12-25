#!/bin/bash
cd "$(dirname "$0")/../../.."; rustc -O -C target-cpu=native --crate-type cdylib -A warnings -o temp/stilt/sk.dll src-assets/stilt/build/sk.rs
