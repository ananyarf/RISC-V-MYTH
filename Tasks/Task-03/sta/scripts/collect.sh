#!/bin/bash
# usage: collect.sh <results dir>  -> CSV on stdout
D=$1
echo "corner,worst_setup,worst_hold,wns,tns"
while read c; do
  s=$(tail -n 1 $D/${c}_worst_setup.txt | awk '{print $NF}')
  h=$(tail -n 1 $D/${c}_worst_hold.txt  | awk '{print $NF}')
  w=$(tail -n 1 $D/${c}_wns.txt         | awk '{print $NF}')
  t=$(tail -n 1 $D/${c}_tns.txt         | awk '{print $NF}')
  echo "$c,$s,$h,$w,$t"
done < sta/scripts/corners.txt
