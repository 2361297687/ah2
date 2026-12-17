#!/bin/sh
set -eu
cat *.gd > /tmp/village-strings.txt
python -m fontTools.subset /usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc --font-number=2 --text-file=/tmp/village-strings.txt --unicodes=U+0020-007E --output-file=art/VillageSC.otf
