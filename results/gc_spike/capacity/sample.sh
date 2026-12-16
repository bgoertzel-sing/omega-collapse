#!/bin/bash
# samples RSS (MB) of the driver and its runner children every 2 s until the driver exits
drv=$1; out=$2
echo "t_s driver_mb runners_mb_list total_mb" > "$out"
t0=$(date +%s)
while kill -0 $drv 2>/dev/null; do
  d=$(ps -o rss= -p $drv | awk '{print $1/1024}')
  kids=$(pgrep -P $drv | xargs -r ps -o rss= -p | awk '{printf "%.1f,", $1/1024}')
  tot=$(echo "$d $kids" | tr ',' ' ' | awk '{s=0; for(i=1;i<=NF;i++) s+=$i; printf "%.1f", s}')
  echo "$(( $(date +%s)-t0 )) $d ${kids%,} $tot" >> "$out"
  sleep 2
done
