#!/usr/bin/env python3
# script for WellueFS20F-2021 Wellue Bluetooth Professional Pulse Oxymeter
# Export SPO session data as .csv from ViHealth on mobile
# Convert with this script
# In Oscar, select Data -> Import (F7) -> import from a file -> select the .dat file output of this script

import csv
from datetime import datetime, timedelta
import sys
from datetime import timedelta
import math

def upsample_2sec_to_2hz(records):
    """
    Input: list of (t, spo2, pulse) at ~2 s spacing.
    Output: list at 0.5 s spacing (2 Hz), linearly interpolated.
    """
    global spo2s, prs, n_orig_recs, n_final_recs
    if not records:
        return records
    out = []
    half = timedelta(milliseconds=500)

    for i in range(len(records) - 1):
        t0, s0, p0 = records[i]
        t1, s1, p1 = records[i + 1]
        dt = (t1 - t0).total_seconds()
        #print(f"upsample p0:{p0} p1:{p1}")

        # Always keep the original sample
        print(f"upsample out  t0>{t0}  s0>{s0} p0>{p0}")
        out.append((t0, s0, p0))
        if dt < 1.0:
            # already dense — just continue
            continue

        # Number of 0.5 s steps to insert strictly between t0 and t1
        steps = int(round(dt / 0.5)) - 1  # e.g., dt=2.0s -> 3 steps
        print(f"...steps:{steps} dt:{dt}")
        steps = 1; print(f"...OVERRIDE STEPS 1") #===jrm
        if steps > 0:
            for k in range(1, steps + 1):
                alpha = k / (steps + 1.0)  # 1/4, 2/4, 3/4 for dt=2.0
                tk = t0 + half * k
                tk = t0 + + timedelta(seconds=1) #===jrm
                sk = int(round(s0 + (s1 - s0) * alpha))
                pk = int(round(p0 + (p1 - p0) * alpha))
                spo2s[sk] = spo2s.get(sk, 0) + 1
                prs[pk] = prs.get(pk, 0) + 1
                out.append((tk, sk, pk))
                #print(f"upsample pad  tk>{tk}  sk>{sk} pk>{pk}")
                #print(f" added step:{pk} {sk} {tk}")
                n_final_recs = n_final_recs + 1

    # append the last original sample
    out.append(records[-1])
    n_final_recs = n_final_recs + 1

    # Optional: ensure strict 0.5 s cadence (round off tiny jitter)
    out.sort(key=lambda x: x[0])
    return out

# Time format from CSV

#'Time', 'SpO2(%)', 'Pulse Rate(bpm)', 'Motion', 'SpO2 Reminder', 'PR Reminder'
TIME_FORMAT = "%I:%M:%S%p %b %d, %Y" #For output from O2_Insight_Pro"

#'Time', 'Oxygen Level', 'Pulse Rate', 'Motion'
TIME_FORMAT = "%H:%M:%S %d/%m/%Y"

def convert_to_oscar_dat(csv_filename, output_filename=None):
    global min_pulse, min_spo2, min_pulse_time, min_spo2_time
    global spo2s, prs, n_orig_recs, n_final_recs
    with open(csv_filename, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        records = []
        print ("Headers:",reader.fieldnames)
        fmtkey = reader.fieldnames[1]
        print ("fmtkey:",fmtkey)
        if fmtkey == 'SpO2(%)':
            print (f"Matched fmtkey:{fmtkey} - O2_Insight_Pro")
            TIME_FORMAT = "%I:%M:%S%p %b %d, %Y" #For download from O2_Insight_Pro on Mafc"
            #'Time', 'SpO2(%)', 'Pulse Rate(bpm)', 'Motion', 'SpO2 Reminder', 'PR Reminder'
            KEY_O2 = 'SpO2(%)'
            KEY_PULSE='Pulse Rate(bpm)'
        elif fmtkey == 'Oxygen Level':
            print (f"Matched fmtkey:{fmtkey} - From Device App Download")
            TIME_FORMAT = "%H:%M:%S %d/%m/%Y"
            KEY_O2='Oxygen Level'
            KEY_PULSE='Pulse Rate'
        else:
            print()
            print("Unknown input format. Headers:",reader.fieldnames)
            sys.exit(1)

        for row in reader:
            #print ('TTT:', row)
            #print ('TT:', row['Time'])
            if "Time" in row:
                try:
                    #print ('T:', row['Time'])
                    time = datetime.strptime(row['Time'], TIME_FORMAT)
                    #print ('time:',time)
                    if "--" == row[KEY_O2]:
                        print(f"Skipping row with empty values:{row}")
                        continue
                    spo2 = int(row[KEY_O2])
                    #print ('spo2:',spo2)
                    if spo2 >= 255:
                        print('Ignoring bad spo2:',spo2,' on ',row)
                        continue
                    pulse = int(row[KEY_PULSE])
                    if "--" == row[KEY_PULSE]:
                        print(f"Skipping row with empty values:{row}")
                        continue
                    if pulse >= 255:
                        print('Ignoring bad pulse:',pulse,' on ',row)
                        continue
                    if pulse == 45:
                        print (f">>>Pulse on input is 45:{row}")
                    n_orig_recs = n_orig_recs + 1
                    records.append((time, spo2, pulse))
                except Exception as e:
                        print(f"Skipping invalid row: {row} — {e}")
                        print(f"  Time: <{row['Time']}>")
                        print("ERROR:",e)
                        sys.exit(1)


    if not records:
        print("No valid data found.")
        return

    if 1 == 1:
        # After you finish parsing CSV into `records`:
        records = upsample_2sec_to_2hz(records)

        # Sort records just in case
        records.sort(key=lambda r: r[0])
        #print("records[1][1]:", records[1][1])
        

        # After upsampling to 2 Hz
        SPS = 2  # samples per second after upsample
        records.sort(key=lambda r: r[0])
        print()
        print("...===upsample===")
    else:
        print()
        print("...===did upsample===")
    start_time = records[0][0]
    end_time   = records[-1][0]
    print("...SAMPLES:")
    print(f" ...Start:{start_time}")
    print(f" ...End:{end_time}")
    print(f" ...#Samples:{len(records)}")

    # Option A (from timestamps) — safest
    duration_seconds = int(round((end_time - start_time).total_seconds()))

    # Option B (from sample count) — consistent with a fixed cadence
    #total_samples = len(records)
    #duration_seconds = (total_samples - 1) / SPS  # e.g., N samples span (N-1)/SPS seconds

    # If the file format needs an integer:
    duration_seconds = int(round(duration_seconds))

    # (Optional) ensure perfect 0.5 s cadence to avoid drift
    # end_time = start_time + timedelta(seconds=(total_samples-1)/SPS)

    # Set output filename if not provided
    if not output_filename:
        output_filename = f"oscar_oxy_{start_time.strftime('%Y%m%d_%H%M%S')}.dat"

    print(f"Writing to: {output_filename} ({duration_seconds} seconds)")

    trc = open(trace_datt, "w")
    with open(output_filename, "wb") as out:
        # Header
        print("...header - duration:",duration_seconds)
        out.write(b'\x00')  # ID
        out.write(duration_seconds.to_bytes(2, byteorder='little', signed=False))

        # Each second's data
        for time, spo2, pulse in records:
            for i in range(1):
                out.write(b'\x00\x00\x00')  # Unknown ID fields
                out.write((time.year - 2000).to_bytes(1, 'little'))
                trcl = str(time.year - 2000)
                out.write(time.month.to_bytes(1, 'little'))
                trcl = trcl + ',' + str(time.day) + ':' + str(time.hour) + ':' + str(time.minute) + ':' + str(time.second)
                out.write(time.day.to_bytes(1, 'little'))
                out.write(time.hour.to_bytes(1, 'little'))
                out.write(time.minute.to_bytes(1, 'little'))
                out.write(time.second.to_bytes(1, 'little'))

                out.write(spo2.to_bytes(1, 'little'))
                out.write(pulse.to_bytes(1, 'little'))
                trcl = trcl + ', spo2:' + str(spo2) + ', pr:' + str(pulse)
                print(trcl, file=trc)
                print("WRITE:<",time,"> spo2:",spo2," pulse:", pulse)
                #print("write pulse:",pulse)
                if pulse < min_pulse:
                    min_pulse = pulse
                    min_pulse_time = row['Time']
                if spo2 < min_spo2:
                    min_spo2 = spo2
                    min_spo2_time = row['Time']

    print("Conversion complete - in recs:",n_orig_recs," out recs:",n_final_recs)
    print
    print("=== SPO2 frequencies ===")
    for value in sorted(spo2s, reverse=True):   # reverse=True = largest → smallest
        if value == 255:                        # skip invalid marker
            continue
        sp = spo2s[value]
        spp = 100.*sp/n_final_recs
        print(f"{value:6d} {sp:6d} {spp:10.1f}%")
        #print(value, spo2s[value])
    print
    print("=== Pulse Rate frequencies ===")
    for value in sorted(prs, reverse=True):   # reverse=True = largest → smallest
        if value == 255:                        # skip invalid marker
            continue
        pp = prs[value]
        ppp = 100.*pp/n_final_recs
        print(f"{value:6d} {pp:6d} {ppp:10.1f}%")
        #print(value, prs[value])

# ----------- MAIN -----------

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python csv_to_oscar_dat.py <input.csv> [output.dat]")
        sys.exit(1)
    spo2s = {}
    prs = {}
    min_pulse = 999
    min_spo2 = 999
    n_orig_recs = 0
    n_final_recs = 0

    input_csv = sys.argv[1]
    output_dat = sys.argv[2] if len(sys.argv) > 2 else None
    trace_datt = output_dat + 't'
    print("Trace out:",trace_datt)
    #print("input_csv:",sys.argv[1])
    #print("output_dat:",sys.argv[2])

    # input_csv = "FS20F_20250701204630.csv"
    # output_dat = "Wellue Bluetooth Professional.dat"

    convert_to_oscar_dat(input_csv, output_dat)

    print("Min Pulse:",min_pulse_time,"  ",min_pulse)
    print("Min SpO2 :",min_spo2_time,  "  ",min_spo2)
