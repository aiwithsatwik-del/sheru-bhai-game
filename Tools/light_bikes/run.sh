D=$(dirname "$0"); n=$1;l=$2;export OMP_NUM_THREADS=2
python3 -I $D/bike.py $n $l > out/bike_$n$l.log 2>&1 || { tail -3 out/bike_$n$l.log; exit 1; }
python3 -I $D/bake.py $n $l > out/bake_$n$l.log 2>&1 || { tail -3 out/bake_$n$l.log; exit 1; }
python3 -I $D/export.py $n $l 2>&1 | grep -E "^triangles|Error|not valid"
