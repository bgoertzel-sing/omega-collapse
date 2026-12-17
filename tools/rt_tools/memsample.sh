#!/bin/sh
# usage: memsample.sh OUTFILE ; samples every 5 s until STOP file exists
while [ ! -f "$1.stop" ]; do echo "$(date +%s) $(free -m | awk 'NR==2{print $3, $7}') $(free -m | awk 'NR==3{print $3}')" >> "$1"; sleep 5; done
