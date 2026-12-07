import os 
exec(open("config").read())

def get_files(src_dir, src_suffix, dest_dir, dest_suffix):
  files = [f for f in os.listdir(os.path.expanduser(src_dir)) if re.match("^.*"+src_suffix+"$", f)]
  files = [x.replace(src_suffix, dest_suffix) for x in files ]
  return [os.path.join(os.path.expanduser(dest_dir), f) for f in files]

fastq_trim30_R1 = get_files("~/projects/datashare/"+gse+"/raw", "1.fastq.gz", "~/projects/datashare/"+gse+"/raw", "1_fastxtrimf30.fastq.gz")
fastq_trim30_R2 = get_files("~/projects/datashare/"+gse+"/raw", "2.fastq.gz", "~/projects/datashare/"+gse+"/raw", "2_fastxtrimf30.fastq.gz")
# fastq_trim30 = get_files("~/projects/datashare/"+gse+"/raw", ".fastq.gz", "~/projects/datashare/"+gse+"/raw", "_fastxtrimf30.fastq.gz")

fastq_trim60_R1 = get_files("~/projects/datashare/"+gse+"/raw", "_1.fastq.gz", "~/projects/datashare/"+gse+"/raw", "_1_fastxtrimf60.fastq.gz")
fastq_trim60_R2 = get_files("~/projects/datashare/"+gse+"/raw", "_2.fastq.gz", "~/projects/datashare/"+gse+"/raw", "_2_fastxtrimf60.fastq.gz")
fastqc_trim60 = [f.replace(".fastq.gz", "_fastqc.zip") for f in fastq_trim60_R1 + fastq_trim60_R2]

# fastqc of the raw fastq only (the trimmed fastq have their own list above)
fastqc = [f.replace(".fastq.gz", "_fastqc.zip") for f in get_files("~/projects/datashare/"+gse+"/raw", "_[12].fastq.gz", "~/projects/datashare/"+gse+"/raw", "_[12].fastq.gz")]


localrules: target

foo=version # patch for bug in target shell
rule target:
    threads: 1
    message: "-- Rule target completed. --"
    input:
      fastqc,
      # fastq_trim30,
      # fastq_trim30_R1,
      # fastq_trim30_R2,
      fastq_trim60_R1,   # trim60: reads cut to their first 60 bases (adapter in the reads only for fragments < 60 bp)
      fastq_trim60_R2,
      fastqc_trim60,
      # "/home/chuffarf/projects/datashare/GSE55819/raw/SRR1647907_fastxtrimf30.fastq.gz",
      # "/home/chuffarf/projects/datashare/GSE55819/raw/SRR1647908_fastxtrimf30.fastq.gz",
      # "/home/chuffarf/projects/datashare/GSE55819/raw/SRR1647909_fastxtrimf30.fastq.gz",
      # "/home/chuffarf/projects/datashare/GSE55819/raw/SRR1647910_fastxtrimf30.fastq.gz",

    shell:"""
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

multiqc --force -o . -n multiqc_trim_fastq_files \
  ~/projects/datashare/"""+gse+"""/raw/*_fastqc.zip \
  # ~/projects/datashare/"""+gse+"""/raw/*_screen.txt \

          """



rule trim_fastxtoolkit:
    # keeps the first {trim} bases of each read (reads shorter than {trim} are kept as they are, no read removed:
    # R1 and R2 stay paired). Fixed length, no adapter sequence needed: the reads of a fragment longer than {trim} bp
    # no longer contain adapter, so bowtie2 --end-to-end aligns fragments down to ~{trim} bp (vs ~125 bp for trimno, 2 x 151 bp).
    wildcard_constraints:
      prefix = ".*_[12]",
      trim = "[0-9]+",
    input:
      fastqgz="{path}/raw/{prefix}.fastq.gz",
    output:
      fastqgz="{path}/raw/{prefix}_fastxtrimf{trim}.fastq.gz",
    threads: 1
    shell:"""
set +u
source ~/conda_config.sh
conda activate mnase_env
set -u

tmpfile=$(mktemp /var/tmp/tmp_trimed_file_XXXXXXXXXX.fq.gz)
echo computing $tmpfile ...
gunzip -c {input.fastqgz} | fastx_trimmer -l {wildcards.trim} -Q33 -z -o $tmpfile
echo move $tmpfile to output.
cp $tmpfile {output.fastqgz}
rm $tmpfile
    """

rule fastqc:
    input:  fastqgz="{path}/raw/{prefix}.fastq.gz"
    output: zip="{path}/raw/{prefix}_fastqc.zip",
            html="{path}/raw/{prefix}_fastqc.html"
    threads: 1
    shell:"""
set +u
source ~/conda_config.sh 
conda activate mnase_env
set -u

fastqc {input.fastqgz}
# fastq_screen --aligner bowtie2 --outdir {wildcards.path}/raw/ --threads {threads} {input.fastqgz}
"""








