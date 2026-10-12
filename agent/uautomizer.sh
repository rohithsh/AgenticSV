#!/bin/bash
# usage: agent/uautomizer.sh.sh <spec.json> <iter-dir> <true|false>
# exports the SV-COMP task and runs Ultimate Automizer on it
SPEC=$1; DIR=$2; EXPECT=$3
sudo docker exec -w /work hagent-box python3 agent/hv.py export "$SPEC" "$DIR" --expect "$EXPECT" || exit 1
sudo docker exec -w /opt/UAutomizer-linux hagent-box bash -c \
  "timeout 900 ./Ultimate.py --spec /work/$DIR/unreach-call.prp --file /work/$DIR/harness.i \
   --architecture 64bit --full-output > /work/$DIR/uautomizer.log 2>&1"
RESULT=$(grep -A1 '^Result:' "$DIR/uautomizer.log" | tail -1)
echo "$DIR  expected=$EXPECT  uautomizer=${RESULT:-TIMEOUT/ERROR}"
echo "${RESULT:-TIMEOUT/ERROR}" > "$DIR/uautomizer.result"