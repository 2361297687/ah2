#!/bin/sh
set -eu
cat *.gd > /tmp/ashfall-strings.txt
python -m fontTools.subset /usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc --font-number=2 --text-file=/tmp/ashfall-strings.txt --unicodes=U+0020-007E --output-file=art/AshSC.otf
