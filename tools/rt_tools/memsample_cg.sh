#!/bin/sh
# usage: memsample_cg.sh OUTFILE ; every 5 s until OUTFILE.stop exists (container has no free/ps):
# epoch cg_anon_MB cg_current_MB MemAvailable_MB load1 n_gc_runner sum_runner_rss_MB sum_driver_rss_MB
while [ ! -f "$1.stop" ]; do
  a=$(awk '$1=="anon"{printf "%d",$2/1048576}' /sys/fs/cgroup/memory.stat)
  c=$(awk '{printf "%d",$1/1048576}' /sys/fs/cgroup/memory.current)
  m=$(awk '/MemAvailable/{printf "%d",$2/1024}' /proc/meminfo)
  l=$(cut -d' ' -f1 /proc/loadavg)
  n=0; r=0; d=0
  for p in /proc/[0-9]*; do
    cl=$(tr '\0' ' ' < $p/cmdline 2>/dev/null) || continue
    k=$(awk '/VmRSS/{print $2}' $p/status 2>/dev/null); [ -z "$k" ] && continue
    case "$cl" in *gc_runner*) n=$((n+1)); r=$((r+k));; *mock_stub.py*) d=$((d+k));; esac
  done
  echo "$(date +%s) $a $c $m $l $n $((r/1024)) $((d/1024))" >> "$1"; sleep 5
done
