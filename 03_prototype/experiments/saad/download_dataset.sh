#!/usr/bin/env bash
# CIC-IDS2017 isn't open-download — UNB gates it behind a request form, so
# this can't be a `curl` one-liner. Steps:
#
#   1. https://www.unb.ca/cic/datasets/ids-2017.html -> "Download this
#      dataset" -> fill the request form (name/affiliation/email).
#   2. You'll get download instructions (FTP or direct link) by email,
#      usually within a day.
#   3. You only need the DDoS and DoS subsets for §3.6.4:
#        Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
#        Wednesday-workingHours.pcap_ISCX.csv   (contains the DoS attacks)
#   4. Save both CSVs into ./datasets/ (gitignored — see .gitignore in
#      this project's root) and point offline_eval.py at them:
#
#        python offline_eval.py datasets/*.csv
set -euo pipefail
echo "See the comment block at the top of this script — CIC-IDS2017 requires requesting access from UNB first, nothing to automate here." >&2
exit 1
