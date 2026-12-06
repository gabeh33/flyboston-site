#!/bin/bash
# Double-click to preview the site at http://localhost:8090
cd "$(dirname "$0")"
echo "FlyBoston preview: http://localhost:8090  (close this window to stop)"
open "http://localhost:8090" &
python3 -m http.server 8090
