include: "config"

# Peak calling and bigwigs on pooled fragments, one pool per sample group (no samtools merge of bams):
#   bam -> filtered fragments (BEDPE, macs3 filterdup) -> per-sample subsampling
#   -> one pool per group (same number of fragments per group, each sample contributing equally)
#   -> macs3 narrow (--call-summits) and broad peaks on each ChIP pool, input pool as control, for each threshold
#   -> centered-fragment bigwigs (CPM) for each pool

# custom part there with template 03_peak_calling_groups.GSE310360.py
include: "03_peak_calling_groups.py"   # group, chip

datadir = "/home/chuffarf/projects/datashare/"+gse
bam_prefix = lambda sample: datadir+"/"+sample+"_end-to-end_trimno_bowtie2_"+species+"_"+annotation+"_"+version
nfrag = 50000000   # fragments per group pool; each sample of a group contributes nfrag // n_samples
threshs = ["1.00e-3", "1.00e-5", "1.00e-10", "1.00e-25", "1.00e-50", "1.00e-99"]
pool = lambda grp: datadir+"/pool"+grp+"_n"+str(nfrag)

wildcard_constraints:
  n      = "[0-9]+",
  thresh = "[0-9.e-]+",
  grp    = "|".join(groups),
  mode   = "narrow|broad",

localrules: target

rule target:
    input:
      [pool(grp)+".bedpe.gz" for grp in groups],
      [pool(grp)+"_cr_CPM.bw" for grp in groups],
      expand("macs3_output/{grp}_{mode}{thresh}_peaks.{mode}Peak", grp=chips, mode=["narrow", "broad"], thresh=threshs),



rule bam_to_bedpe:
    # proper pairs, MAPQ >= 30, |tlen| < 500; macs3 filterdup writes one fragment per line (chr, start, end)
    input:  "{prefix}_srt.bam",
    output: "{prefix}_srt_fltr.bedpe.gz",
    threads: 4
    shell:"""
source ~/conda_config.sh; conda activate mnase_env
tmpdir=$(mktemp -d /dev/shm/bedpe_XXXXXXXX)
samtools view -@ {threads} -b -f 2 -q 30 -e 'tlen > -500 && tlen < 500 && tlen != 0' -o $tmpdir/fltr.bam {input}
macs3 filterdup -f BAMPE -i $tmpdir/fltr.bam --keep-dup all -o $tmpdir/fltr.bedpe
gzip -c $tmpdir/fltr.bedpe > {output}
rm -Rf $tmpdir
    """



rule subsample_bedpe:
    # reproducible random subset of n fragments; a sample with fewer fragments contributes all of them (warning)
    input:  "{prefix}_srt_fltr.bedpe.gz",
    output: "{prefix}_srt_fltr_sub{n}.bedpe.gz",
    shell:"""
n=$(zcat {input} | wc -l)
if [ $n -lt {wildcards.n} ]; then echo "WARNING: {input} has only $n fragments (< {wildcards.n})"; fi
zcat {input} | shuf -n {wildcards.n} --random-source=<(openssl enc -aes-256-ctr -pass pass:42 -nosalt </dev/zero 2>/dev/null) | gzip -c > {output}
    """



rule pool_group:
    input: lambda wc: [bam_prefix(s)+"_srt_fltr_sub"+str(int(wc.n) // len(groups[wc.grp]))+".bedpe.gz" for s in groups[wc.grp]]
    output: datadir+"/pool{grp}_n{n}.bedpe.gz",
    shell: "cat {input} > {output}"



rule macs3:
    # narrow: --call-summits; broad: same cutoff for broad regions (--broad is not compatible with --call-summits)
    input:
      chip  = pool("{grp}")+".bedpe.gz",
      input = pool("input")+".bedpe.gz",
    output: "macs3_output/{grp}_{mode}{thresh}_peaks.{mode}Peak",
    params: opt = lambda wc: "--call-summits" if wc.mode == "narrow" else "--broad --broad-cutoff "+wc.thresh
    threads: 8   # macs3 single-threaded: 8 cpus only for memory
    shell:"""
source ~/conda_config.sh; conda activate mnase_env
macs3 callpeak {params.opt} -n {wildcards.grp}_{wildcards.mode}{wildcards.thresh} -t {input.chip} -c {input.input} -f BEDPE -g hs --keep-dup all -q {wildcards.thresh} --outdir macs3_output
    """



rule bigwig_centered_fragments:
    # each fragment -> 101 bp window centered on its midpoint (bamCoverage --extendReads --centerReads), CPM
    input:
      bedpe = "{prefix}.bedpe.gz",
      fai = "/home/chuffarf/projects/datashare/genomes/"+species+"/"+annotation+"/"+version+"/Sequence/WholeGenomeFasta/genome.fa.fai",
    output: "{prefix}_cr_CPM.bw",
    threads: 8
    run:
      shell("""
source ~/conda_config.sh; conda activate mnase_env
n=$(zcat {input.bedpe} | wc -l)
zcat {input.bedpe} \
  | awk -v OFS='\\t' '{{m = int(($2 + $3) / 2); s = m - 50; if (s < 0) s = 0; print $1, s, m + 51}}' \
  | LC_ALL=C sort -k1,1 -k2,2n -S 8G --parallel={threads} -T $(dirname {output}) \
  | bedtools genomecov -bg -i stdin -g {input.fai} -scale $(awk -v n=$n 'BEGIN{{print 1e6 / n}}') \
  > {output}.bdg
      """)
      # bedGraph -> bigWig with pyBigWig, one addEntries call per chromosome (chunked)
      import pyBigWig, itertools
      bw = pyBigWig.open(output[0], "w")
      bw.addHeader(sorted((l.split("\t")[0], int(l.split("\t")[1])) for l in open(input.fai)))   # C order, as the sorted bedGraph
      lines = (l.rstrip().split("\t") for l in open(output[0]+".bdg"))
      for chrom, rows in itertools.groupby(lines, key=lambda r: r[0]):
        while chunk := list(itertools.islice(rows, 1000000)):
          bw.addEntries([r[0] for r in chunk], [int(r[1]) for r in chunk], ends=[int(r[2]) for r in chunk], values=[float(r[3]) for r in chunk])
      bw.close()
      os.remove(output[0]+".bdg")
