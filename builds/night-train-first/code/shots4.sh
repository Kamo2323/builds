# sh shots4.sh sheet name json name json name json name json   (four stills and a 2x2 sheet)
s=$1; shift; node tools/still.mjs --1280x720 "$@" 2>&1 | cut -c1-600 | head -60; ffmpeg -hide_banner -loglevel error -y -i out/$1.png -i out/$3.png -i out/$5.png -i out/$7.png -filter_complex "[0][1]hstack[a];[2][3]hstack[b];[a][b]vstack" out/$s.png
