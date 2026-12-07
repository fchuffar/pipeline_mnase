import os 
exec(open("config").read())

# trick to load samples from samples.R
def c(*args): return list(args)

exec(open("samples.R").read())

foo=version
# trim of the fastq to align (one .info per sample and trim, written at step 4 of 00_preprocessing.sh: <sample>_trim<trim>.info):
#   "60": reads cut to 60 bases (01_trim_fastq_files.py, decision of 2026-12-07); "no": raw fastq (former trimno bams)
trims = ["60"]
bam_srt = ["/home/chuffarf/projects/datashare/"+gse+"/"+sample+"_end-to-end_trim"+trim+"_bowtie2_"+species+"_"+annotation+"_"+foo+"_srt.bam"             for sample in samples for trim in trims]
# bam_mmq = ["/home/chuffarf/projects/datashare/"+gse+"/"+sample+"_end-to-end_trim"+trim+"_bowtie2_"+species+"_"+annotation+"_"+foo+"_srt_mmq"+mmq+".bam"    for sample in samples for trim in ["30"] for mmq in ["0", "30"]]
# bw =      ["/home/chuffarf/projects/datashare/"+gse+"/"+sample+"_end-to-end_trim"+trim+"_bowtie2_"+species+"_"+annotation+"_"+foo+"_srt_"+sr_or_pe+"_30_4_RPKM.bw"     for sample in samples for trim in ["no"]]
# centered-read bigwigs (srtcr) only for paired-end data (rule bigwig_coverage_centerReads_advanced_PE); single-read: extended-read bigwigs (srt, rule bigwig_coverage_advanced_SR)
bwcr =      ["/home/chuffarf/projects/datashare/"+gse+"/"+sample+"_end-to-end_trim"+trim+"_bowtie2_"+species+"_"+annotation+"_"+foo+("_srtcr_" if sr_or_pe == "PE" else "_srt_")+sr_or_pe+"_30_4_RPKM.bw"     for sample in samples for trim in trims]
# multiqc of the bowtie2 logs of these trims only (multiqc_notrim for trimno, multiqc_trim60 for trim60), with the fastqc of the raw and trimmed fastq
mqc_name = "multiqc_" + ("notrim" if trims == ["no"] else "trim" + "_".join(trims))
mqc_trim = "trimno" if trims == ["no"] else ("trim" + trims[0] if len(trims) == 1 else "trim*")
# bw2 =      ["/home/chuffarf/projects/datashare/"+gse+"/"+sample+"_end-to-end_trim"+trim+"_bowtie2_"+species+"_"+annotation+"_"+foo+"_fsmin150_fsmax180_srt_"+sr_or_pe+"_30_4_RPKM.bw"     for sample in samples for trim in ["no", "30", "60"]]
# bw3 =      ["/home/chuffarf/projects/datashare/"+gse+"/"+sample+"_end-to-end_trim"+trim+"_bowtie2_"+species+"_"+annotation+"_"+foo+"_fsmin200_fsmax250_srt_"+sr_or_pe+"_30_4_RPKM.bw"     for sample in samples for trim in ["no", "30", "60"]]
# bw4 =      ["/home/chuffarf/projects/datashare/"+gse+"/"+sample+"_end-to-end_trim"+trim+"_bowtie2_"+species+"_"+annotation+"_"+foo+"_fsmin150_fsmax180_srtcr_"+sr_or_pe+"_30_4_RPKM.bw"     for sample in samples for trim in ["no"]]
# bw5 =      ["/home/chuffarf/projects/datashare/"+gse+"/"+sample+"_end-to-end_trim"+trim+"_bowtie2_"+species+"_"+annotation+"_"+foo+"_fsmin200_fsmax250_srtcr_"+sr_or_pe+"_30_4_RPKM.bw"     for sample in samples for trim in ["no"]]



localrules: target

# print(bam_srt)

rule target:
    threads: 1
    message: "-- Rule target completed. --"
    input:
      bam_srt,
      # bam_mmq,
      # bw,
      bwcr,
      # bw2,
      # bw3,
      # bw4,
      # bw5,
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_ATHOOK_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_ATHOOK_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BAH_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BAH_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BD2_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BD2_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_WT_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_WT_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/UNTAG_WT_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/UNTAG_WT_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_ATHOOK_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_ATHOOK_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BAH_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BAH_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BD2_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BD2_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_WT_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_WT_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/UNTAG_WT_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/UNTAG_WT_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt.bam", 

      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_ATHOOK_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_ATHOOK_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BAH_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BAH_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BD2_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BD2_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_WT_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_WT_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/UNTAG_WT_FLAG_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/UNTAG_WT_FLAG_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin200_fsmax250_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_ATHOOK_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_ATHOOK_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BAH_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BAH_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BD2_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_BD2_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_WT_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/RSC1-FLAG_WT_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/UNTAG_WT_H3K4me3_Rep1_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 
      # "/home/chuffarf/projects/datashare/cutntag_sayou_curie/UNTAG_WT_H3K4me3_Rep2_end-to-end_trim30_bowtie2_Candida_albicans_IAB_SC5314.A22.haplo_fsmin150_fsmax180_srt_PE_30_4_RPKM.bw", 

    shell:"""
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

multiqc --force -o . -n """+mqc_name+""" \
  ~/projects/datashare/"""+gse+"""/*_end-to-end_"""+mqc_trim+"""_bowtie2_"""+species+"""_"""+annotation+"""_"""+foo+""".log \
  ~/projects/datashare/"""+gse+"""/*_end-to-end_"""+mqc_trim+"""_bowtie2_"""+species+"""_"""+annotation+"""_"""+foo+"""_srt.flagstat \
  ~/projects/datashare/"""+gse+"""/raw/*_fastqc.zip

echo workflow \"02_align_fastq_files.py\" completed at `date`.
          """







          
          
          
rule align_bowtie:
    # bowtie2 -> unsorted bam (temporary, deleted at the end of the rule) -> samtools fixmate -m (mate tags; bowtie2 writes the
    # mates of a pair one after the other, no collate needed) -> sort -> markdup: the _srt.bam has its duplicates MARKED (flag 0x400),
    # nothing removed (pairs with the same two ends, the best one unmarked; no optical duplicates: read names rewritten by SRA).
    # By default the pipeline keeps the duplicates (MNase: identical fragments at well positioned nucleosomes are not all PCR
    # duplicates); to drop them: featureCounts --ignoreDup, bamCoverage --ignoreDuplicates, macs3 --keep-dup 1, samtools view -F 0x400.
    input:
      fastq_info="{prefix}/{sample}_trim{trim}.info",
      bowtie2idx = "/home/chuffarf/projects/datashare/genomes/{species}/{annotation}/{version}/Sequence/Bowtie2Index/genome.1.bt2"
    output:
      log =    "{prefix}/{sample}_{localendtoend}_trim{trim}_bowtie2_{species}_{annotation}_{version}.log",
      bam =    temp("{prefix}/{sample}_{localendtoend}_trim{trim}_bowtie2_{species}_{annotation}_{version}.bam"),
      srtbam = "{prefix}/{sample}_{localendtoend}_trim{trim}_bowtie2_{species}_{annotation}_{version}_srt.bam",
      bai =    "{prefix}/{sample}_{localendtoend}_trim{trim}_bowtie2_{species}_{annotation}_{version}_srt.bam.bai",
      markdup = "{prefix}/{sample}_{localendtoend}_trim{trim}_bowtie2_{species}_{annotation}_{version}_srt.markdup.txt",   # samtools markdup -s: duplicate counts, ESTIMATED_LIBRARY_SIZE
      flagstat = "{prefix}/{sample}_{localendtoend}_trim{trim}_bowtie2_{species}_{annotation}_{version}_srt.flagstat"     # samtools flagstat, read by multiqc (duplicates per sample)
    threads: 32
    message:  "--- mapping with bowtie2 ---"
    shell:    """
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

bowtie2 \
  -t \
  -p {threads} \
  --{wildcards.localendtoend} \
  --no-mixed \
  --no-discordant \
  --dovetail \
  --very-sensitive \
  -X 1000 \
  -x  /home/chuffarf/projects/datashare/genomes/{wildcards.species}/{wildcards.annotation}/{wildcards.version}/Sequence/Bowtie2Index/genome \
  `cat {input.fastq_info}` \
  2> {output.log} \
  | samtools view -bS - > {output.bam}
  
tmp=/dev/shm/{wildcards.sample}_{wildcards.localendtoend}_trim{wildcards.trim}
samtools fixmate -@ {threads} -m -u {output.bam} - \
  | samtools sort -@ {threads} -u -T ${{tmp}}_sort - \
  | samtools markdup -@ {threads} -T ${{tmp}}_markdup -s -f {output.markdup} - {output.srtbam}
samtools index {output.srtbam}
samtools flagstat -@ {threads} {output.srtbam} > {output.flagstat}
cat {output.log}
"""



rule index_bowtie:
    input:
      genome = "/home/chuffarf/projects/datashare/genomes/{species}/{annotation}/{version}/Sequence/WholeGenomeFasta/genome.fa"
    output:
      bowtie2idx = "/home/chuffarf/projects/datashare/genomes/{species}/{annotation}/{version}/Sequence/Bowtie2Index/genome.1.bt2"
    threads: 32
    message:  "--- mapping with bowtie2 ---"
    shell:    """
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

mkdir -p /home/chuffarf/projects/datashare/genomes/{wildcards.species}/{wildcards.annotation}/{wildcards.version}/Sequence/Bowtie2Index/
cd /home/chuffarf/projects/datashare/genomes/{wildcards.species}/{wildcards.annotation}/{wildcards.version}/Sequence/Bowtie2Index/
ln -sf ../WholeGenomeFasta/genome.fa 
PATH="/summer/epistorage/miniconda3/envs/mnase_env/bin:$PATH"
bowtie2-build -f genome.fa genome

"""




rule mmq_filter_for_danpos:
    input:
      bam = "{prefix}_srt.bam",
    output: 
      bam = "{prefix}_srt_mmq{mmq}.bam",
      bai = "{prefix}_srt_mmq{mmq}.bam.bai",
    threads: 1
    shell:"""
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

samtools view -bq {wildcards.mmq} {input.bam} > {output.bam}
samtools index {output.bam}
    """


rule awk_filter_fragment_length:
    input:
      bam = "{prefix}/{sample}_{localendtoend}_trim{trim}_bowtie2_{species}_{version}_srt.bam",
    output: 
      bam = "{prefix}/{sample}_{localendtoend}_trim{trim}_bowtie2_{species}_{version}_fsmin{fsmin}_fsmax{fsmax}_srt.bam",
      bai = "{prefix}/{sample}_{localendtoend}_trim{trim}_bowtie2_{species}_{version}_fsmin{fsmin}_fsmax{fsmax}_srt.bam.bai",
    threads: 1
    shell:"""
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

# https://www.biostars.org/p/65262/
BAM={input.bam}
fsmin={wildcards.fsmin}
fsmax={wildcards.fsmax}
BAM_OUT={output.bam}
samtools view -h $BAM | awk '$9 < -'$fsmin' && $9 > -'$fsmax' || $9 > '$fsmin' && $9 < '$fsmax' || $1 ~ /^@/' | samtools view -bS - > $BAM_OUT
ls -lha $BAM_OUT
samtools index {output.bam}
    """


# ruleorder: mmq_filter_for_danpos > align_bowtie

rule bigwig_coverage_advanced_SR:
    input: "{prefix}_srt.bam", 
    output: "{prefix}_srt_SR_{mmq}_{binsize}_{norm}.bw"
    threads: 32
    shell:"""
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

export TMPDIR=/dev/shm
bamCoverage \
  -b {input} \
  --extendReads 146\
  --numberOfProcessors {threads} \
  --binSize {wildcards.binsize} \
  --minMappingQuality {wildcards.mmq} \
  --normalizeUsing {wildcards.norm} \
  -o {output}

    """

rule bigwig_coverage_advanced_PE:
    input: "{prefix}_srt.bam", 
    output: "{prefix}_srt_PE_{mmq}_{binsize}_{norm}.bw"
    threads: 32
    shell:"""
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

export TMPDIR=/dev/shm
bamCoverage \
  -b {input} \
  --extendReads \
  --numberOfProcessors {threads} \
  --binSize {wildcards.binsize} \
  --minMappingQuality {wildcards.mmq} \
  --normalizeUsing {wildcards.norm} \
  -o {output}

    """



rule bigwig_coverage_centerReads_advanced_PE:
    input: "{prefix}_srt.bam", 
    output: "{prefix}_srtcr_PE_{mmq}_{binsize}_{norm}.bw"
    threads: 32
    shell:"""
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

bamCoverage \
  -b {input} \
  --centerReads \
  --extendReads \
  --numberOfProcessors {threads} \
  --binSize {wildcards.binsize} \
  --minMappingQuality {wildcards.mmq} \
  --normalizeUsing {wildcards.norm} \
  -o {output}

    """




