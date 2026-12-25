# sh finish.sh : waits for the joined master, encodes the picture once for X, then adds audio/mix.wav. Run again after a new mix and only the sound is replaced.
cd "$(dirname "$0")"; until grep -q joined out/v2/final.log; do sleep 2; done
[ -f out/v2/picture.mp4 ] || { ffmpeg -hide_banner -loglevel error -y -i out/v2/silent.mp4 -c:v libx264 -preset medium -crf 17 -maxrate 28M -bufsize 56M -profile:v high -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -an out/v2/picture.tmp.mp4 && mv out/v2/picture.tmp.mp4 out/v2/picture.mp4; }
ffmpeg -hide_banner -loglevel error -y -i out/v2/picture.mp4 -i audio/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -movflags +faststart out/night-train-v2.mp4
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,nb_frames -of default=nw=1 out/night-train-v2.mp4; date +%H:%M:%S
