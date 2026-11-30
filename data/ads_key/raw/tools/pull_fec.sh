#!/bin/bash
# Pull the FEC records of Public First Action (C30003586) and of outside spending naming the three chairmen,
# through the host's shared FEC queue (fec-get). Idempotent: a file already saved is not fetched again.
# Writes raw/fec/<name>.json and appends one line per call to raw/fec/fetch_log.tsv (name, url, exit, sha256, utc).
set -u
D=~/nvidia/research/nv13_v4_20261130/ties/ads_key/raw/fec
mkdir -p "$D"
A=https://api.open.fec.gov/v1
while IFS=$'\t' read -r name url; do
  [ -z "$name" ] && continue
  out="$D/$name.json"
  if [ -s "$out" ]; then echo "skip $name"; continue; fi
  FEC_CALLER="nv13v4-h3" fec-get "$url" -o "$out.part" --max-wait 3000 2>"$D/$name.stderr"
  rc=$?
  if [ $rc -eq 0 ]; then mv "$out.part" "$out"; sha=$(sha256sum "$out" | cut -c1-64); else sha=; fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$name" "$url" "$rc" "$sha" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$D/fetch_log.tsv"
done <<EOF
pfa_filings	$A/filings/?committee_id=C30003586&per_page=100&sort=-receipt_date
pfa_committee	$A/committee/C30003586/
pfa_schedule_e	$A/schedules/schedule_e/?committee_id=C30003586&per_page=100&sort=-expenditure_date
pfa_electioneering	$A/electioneering/?committee_id=C30003586&per_page=100&sort=-disbursement_date
names_public_first	$A/names/committees/?q=public%20first%20action
ie_mast	$A/schedules/schedule_e/?candidate_id=H6FL18097&cycle=2026&per_page=100&sort=-expenditure_date
ie_moolenaar	$A/schedules/schedule_e/?candidate_id=H4MI04126&cycle=2026&per_page=100&sort=-expenditure_date
ie_crawford	$A/schedules/schedule_e/?candidate_id=H0AR01083&cycle=2026&per_page=100&sort=-expenditure_date
ec_mast	$A/electioneering/?candidate_id=H6FL18097&per_page=100&sort=-disbursement_date
ec_moolenaar	$A/electioneering/?candidate_id=H4MI04126&per_page=100&sort=-disbursement_date
ec_crawford	$A/electioneering/?candidate_id=H0AR01083&per_page=100&sort=-disbursement_date
nvidia_names	$A/names/committees/?q=nvidia
EOF
date -u +%Y-%m-%dT%H:%M:%SZ > "$D/PULL_DONE"
