import os
exec(open("config").read())

# Peak calling and bigwigs on pooled fragments (no samtools merge of 203 bams):
#   bam -> filtered fragments (BEDPE, macs3 filterdup) -> per-sample subsampling
#   -> SD pool + CP pool (same total number of fragments) -> all pool (SD + CP)
#   -> macs3 narrow (--call-summits) and broad peaks on the all pool, for each threshold
#   -> centered-fragment bigwigs (CPM) for the SD, CP and all pools

# samples and SD/CP status, written by 03_peak_calling_samples.R (exp_grp.R selection)
# needed at parse time to build the DAG: (re)generated here if missing or older than its sources
import subprocess
samples_tsv = "03_peak_calling_samples.tsv"
samples_deps = ["03_peak_calling_samples.R", "exp_grp.R", "samples.R", "config",
                os.path.expanduser("~/projects/templeton/doc/Dalwinder_Sample_info_master_light.xlsx")]
if not os.path.exists(samples_tsv) or any(os.path.getmtime(d) > os.path.getmtime(samples_tsv) for d in samples_deps if os.path.exists(d)):
  print("Generating " + samples_tsv + " with 03_peak_calling_samples.R ...")
  subprocess.run(["Rscript", "03_peak_calling_samples.R"], check=True)
groups = {}
for line in open("03_peak_calling_samples.tsv").read().strip().split("\n")[1:]:
  sample, status = line.split("\t")
  groups.setdefault(status, []).append(sample)

foo = version
datadir = "/home/chuffarf/projects/datashare/"+gse
bam_suffix = "_end-to-end_trimno_bowtie2_"+species+"_"+annotation+"_"+foo
nfrag_grp = 100000000   # fragments per group pool; each sample of a group contributes nfrag_grp // n_samples
threshs = ["1.00e-3", "1.00e-5", "1.00e-10", "1.00e-25", "1.00e-50", "1.00e-99"]

print("samples per group:", {k: len(v) for k, v in groups.items()}, "- fragments per sample:", {k: nfrag_grp // len(v) for k, v in groups.items()})

pools   = [datadir+"/pool"+grp+"_n"+str(nfrag_grp)+".bedpe.gz"        for grp in ["SD", "CP", "all"]]
bws     = [datadir+"/pool"+grp+"_n"+str(nfrag_grp)+"_cr_CPM.bw"       for grp in ["SD", "CP", "all"]]
narrows = ["macs3_output_merged/mrg"+thresh+"_peaks.narrowPeak"        for thresh in threshs]
broads  = ["macs3_output_merged/mrgbroad"+thresh+"_peaks.broadPeak"    for thresh in threshs]

wildcard_constraints:
  nfrag  = "[0-9]+",
  thresh = "[0-9.e-]+",
  grp    = "SD|CP"

localrules: target

rule target:
    threads: 1
    message: "-- Rule target completed. --"
    input:
      pools,
      narrows,
      broads,
      bws,
    shell:"""
echo workflow \"03_peak_calling.py\" completed at `date`.
          """



rule bam_to_bedpe:
    # same filters as the merged bam of 04_merge_bam.Rmd: proper pairs, MAPQ >= 30, |tlen| < 500
    # macs3 filterdup -f BAMPE writes one fragment per line: chr, start, end
    input:  "{prefix}_srt.bam",
    output: "{prefix}_srt_fltr.bedpe.gz",
    threads: 4
    shell:"""
set +u
source ~/conda_config.sh
conda activate mnase_env
set -u

tmpdir=$(mktemp -d /dev/shm/bedpe_XXXXXXXX)
samtools view -@ {threads} -b -f 2 -q 30 -e 'tlen > -500 && tlen < 500 && tlen != 0' -o $tmpdir/fltr.bam {input}
macs3 filterdup -f BAMPE -i $tmpdir/fltr.bam --keep-dup all -o $tmpdir/fltr.bedpe
gzip -c $tmpdir/fltr.bedpe > {output}
rm -Rf $tmpdir
    """



rule subsample_bedpe:
    # random subset of nfrag fragments, reproducible (seeded random source);
    # a sample with fewer fragments contributes all of them (logged)
    input:  "{prefix}_srt_fltr.bedpe.gz",
    output: "{prefix}_srt_fltr_sub{nfrag}.bedpe.gz",
    threads: 1
    shell:"""
set +u
source ~/conda_config.sh
conda activate mnase_env
set -u

n=$(zcat {input} | wc -l)
if [ $n -lt {wildcards.nfrag} ]; then echo "WARNING: {input} has only $n fragments (< {wildcards.nfrag})"; fi
zcat {input} | shuf -n {wildcards.nfrag} --random-source=<(openssl enc -aes-256-ctr -pass pass:42 -nosalt </dev/zero 2>/dev/null) | gzip -c > {output}
    """



rule pool_group:
    # SD or CP pool: concatenation of the subsampled fragments of the group
    input: lambda wildcards: [datadir+"/"+sample+bam_suffix+"_srt_fltr_sub"+str(int(wildcards.nfrag) // len(groups[wildcards.grp]))+".bedpe.gz" for sample in groups[wildcards.grp]]
    output: datadir+"/pool{grp}_n{nfrag}.bedpe.gz",
    threads: 1
    shell:"""
cat {input} > {output}
echo `zcat {output} | wc -l` fragments in {output}
    """



rule pool_all:
    # all pool: SD pool + CP pool (balanced: same number of fragments per group)
    input:
      sd = datadir+"/poolSD_n{nfrag}.bedpe.gz",
      cp = datadir+"/poolCP_n{nfrag}.bedpe.gz",
    output: datadir+"/poolall_n{nfrag}.bedpe.gz",
    threads: 1
    shell:"""
cat {input.sd} {input.cp} > {output}
    """



rule macs3_narrow:
    input:  datadir+"/poolall_n"+str(nfrag_grp)+".bedpe.gz",
    output: "macs3_output_merged/mrg{thresh}_peaks.narrowPeak",
    threads: 8   # macs3 single-threaded: 8 cpus only for 8 x 3G memory
    shell:"""
set +u
source ~/conda_config.sh
conda activate mnase_env
set -u

macs3 callpeak --call-summits -n mrg{wildcards.thresh} -t {input} -f BEDPE -g hs --keep-dup all -q {wildcards.thresh} --outdir macs3_output_merged
    """



rule macs3_broad:
    # --broad is not compatible with --call-summits; broad regions use the same cutoff as -q
    input:  datadir+"/poolall_n"+str(nfrag_grp)+".bedpe.gz",
    output: "macs3_output_merged/mrgbroad{thresh}_peaks.broadPeak",
    threads: 8   # macs3 single-threaded: 8 cpus only for 8 x 3G memory
    shell:"""
set +u
source ~/conda_config.sh
conda activate mnase_env
set -u

macs3 callpeak --broad -n mrgbroad{wildcards.thresh} -t {input} -f BEDPE -g hs --keep-dup all -q {wildcards.thresh} --broad-cutoff {wildcards.thresh} --outdir macs3_output_merged
    """



rule bigwig_centered_fragments:
    # equivalent of bamCoverage --extendReads --centerReads: each fragment is replaced by a
    # 101 bp window (read length) centered on its midpoint; coverage in CPM (per million fragments)
    input:
      bedpe = "{prefix}.bedpe.gz",
      fai = "/home/chuffarf/projects/datashare/genomes/"+species+"/"+annotation+"/"+foo+"/Sequence/WholeGenomeFasta/genome.fa.fai",
    output:
      bw = "{prefix}_cr_CPM.bw",
    threads: 8
    run:
      shell("""
set +u
source ~/conda_config.sh
conda activate mnase_env
set -u

n=$(zcat {input.bedpe} | wc -l)
zcat {input.bedpe} \
  | awk -v OFS='\\t' '{{m = int(($2 + $3) / 2); s = m - 50; if (s < 0) s = 0; print $1, s, m + 51}}' \
  | LC_ALL=C sort -k1,1 -k2,2n -S 8G --parallel={threads} -T $(dirname {output.bw}) \
  | bedtools genomecov -bg -i stdin -g {input.fai} -scale $(awk -v n=$n 'BEGIN{{print 1e6 / n}}') \
  > {output.bw}.bdg
      """)
      # bedGraph -> bigWig with pyBigWig (deeptools dependency, no extra tool needed)
      import pyBigWig
      # header in C (byte) order, the order of the sorted bedGraph
      chroms = sorted((l.split("\t")[0], int(l.split("\t")[1])) for l in open(input.fai))
      bw = pyBigWig.open(output.bw, "w")
      bw.addHeader(chroms)
      buf = ([], [], [], [])
      def flush():
        if buf[0]:
          bw.addEntries(buf[0], buf[1], ends=buf[2], values=buf[3])
          for b in buf: b.clear()
      for l in open(output.bw+".bdg"):
        c, s, e, v = l.split("\t")
        if buf[0] and buf[0][-1] != c: flush()   # one chromosome per addEntries call
        buf[0].append(c); buf[1].append(int(s)); buf[2].append(int(e)); buf[3].append(float(v))
        if len(buf[0]) >= 1000000: flush()
      flush()
      bw.close()
      os.remove(output.bw+".bdg")
