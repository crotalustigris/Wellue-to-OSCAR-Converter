#!/usr/bin/env zsh
# Usage: ./process_recent.zsh N

DIR=~/Downloads/OSCAR
echo - Looking in $DIR
HERE='/Users/John/bin/wellue-spo2/Wellue-Bluetooth-Professional-PulseOxymeter-Oscar-Converter'
cd $DIR
mv *.dat *.sum old
N=${1:-8}   # default to 5 if no arg

# Get N most recent .csv files
files=(${(f)"$(ls -t *.csv 2>/dev/null | head -n $N)"})

# Reverse the array so oldest of the N comes first
files=(${(Oa)files})

if [[ ${#files} -eq 0 ]]; then
  echo "No CSV files found in $DIR"
  exit 0
fi

for f in "${files[@]}"; do
  echo
  print -n "Process \"$f\" ? [y/N] "
  read ans
  case "$ans" in
    y|Y) 
        echo
        print "PROCESSING $f" 
        IN="$f"
        OUT=`echo "OSCAR-FMT${IN}" | sed -es/.csv/.dat/ | sed "-es/Checkme O2 Max//" "-es/ /-/"`
        SUMMARY=`echo "OSCAR-FMT${IN}" | sed -es/.csv/.sum/ | sed "-es/Checkme O2 Max//" "-es/ /-/"`
        echo
        #echo
        #echo python3 ${HERE}/Wellue-Bluetooth-Professional-Pulse-Oxymeter-convert-to-Oscar-binary.py "$IN" "$OUT"
        echo "--------------------------------------" >$SUMMARY

        python3 ${HERE}/Wellue-Bluetooth-Professional-Pulse-Oxymeter-convert-to-Oscar-binary.py "$IN" "$OUT" |tee $SUMMARY
        echo "--------------------------------------" >>$SUMMARY
        echo; echo
        less $SUMMARY
        ;;
    *)   print "Skipping $f" 
        ;;
  esac
done
