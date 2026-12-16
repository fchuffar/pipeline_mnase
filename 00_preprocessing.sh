# 00. cp 00_preprocessing.sh to customize it
cp 00_preprocessing.sh 00_custom_preprocessing.sh
open 00_custom_preprocessing.sh

# Default study of the pipeline: GSE310360, steps 1 to 8 below are set for it (adapt them to a new study in 00_custom_preprocessing.sh)
# GSE310360: "Protamine lacunae preserve the functional chromatin landscape in sperm" (public on Nov 09 2026)
# ChIP-seq after MNase digestion (H3K4me3, H3K27me3, H3K27ac + inputs), normal human sperm, one donor per sample
# 15 GSM, one SRR each (SRP646578, PRJNA1365815), Illumina NovaSeq 6000, paired-end 2 x 151 bp, 25-53 M pairs per run
# design: GSE310360_design.tsv, built by bash GSE310360_design.sh [output.tsv], then samples.R, exp_grp.R
#   metadata downloaded from NCBI into ${meta} (default ~/projects/datashare/GSE310360/metadata), kept as is, only if absent
#   (to redownload: remove them first):
#     - GSE310360_family.soft.gz: GEO SOFT file of the series (FTP): title and chip antibody of each GSM, BioProject (PRJNA1365815)
#     - runinfo.csv: SRA run table of the BioProject (E-utilities efetch rettype=runinfo): run, layout, spots (read pairs), avgLength, SampleName (= GSM)
#     - exp.xml: SRA experiment packages of the BioProject (efetch): names of the original fastq submitted by the authors
#   GSE310360_design.tsv (default output, read by exp_grp.R): one row per GSM, tab-separated:
#     gsm, run, title, antibody, mark, rep, input (GSM of the input of the same group and rep), sample_id, lane, layout, spots, avg_length, original_files
#     sample_id and lane come from the original R1 fastq name <sample_id><mark>_<i7>_<i5>_S<n>_L<lane>_R1_001.fastq.gz
#     (e.g. 224K27ac_282_295_S58_L002_R1_001.fastq.gz: sample_id 224, lane L002); sample_id is shared by a ChIP and its input
#     (one chromatin preparation, our reading of the file names, not stated by GEO); several runs of a GSM: ;-separated, spots summed
#   exp_grp.R adds them to e: run, title, mark, rep, input, sample_id, lane

# 0. copy the correct config.XXX file
cp config.GSE310360.hg38 config   # gse="GSE310360", project="templeton", hg38, sr_or_pe="PE", srp="SRP646578"

# 1. Set parameters there and in *config* file.
## The two main setable parameters are *project* (the global project) *gse* (the batch/run of fastq files)
cd ~/projects/templeton/results/GSE310360
source config
echo $gse
echo $project
source ~/conda_config.sh
conda activate mnase_env
## push to DRAC
expect -c "
spawn rsync -auvP /home/chuffarf/projects/${project}/results/${gse}/   drac:/home/chuffarf/projects/${project}/results/${gse}/
expect \"Passcode or option (1-2):\"
send "${passcode}\\r"
interact
"
# pull from DRAC
expect -c "
spawn rsync -auvzP drac:/home/chuffarf/projects/${project}/results/${gse}/   /home/chuffarf/projects/${project}/results/${gse}/ --exclude=".snakemake" --exclude="slurm*"
expect \"Passcode or option (1-2):\"
send "${passcode}\\r"
interact
"

# 2. Put raw fastq file in ~/projects/datashare/${gse}/raw (on DRAC, login node: compute nodes have no internet access)
cd ~/projects/${project}/results/${gse}/
ln -s ~/projects/datashare
mkdir -p datashare/${gse}/raw
srrs=`tail -n +2 GSE310360_design.tsv | cut -f2 | tr ';' '\n'`   # all the runs (a GSM may have several, ;-separated)
echo $srrs | wc -w   # 15 expected (one run per GSM here)
cd datashare/${gse}/raw
module load sra-toolkit   # DRAC; elsewhere: conda activate sra_env (cf. gse2study/01_preprocessing.sh)
for srr in $srrs
do
  if [ -f ${srr}_2.fastq.gz ]; then
    echo "${srr} done"
  else
    # fasterq-dump writes uncompressed fastq (no gzip option, ~20 GB per mate here); compression afterwards: pigz (parallel) if available, else gzip (slow, ~30 min per mate)
    prefetch ${srr} && vdb-validate ${srr} && fasterq-dump --threads 8 -p --temp ./tmp_fasterq --split-files --outdir ./ ${srr} && (pigz -p 8 ${srr}_1.fastq ${srr}_2.fastq || gzip ${srr}_1.fastq ${srr}_2.fastq)
  fi
done
ls -lha *.fastq.gz
ls *_1.fastq.gz | wc -l   # 15 expected
ls *_2.fastq.gz | wc -l   # 15 expected
cd ~/projects/${project}/results/${gse}/
# once all the fastq.gz files are checked: rm -r the SRR prefetch directories and ./tmp_fasterq (absolute paths)

# 3. QC/Trim fastq files using 01_trim_fastq_files.py
source ~/conda_config.sh
conda activate mnase_env
cd ~/projects/${project}/results/${gse}/
ls -lha ~/projects/datashare/${gse}/raw/*.fastq.gz
## set targets in 01_trim_fastq_files.py, then launch pipeline on a node:
snakemake -k -s 01_trim_fastq_files.py --cores 16 -pn
# on DRAC
snakemake -k -s 01_trim_fastq_files.py --jobs 100  --cluster "sbatch --account=def-trasler --time=6:0:0 --mem-per-cpu=3G --nodes=1 --ntasks=1 --cpus-per-task={threads} "  --latency-wait 60 -pn
## TRIMMING: trim60 (decision of 2026-12-07, replaces trimno of 2026-11-27): variable trim of config (trim="60" by default, "no": raw fastq),
##   read by 01_trim_fastq_files.py, the .info of step 4, 02_align_fastq_files.py, 03_peak_calling.py, samples.Rmd, 04_differential_analysis.py.
##   01_trim_fastq_files.py: fastqc of the raw fastq + rule trim_fastxtoolkit (fastx_trimmer -l 60: first 60 bases of each read,
##   shorter reads kept as they are, no read removed, R1/R2 stay paired) -> raw/<srr>_1_fastxtrimf60.fastq.gz, _2_..., and their fastqc.
## Why: reads are 2 x 151 bp on MNase fragments; with trimno, the reads of fragments < 151 bp carry adapter at their 3' end and
##   bowtie2 --end-to-end fails to align them below ~125 bp (02_fraglen: min 125-131 bp, mode 154 bp in all samples;
##   FastQC adapter content 7-27%, up to 27% in the inputs), i.e. mono- and sub-nucleosomes lost, unevenly between samples.
##   With trim60, only fragments < ~55 bp still carry adapter; the fragment length stays the true one (positions of the two mates).
##   60 bp: fixed length, no adapter sequence needed (library kits differ), same read length for studies of reads >= 60 bp (chip_* 2 x 101 bp);
##   cost: slightly lower mappability than 151 bp (repeats). Alternative: cutadapt (authors, GEO), not set up here.
## To check after alignment: overall alignment rate (bowtie2 logs) and fragment length distribution (02_fraglen.Rmd), vs trimno.

# 4. Design. Link here samples and fastqz using .info file...
## samples.R (GSM, in the order of GSE310360_design.tsv) is written from the GEO series; one .info per GSM from the design table:
## the runs of a GSM (column run, ;-separated if several) are joined by commas, as bowtie2 takes them (-1 a_1,b_1 -2 a_2,b_2)
## two .info per GSM: ${gsm}_trim${trim}.info (trim of config, trimmed fastq of step 3, used from now on) and ${gsm}_trimno.info
## (raw fastq, kept for the existing trimno bams and the comparison trimno vs trim60)
source config; echo ${trim}
cat samples.R
cd ~/projects/datashare/${gse}/
rawdir=/home/chuffarf/projects/datashare/${gse}/raw
tail -n +2 ~/projects/${project}/results/${gse}/GSE310360_design.tsv | cut -f1,2 | while read gsm runs
do
  for t in `echo no ${trim} | tr ' ' '\n' | sort -u`
  do
    if [ ${t} = "no" ]; then sfx=""; else sfx="_fastxtrimf${t}"; fi
    r1=`echo ${runs} | tr ';' '\n' | sed "s|^|${rawdir}/|; s|$|_1${sfx}.fastq.gz|" | paste -sd,`
    r2=`echo ${runs} | tr ';' '\n' | sed "s|^|${rawdir}/|; s|$|_2${sfx}.fastq.gz|" | paste -sd,`
    echo " -1 ${r1} -2 ${r2} " > ${gsm}_trim${t}.info
  done
done
ls *_trimno.info | wc -l   # 15 expected
ls *_trim${trim}.info | wc -l   # 15 expected
cat *_trim${trim}.info
## check that the fastq of the .info exist (step 3 done)
cat *_trim${trim}.info | tr ' ,' '\n\n' | grep fastq.gz | while read f; do [ -f ${f} ] || echo "missing: ${f}"; done
cd ~/projects/${project}/results/${gse}/
## generic version (samples deduced from raw/<sample>_R1.fastq.gz, see chip_histurn/00_custom_preprocessing.sh)
# samples=`ls ${rawdir}/*_R1.fastq.gz | xargs -n1 basename | sed 's/_R1\.fastq\.gz$//' | sort -u`

## 5. Align and wiggle
cd ~/projects/${project}/results/${gse}/
## 02_align_fastq_files.py aligns the fastq of <gsm>_trim<trim>.info (trim of config, see step 3): bams <gsm>_end-to-end_trim<trim>_bowtie2_...,
##   read downstream with the same trim (03_peak_calling.py, samples.Rmd, 04_differential_analysis.py); QC: multiqc_trim<trim>.html
snakemake -k -s 02_align_fastq_files.py --cores 16 -pn
# on DRAC
snakemake -k -s 02_align_fastq_files.py --jobs 200  --cluster "sbatch --account=def-trasler --time=6:0:0 --mem-per-cpu=3G --nodes=1 --ntasks=1 --cpus-per-task={threads} "  --latency-wait 60 -pn
## QC is there:
echo ${project}/results/${gse}/multiqc_trim${trim}.html   # multiqc_notrim.html if trim="no"

## 6. Biostat, QC
echo '
COMPUTEFRAGESIZE = TRUE ;
rmarkdown::render("02_fraglen.Rmd")
' | Rscript -

echo '
COUNT = TRUE ;
prefix="tiles5000"   ; rmarkdown::render("03_count.Rmd", output_file=paste0("03_count_", prefix, ".html"))
' | Rscript -


## 7. Peak calling
## 03_peak_calling.py: pooled fragments, one pool per sample group (no samtools merge of bams):
##   bam -> filtered fragments (BEDPE: proper pairs, MAPQ >= 30, |tlen| < 500) -> per-sample subsampling (nfrag // n samples of the group)
##   -> one pool per group (same number of fragments per group) -> macs3 narrow (--call-summits) and broad peaks on each ChIP pool,
##   the input pool as control, at q < 1e-3 ... 1e-99 -> centered-fragment bigwigs (CPM) of each pool
## custom part (included by 03_peak_calling.py): the sample groups, in 03_peak_calling_groups.py, from the template of the default study
##   groups: {group: [samples]}, "input" = the control group; chips: the groups whose peaks are called (all but "input")
cd ~/projects/${project}/results/${gse}/
cp 03_peak_calling_groups.GSE310360.py 03_peak_calling_groups.py   # then edit groups (and chips) for a new study
cat 03_peak_calling_groups.py
## outputs: datashare/${gse}/pool<group>_n<nfrag>.bedpe.gz and _cr_CPM.bw,
##   macs3_output/<chip>_<narrow|broad><q>_peaks.<narrow|broad>Peak (e.g. macs3_output/H3K4me3_narrow1.00e-10_peaks.narrowPeak)
## the features of step 8 read macs3_output/mrg<q>_peaks.narrowPeak (99_peaks.Rmd, prefix peaks<N>) and
##   macs3_output/mrgbroad<q>_peaks.broadPeak (99_fatpeaks.Rmd, prefix fatpeaks<N>): links to the peaks of the chosen group (below)
## launch pipeline on a node:
snakemake -k -s 03_peak_calling.py --cores 16 -pn
# on DRAC
snakemake -k -s 03_peak_calling.py --jobs 200  --cluster "sbatch --account=def-trasler --time=6:0:0 --mem-per-cpu=3G --nodes=1 --ntasks=1 --cpus-per-task={threads} "  --latency-wait 60 -pn

# hack (TODO: solve it)
cd ~/projects/${project}/results/${gse}/macs3_output                 
ls -lha
# ln -s input_me3_narrow1.00e-3_peaks.narrowPeak   mrg1.00e-3_peaks.narrowPeak                 
ln -s input_me3_narrow1.00e-5_peaks.narrowPeak   mrg1.00e-5_peaks.narrowPeak                 
ln -s input_me3_narrow1.00e-10_peaks.narrowPeak  mrg1.00e-10_peaks.narrowPeak                                           
ln -s input_me3_narrow1.00e-25_peaks.narrowPeak  mrg1.00e-25_peaks.narrowPeak                                           
ln -s input_me3_narrow1.00e-50_peaks.narrowPeak  mrg1.00e-50_peaks.narrowPeak                                           
ln -s input_me3_narrow1.00e-99_peaks.narrowPeak  mrg1.00e-99_peaks.narrowPeak                                           
## broad peaks (fatpeaks<N>), same group: for q in 5 10 25 50 99; do ln -sfn input_me3_broad1.00e-${q}_peaks.broadPeak mrgbroad1.00e-${q}_peaks.broadPeak; done
cd ~/projects/${project}/results/${gse}/

## 8. Differential analysis
## snakemake 04_differential_analysis.py: set prefixes, model_func_names, models (formulas on the columns of e, exp_grp.R) and pval_threshs there
##   count (03_count.Rmd) -> features_classes (04_features_classes.Rmd) -> da / da_lf (04_da.Rmd, DESeq2, ewas4combp bed, lfmm latent factors)
##   -> combp (04_combp.Rmd: comb-p DER per seed threshold, and enrichment of the windows p < seed and DER of this seed:
##      cytobands, ChromHMM states, repeats, GO; der_classes_*, der_go_*, der_repeats_*_<thresh>.tsv) -> models (04_models.Rmd, all the models of a prefix)
## features_classes needs the EpiMap and cCRE files (local only): on the cluster, copy features_classes_<prefix>*.tsv there,
##   newer than pf_<prefix>.rds, so that the rule is not run
## FORCE: snakemake -R <rule> (e.g. -R count to recount and redo everything downstream, -R da to redo the models)
## after a killed run: --rerun-incomplete
# cp 04_differential_analysis_sa.GSE310360.py 04_differential_analysis_sa.py
cd ~/projects/${project}/results/${gse}/
snakemake -k -s 04_differential_analysis.py --cores 32 -pn
# on DRAC
snakemake -k -s 04_differential_analysis.py --jobs 50 --cluster "sbatch --account=def-trasler --time=6:0:0 --mem-per-cpu=3G --nodes=1 --ntasks=1 --cpus-per-task={threads} " --latency-wait 60 -pn
## DAG of the rules
snakemake -s 04_differential_analysis.py --rulegraph | dot -Tpdf > dag_rules.pdf







## Back up snippets


# bed form gft
# gffread /home/chuffarf/projects/datashare/genomes/Candida_albicans/IAB/SC5314.A22.haplo/Annotation/Genes/genes.gff -T -o /home/chuffarf/projects/datashare/genomes/Candida_albicans/IAB/SC5314.A22.haplo/Annotation/Genes/genes.gtf
# cat /home/chuffarf/projects/datashare/genomes/Candida_albicans/IAB/SC5314.A22.haplo/Annotation/Genes/genes.gtf  |  awk 'OFS="\t" {if ($3=="CDS") {print $1,$4-1,$5,$10,$6,$7}}' | tr -d '";' > /home/chuffarf/projects/datashare/genomes/Candida_albicans/IAB/SC5314.A22.haplo/Annotation/Genes/genes.bed
# cat /home/chuffarf/projects/datashare/genomes/Candida_albicans/CGD/SC5314.A22/Annotation/Genes/genes.gtf  |  awk 'OFS="\t" {if ($3=="CDS") {print $1,$4-1,$5,$10,$6,$7}}' | tr -d '";' > /home/chuffarf/projects/datashare/genomes/Candida_albicans/CGD/SC5314.A22/Annotation/Genes/genes.bed
# cat /home/chuffarf/projects/datashare/genomes/Homo_sapiens/UCSC/hg38/Annotation/Genes/genes.gtf  |  awk 'OFS="\t" {if ($3=="CDS") {print $1,$4-1,$5,$10,$6,$7}}' | tr -d '";' > /home/chuffarf/projects/datashare/genomes/Homo_sapiens/UCSC/hg38/Annotation/Genes/genes.bed
# 6. 03_metagene.Rmd and so on
source ~/conda_config.sh 
conda activate mnase_env
## set samples in the config.R file then under R:
rmarkdown::render("03_metagene.Rmd")
rmarkdown::render("03_fragment_length.Rmd")
# source(knitr::purl("05_spectral_coverage.Rmd"))
rmarkdown::render("05_spectral_coverage.Rmd")


#7. split bam according to fragment lengths
cd ~/projects/${project}/results/${gse}/
## set targets in 06_split_bam_frag_length.py, then launch pipeline on a node:
snakemake -k -s 06_split_bam_frag_length.py --cores 16 -pn
## or on the dahu cluster:
snakemake -k -s 06_split_bam_frag_length.py  --jobs 50 --cluster "oarsub --project epimed -l nodes=1/core={threads},walltime=6:00:00 "  --latency-wait 60 -pn



rsync -auvP ~/projects/${project}/results/${gse}/ dahu:~/projects/${project}/results/${gse}/
cd ~/projects/${project}/results/${gse}/
snakemake -s ~/projects/${project}/results/${gse}/wf.py --cores 16 -pn
snakemake -s ~/projects/${project}/results/${gse}/wf.py --jobs 49 --cluster "oarsub --project epimed -l nodes=1/core={threads},walltime=6:00:00 "  --latency-wait 60 -pn


### DESIGN
cd ~/projects/datashare/${gse}/
echo " -1 /home/chuffarf/projects/datashare/mmspz/raw/input_rep10_R1_fastxtrimf30.fastq.gz  -2 /home/chuffarf/projects/datashare/mmspz/raw/input_rep10_R2_fastxtrimf30.fastq.gz " > input_rep10_trim30.info 
echo " -1 /home/chuffarf/projects/datashare/mmspz/raw/cth2b_rep11_R1_fastxtrimf30.fastq.gz  -2 /home/chuffarf/projects/datashare/mmspz/raw/cth2b_rep11_R2_fastxtrimf30.fastq.gz " > cth2b_rep11_trim30.info 
echo " -1 /home/chuffarf/projects/datashare/mmspz/raw/cth2b_rep12_R1_fastxtrimf30.fastq.gz  -2 /home/chuffarf/projects/datashare/mmspz/raw/cth2b_rep12_R2_fastxtrimf30.fastq.gz " > cth2b_rep12_trim30.info 
echo " -1 /home/chuffarf/projects/datashare/mmspz/raw/input_rep20_R1_fastxtrimf30.fastq.gz  -2 /home/chuffarf/projects/datashare/mmspz/raw/input_rep20_R2_fastxtrimf30.fastq.gz " > input_rep20_trim30.info 
echo " -1 /home/chuffarf/projects/datashare/mmspz/raw/cth2b_rep21_R1_fastxtrimf30.fastq.gz  -2 /home/chuffarf/projects/datashare/mmspz/raw/cth2b_rep21_R2_fastxtrimf30.fastq.gz " > cth2b_rep21_trim30.info 
echo " -1 /home/chuffarf/projects/datashare/mmspz/raw/cth2b_rep22_R1_fastxtrimf30.fastq.gz  -2 /home/chuffarf/projects/datashare/mmspz/raw/cth2b_rep22_R2_fastxtrimf30.fastq.gz " > cth2b_rep22_trim30.info 
ls -lha
cat *.info
pwd

###
mkdir -p ~/projects/datashare/${gse}/raw/
rsync -auvP dahu:~/projects/datashare/${gse}/raw/multiqc_notrim.html ~/projects/datashare/${gse}/raw/.
open ~/projects/datashare/${gse}/raw/multiqc_notrim.html



## QC is here
echo ~/projects/datashare/${gse}/raw/multiqc_notrim.html
echo ~/projects/${project}/results/${gse}/ 
echo ~/projects/datashare/${gse}

### FASTQ
cd ~/projects/datashare/${gse}/raw/
ls -lha *.fastq.gz

## get results
mkdir -p ~/projects/datashare/${gse}/raw/
rsync -auvP dahu:~/projects/datashare/${gse}/*.txt ~/projects/datashare/${gse}/
rsync -auvP dahu:~/projects/datashare/${gse}/raw/*.html ~/projects/datashare/${gse}/raw/
rsync -auvP dahu:~/projects/datashare/${gse}/multiqc_notrim* ~/projects/datashare/${gse}/
rsync -auvP dahu:~/projects/datashare/${gse}/*_mmq30.bam* ~/projects/datashare/${gse}/ --dry-run


normal_chip_nme2wt_m301 1.338421
normal_chip_nme2wt_m302 1.033158
hghfat_chip_nme2wt_m300 1.550526
hghfat_chip_nme2wt_m303 1.964737
normal_chip_nme2ko_m291 1.093158
normal_chip_nme2ko_m293 1.528421
hghfat_chip_nme2ko_m273 1.419474
hghfat_chip_nme2ko_m292 1.426842



bamCoverage -b in_wt_notrim.srt.bam --extendReads --numberOfProcessors 32 --binSize 4 --minMappingQuality 30 --normalizeUsing None --scaleFactor $sf_in_wt_dm6 -o in_wt_notrim_scalf.bw
bamCoverage -b in_g3_notrim.srt.bam --extendReads --numberOfProcessors 32 --binSize 4 --minMappingQuality 30 --normalizeUsing None --scaleFactor $sf_in_g3_dm6 -o in_g3_notrim_scalf.bw
bamCoverage -b in_g5_notrim.srt.bam --extendReads --numberOfProcessors 32 --binSize 4 --minMappingQuality 30 --normalizeUsing None --scaleFactor $sf_in_g5_dm6 -o in_g5_notrim_scalf.bw
bamCoverage -b ac_wt_notrim.srt.bam --extendReads --numberOfProcessors 32 --binSize 4 --minMappingQuality 30 --normalizeUsing None --scaleFactor $sf_ac_wt_dm6 -o ac_wt_notrim_scalf.bw
bamCoverage -b ac_g3_notrim.srt.bam --extendReads --numberOfProcessors 32 --binSize 4 --minMappingQuality 30 --normalizeUsing None --scaleFactor $sf_ac_g3_dm6 -o ac_g3_notrim_scalf.bw
bamCoverage -b ac_g5_notrim.srt.bam --extendReads --numberOfProcessors 32 --binSize 4 --minMappingQuality 30 --normalizeUsing None --scaleFactor $sf_ac_g5_dm6 -o ac_g5_notrim_scalf.bw
bamCoverage -b cr_wt_notrim.srt.bam --extendReads --numberOfProcessors 32 --binSize 4 --minMappingQuality 30 --normalizeUsing None --scaleFactor $sf_cr_wt_dm6 -o cr_wt_notrim_scalf.bw
bamCoverage -b cr_g3_notrim.srt.bam --extendReads --numberOfProcessors 32 --binSize 4 --minMappingQuality 30 --normalizeUsing None --scaleFactor $sf_cr_g3_dm6 -o cr_g3_notrim_scalf.bw
bamCoverage -b cr_g5_notrim.srt.bam --extendReads --numberOfProcessors 32 --binSize 4 --minMappingQuality 30 --normalizeUsing None --scaleFactor $sf_cr_g5_dm6 -o cr_g5_notrim_scalf.bw





Acc1 Acaca "chr11:84190000-84200000"
Acly       "chr11:100523000-100533000"
Scd1       "chr19:44403000-44413000"
Cebpa      "chr7:35115000-35125000"
Ppargc1a   "chr5:51548000-51558000"
Srebf1     "chr11:60216000-60226000"
Pparg      "chr6:115356000-115366000"
Ppara      "chr15:85731000-85741000"






/Applications/IGV_2.4.16.app/Contents/MacOS/JavaAppLauncher -Xmx750m -jar /Applications/IGV_2.4.16.app/Contents/Java/igv.jar  -g mm10 ~/projects/nme2/results/dapseq/igv_session.xml -p "chr11:84190000-84200000"       # Acc1 Acaca 
/Applications/IGV_2.4.16.app/Contents/MacOS/JavaAppLauncher -Xmx750m -jar /Applications/IGV_2.4.16.app/Contents/Java/igv.jar  -g mm10 ~/projects/nme2/results/dapseq/igv_session.xml -p "chr11:100523000-100533000"     # Acly       
/Applications/IGV_2.4.16.app/Contents/MacOS/JavaAppLauncher -Xmx750m -jar /Applications/IGV_2.4.16.app/Contents/Java/igv.jar  -g mm10 ~/projects/nme2/results/dapseq/igv_session.xml -p "chr19:44403000-44413000"       # Scd1       
/Applications/IGV_2.4.16.app/Contents/MacOS/JavaAppLauncher -Xmx750m -jar /Applications/IGV_2.4.16.app/Contents/Java/igv.jar  -g mm10 ~/projects/nme2/results/dapseq/igv_session.xml -p "chr7:35115000-35125000"        # Cebpa      
/Applications/IGV_2.4.16.app/Contents/MacOS/JavaAppLauncher -Xmx750m -jar /Applications/IGV_2.4.16.app/Contents/Java/igv.jar  -g mm10 ~/projects/nme2/results/dapseq/igv_session.xml -p "chr5:51548000-51558000"        # Ppargc1a   
/Applications/IGV_2.4.16.app/Contents/MacOS/JavaAppLauncher -Xmx750m -jar /Applications/IGV_2.4.16.app/Contents/Java/igv.jar  -g mm10 ~/projects/nme2/results/dapseq/igv_session.xml -p "chr11:60216000-60226000"       # Srebf1     
/Applications/IGV_2.4.16.app/Contents/MacOS/JavaAppLauncher -Xmx750m -jar /Applications/IGV_2.4.16.app/Contents/Java/igv.jar  -g mm10 ~/projects/nme2/results/dapseq/igv_session.xml -p "chr6:115356000-115366000"      # Pparg      
/Applications/IGV_2.4.16.app/Contents/MacOS/JavaAppLauncher -Xmx750m -jar /Applications/IGV_2.4.16.app/Contents/Java/igv.jar  -g mm10 ~/projects/nme2/results/dapseq/igv_session.xml -p "chr15:85731000-85741000"       # Ppara      







/Applications/IGV_2.4.16.app/Contents/MacOS/JavaAppLauncher -Xmx750m -jar /Applications/IGV_2.4.16.app/Contents/Java/igv.jar  -g mm10 igv_session.xml -p "chr11:84190000-84200000"       # Acc1 Acaca 
