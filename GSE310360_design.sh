# Build GSE310360_design.tsv: one row per GSM, linking the GEO series, its SRA runs and the original fastq names
## Sources (NCBI), downloaded into ${meta} (default ~/projects/datashare/${gse}/metadata), kept as is:
##   - GSE310360_family.soft.gz: GEO SOFT file of the series (FTP; the GEO web page is behind a captcha): title, chip antibody of each GSM, BioProject
##   - runinfo.csv: SRA run table of the BioProject (E-utilities esearch + efetch rettype=runinfo): run, layout, spots, avgLength, SampleName (= GSM)
##   - exp.xml: SRA experiment packages of the BioProject (efetch): names of the original submitted files (SRAFile supertype Original)
## Output (default ./GSE310360_design.tsv, read by exp_grp.R), tab-separated:
##   gsm, run, title, antibody (GEO); mark (first word of the title, or input), rep (repN of the title), input (GSM of the input of the same
##   group and rep: H3K27ac has its own input, H3K4me3 and H3K27me3 share one); sample_id, lane (from the original R1 fastq name
##   <sample_id><mark>_<i7>_<i5>_S<n>_L<lane>_R1_001.fastq.gz: sample_id is shared by a ChIP and its input); layout, spots (read pairs),
##   avg_length (both mates), original_files (SRA)
## A GSM may have several SRR runs: one row per GSM all the same, run, lane and original_files then list them (;-separated, runs sorted),
##   spots is their sum and avg_length their mean weighted by spots (GSE310360: one run per GSM)
## usage: bash GSE310360_design.sh [output.tsv]   (redownload: rm the files of ${meta} first)
set -euo pipefail
gse=GSE310360
out=${1:-GSE310360_design.tsv}
meta=${meta:-${HOME}/projects/datashare/${gse}/metadata}
eutils=https://eutils.ncbi.nlm.nih.gov/entrez/eutils
mkdir -p ${meta}

# 1. GEO SOFT file
soft=${meta}/${gse}_family.soft.gz
if [ ! -s ${soft} ]; then
  curl -sS -m 120 -o ${soft} "https://ftp.ncbi.nlm.nih.gov/geo/series/${gse:0:6}nnn/${gse}/soft/${gse}_family.soft.gz"
fi
bioproject=`zcat ${soft} | grep '^.Series_relation = BioProject' | sed 's:.*/::'`   # no exclamation mark in this script: copy-paste safe (bash history expansion)
echo ${gse} ${bioproject}   # PRJNA1365815 expected

# 2. SRA run table and 3. SRA experiment packages of the BioProject (esearch with history, then efetch)
if [ ! -s ${meta}/runinfo.csv ] || [ ! -s ${meta}/exp.xml ]; then
  q=`curl -sS -m 60 "${eutils}/esearch.fcgi?db=sra&term=${bioproject}&retmax=500&usehistory=y"`
  webenv=`echo "${q}" | sed -n 's:.*<WebEnv>\(.*\)</WebEnv>.*:\1:p'`
  qkey=`echo "${q}" | sed -n 's:.*<QueryKey>\(.*\)</QueryKey>.*:\1:p'`
  curl -sS -m 120 -o ${meta}/runinfo.csv "${eutils}/efetch.fcgi?db=sra&query_key=${qkey}&WebEnv=${webenv}&rettype=runinfo&retmode=text"
  curl -sS -m 300 -o ${meta}/exp.xml "${eutils}/efetch.fcgi?db=sra&query_key=${qkey}&WebEnv=${webenv}"
fi
head -c 4 ${meta}/runinfo.csv | grep -q "^Run," || { echo "runinfo.csv: unexpected content"; exit 1; }

# 4. design table
python3 -I - ${soft} ${meta}/runinfo.csv ${meta}/exp.xml ${out} <<'EOF'
import csv, gzip, re, sys, xml.etree.ElementTree as ET
soft, runinfo, expxml, out = sys.argv[1:5]
# GEO: title and chip antibody of each GSM
title, ab, cur = {}, {}, None
for l in gzip.open(soft, "rt"):
    l = l.rstrip("\n")
    if l.startswith("^SAMPLE"): cur = l.split(" = ", 1)[1]
    elif cur and l.startswith("Sample_title", 1): title[cur] = l.split(" = ", 1)[1]
    elif cur and l.startswith("Sample_characteristics_ch1 = chip antibody", 1): ab[cur] = l.split(": ", 1)[1]
# SRA: runs of each GSM (one or several) and their original files
runs = {}
for r in csv.DictReader(open(runinfo)):
    runs.setdefault(r["SampleName"], []).append(r)
orig = {run.get("accession"): sorted(f.get("filename") for f in run.iter("SRAFile") if f.get("supertype") == "Original")
        for run in ET.parse(expxml).getroot().iter("RUN")}
uniq = lambda v: ";".join(dict.fromkeys(v))   # distinct values, in order
rows = []
for g in sorted(title):
    t, rr = title[g], sorted(runs[g], key=lambda r: r["Run"])
    rep = "rep" + re.search(r"rep(\d)", t).group(1)
    group = "H3K27ac" if t.startswith("H3K27ac") else "H3K4me3_H3K27me3"
    mark = "input" if "input" in t else t.split()[0]
    files = [f for r in rr for f in orig[r["Run"]]]
    # sample_id and lane from each original R1 fastq name (several runs: several lanes, possibly)
    m = [re.match(r"^(\d+)[A-Za-z0-9]+_\d+_\d+_S\d+_L(\d+)_R1_001\.fastq\.gz$", f) for f in files]
    m = [x for x in m if x]
    spots = sum(int(r["spots"]) for r in rr)
    avg_length = round(sum(int(r["spots"]) * int(r["avgLength"]) for r in rr) / max(spots, 1))
    rows.append(dict(gsm=g, run=";".join(r["Run"] for r in rr), title=t, antibody=ab[g], mark=mark, rep=rep, group=group,
                     sample_id=uniq(x.group(1) for x in m), lane=uniq("L" + x.group(2) for x in m), layout=uniq(r["LibraryLayout"] for r in rr),
                     spots=str(spots), avg_length=str(avg_length), original_files=";".join(files)))
inp = {(x["group"], x["rep"]): x["gsm"] for x in rows if x["mark"] == "input"}
for x in rows: x["input"] = "" if x["mark"] == "input" else inp[(x["group"], x["rep"])]
cols = ["gsm", "run", "title", "antibody", "mark", "rep", "input", "sample_id", "lane", "layout", "spots", "avg_length", "original_files"]
with open(out, "w") as f:
    f.write("\t".join(cols) + "\n")
    for x in rows: f.write("\t".join(x[c] for c in cols) + "\n")
print(len(rows), "samples written to", out)
EOF
cut -f1,3,5,6,7,8,9 ${out} | column -t -s$'\t'
