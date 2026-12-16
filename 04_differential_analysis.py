import os
import re
exec(open("config").read())

# Differential analysis CP vs SD (replaces the R loops of 00_custom_preprocessing.sh):
#   03_count.Rmd (featureCounts, FRiP, tss_ratio)
#   03_gc_slope.Rmd (GC bias of the libraries on control tiles of gc_prefix, e_gc_slope.rds)
#   04_gcapc.Rmd (GC normalization factors of the peaks from the gcapc mixture fitted on tiles, nf_gcapc_<tile_prefix>_<prefix>.rds, models deseq2gcapc<tile_prefix>)
#   -> 04_da.Rmd (DESeq2, ewas4combp bed; lfmm latent factors e_LF<i>_*.rds) -> 04_combp.Rmd (comb-p DER, per seed threshold,
#      and enrichment of the windows p < seed and DER of this seed in cytobands, ChromHMM states, repeats and GO)
#   -> 04_models.Rmd (all the models of a prefix: DER and their overlap, l2fc vs distance to TSS, l2fc correlation, tss_ratio vs status within strata)
# Models with LF<i> terms use the latent factors of the same model without them (exp_grp.R reads them under the name of that model):
#   rule da_lf depends on them; only the models without LF terms (rule da) write latent factors.
# RUVg (04_ruv.Rmd, models with W<i> terms) and the non positional feature sets (da_nopos) are disabled (rules commented below).
# Each Rmd is rendered from a uniquely named copy (.render_XXXXXXXX.Rmd): parallel renders of the same Rmd would share <Rmd>.knit.md.
# FORCE=TRUE of the former loop: snakemake -R <rule> (e.g. -R count to recount and redo everything downstream).
# 04_features_classes.Rmd (rule features_classes, right after count: features_classes_<prefix>*.tsv, needed by 04_combp.Rmd)
#   needs the EpiMap and cCRE files (local): on the cluster, copy features_classes_<prefix>*.tsv there.
#
# snakemake -k -s 04_differential_analysis.py --cores 16 -pn
# on DRAC
# snakemake -k -s 04_differential_analysis.py --jobs 50 --cluster "sbatch --account=def-trasler --time=6:0:0 --mem-per-cpu=3G --nodes=1 --ntasks=1 --cpus-per-task={threads} " --latency-wait 60 -pn

include: "04_differential_analysis_sa.py"   # prefixes, model_func_names, models, pval_threshs, count
lf_k         = 10        # latent factors written by 04_da.Rmd (lf_k, default 10): the formulas can use LF1..LF<lf_k>

# the permuted models (models_rnd of 04_differential_analysis_sa.py, built by exp_grp.R) stop after da: they are
#   there for the null distribution of the per-feature statistics (04_random.Rmd), not for DER. Listed by name
#   rather than matched on a substring, because the permuted term is named after the permuted variable
#   (fi_grouprnd<i>, log2DDEugg44rnd<i>, ...). models_rnd must hold EVERY permuted family: anything missing from it
#   goes through comb-p, its enrichments and 04_models.Rmd.
models_rnd   = models_rnd if "models_rnd" in dir() else []
models_combp = [model for model in models if model not in models_rnd]

ewas     = ["ewas4combp_"+gse+"_"+prefix+"_"+model_func_name+"_~"+model+".bed"                      for prefix in prefixes for model in models for model_func_name in model_func_names]
ders     = ["dmrcombp_"+prefix+"_"+model_func_name+"_~"+model+"_"+thresh+".regions-t.bed"          for prefix in prefixes for model in models_combp for model_func_name in model_func_names for thresh in pval_threshs]
models_html = ["04_models_"+prefix+".html"                                                       for prefix in prefixes]

wildcard_constraints:
  prefix  = "[a-z]+[0-9]+(?:q[0-9]+)?",   # <features><N>[q<M>]: 99_<features>.Rmd with parameter N, counted with featureCounts -Q M (30 by default)
  # model terms: letters with optional digits and _suffix (tss_ratio, W1, Wpaper1, LF1), joined by +; the threshold contains a dot
  formula = "[A-Za-z]+[0-9]*(_[A-Za-z0-9]+)*(\\+[A-Za-z]+[0-9]*(_[A-Za-z0-9]+)*)*",
  thresh  = "0\\.[0-9]+"

# render an Rmd with R variables, from a uniquely named copy in the project dir (children are found, parallel renders do not share <Rmd>.knit.md)
def render(rmd, rvars, html):
  return """
tmprmd=$(mktemp -p . --suffix=.Rmd .render_XXXXXXXX)
trap "rm -f $tmprmd" EXIT
cp """+rmd+""" $tmprmd
Rscript -e '""" + rvars + """ rmarkdown::render("'$tmprmd'", output_file="""+'"'+html+'"'+""")'
"""

env = """
set +u
source ~/conda_config.sh
conda activate mnase_env
set -u
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
"""

localrules: target

rule target:
    threads: 1
    message: "-- Rule target completed. --"
    input:
      ewas,
      ders,
      models_html,
    shell:"""
echo workflow \"04_differential_analysis.py\" completed at `date`.
          """


# inputs of the count of <prefix>: what the counts really depend on, so that new peaks or new bams trigger the recount and
#   everything downstream (no need to remove the rds by hand); snakemake compares the dates (a symlink: the latest of link and target)
#   - the bams counted (e$bam of samples.Rmd: <sample>_end-to-end_trim<trim>_..._srt.bam, trim of config, "60" by default)
#   - peaks<N>[q<M>] (99_peaks.Rmd): the macs3 narrow peaks at q < 1e-<N>, macs3_output/mrg1.00e-<N>_peaks.narrowPeak, and
#     fatpeaks<N> (99_fatpeaks.Rmd): the broad peaks, macs3_output/mrgbroad1.00e-<N>_peaks.broadPeak (links to the peaks of a group,
#     see 00_preprocessing.sh step 7); tiles, rmsk, ...: the genome only, nothing more to declare
if "trim" not in globals(): trim = "60"
def c(*args): return list(args)   # to read samples.R
exec(open("samples.R").read())
bams = ["/home/chuffarf/projects/datashare/"+gse+"/"+s+"_end-to-end_trim"+trim+"_bowtie2_"+species+"_"+annotation+"_"+version+"_srt.bam" for s in samples]
def count_inputs(wildcards):
  ret = {"rmd": "03_count.Rmd", "bams": bams}
  m = re.match(r"^(peaks|fatpeaks)([0-9]+)(?:q[0-9]+)?$", wildcards.prefix)
  if m and m.group(1) == "peaks":       # narrow peaks (99_peaks.Rmd)
    ret["peaks"] = "macs3_output/mrg1.00e-"+m.group(2)+"_peaks.narrowPeak"
  if m and m.group(1) == "fatpeaks":    # broad peaks (99_fatpeaks.Rmd)
    ret["peaks"] = "macs3_output/mrgbroad1.00e-"+m.group(2)+"_peaks.broadPeak"
  return ret

rule count:
    # featureCounts on the features of <prefix> (COUNT = TRUE), FRiP and tss_ratio
    input: unpack(count_inputs)
    output:
      html       = "03_count_{prefix}.html",
      raw_counts = "datashare/"+gse+"/raw_counts_{prefix}.rds",
      frip       = "e_frip_{prefix}.rds",
      tss_ratio  = "e_tss_ratio_{prefix}.rds",
      pf         = "datashare/"+gse+"/pf_{prefix}.rds",
    threads: 32
    shell: env + render("03_count.Rmd", 'COUNT = '+count+'; prefix = "{wildcards.prefix}";', "{output.html}")

fc_outputs = ["", "_annot", "_genome", "_genes", "_go_bp", "_go_background", "_rmsk", "_repeats", "_chromhmm", "_shuffled"]
rule features_classes:
    # classes of the features of <prefix> (TSS, cCRE, EpiMap, repeats), their annotation (cytoband, ChromHMM, nearest gene, GO) and the genome
    #   references, read by 04_combp.Rmd (enrichment); right after count (pf_<prefix>.rds). Needs the EpiMap and cCRE files (local): on the cluster,
    #   copy features_classes_<prefix>*.tsv there (newer than pf_<prefix>.rds, so that the rule is not run).
    # COMPUTEFEATCLASSES = TRUE: overlaps computed, not read back from former tsv files (snakemake removes the outputs before the job anyway)
    input:
      rmd = "04_features_classes.Rmd",
      pf  = "datashare/"+gse+"/pf_{prefix}.rds",
    output:
      html = "04_features_classes_{prefix}.html",
      tsv  = ["features_classes_{prefix}"+s+".tsv" for s in fc_outputs],
    threads: 4
    shell: env + render("04_features_classes.Rmd", 'gse = "'+gse+'"; prefix = "{wildcards.prefix}"; COMPUTEFEATCLASSES = TRUE;', "{output.html}")

# tiles of the gcapc mixture: always raw_counts_<tile_prefix>.rds and pf_<tile_prefix>.rds of rule count, so that the tiles are
#   recounted like the peaks (new bams, e.g. another trim); no shortcut through an existing <tile_prefix>_count.txt any more: it could
#   be the table of former bams (e.g. trimno), not declared as depending on them. Long (the tiles are counted first, once per bams).
def gcapc_inputs(wildcards):
  return {
    "rmd":        "04_gcapc.Rmd",
    "raw_counts": "datashare/"+gse+"/raw_counts_"+wildcards.prefix+".rds",
    "pf":         "datashare/"+gse+"/pf_"+wildcards.prefix+".rds",
    "tiles":      "datashare/"+gse+"/raw_counts_"+wildcards.tile_prefix+".rds",
    "tiles_pf":   "datashare/"+gse+"/pf_"+wildcards.tile_prefix+".rds",
  }

rule gcapc:
    # GC normalization factors of the peaks of <prefix>: gcapc mixture (background / signal) fitted per sample on the tiles of <tile_prefix>,
    #   signal curve read at the GC of each peak (04_gcapc.Rmd); used by the models deseq2gcapc<tile_prefix> (da_inputs)
    input: unpack(gcapc_inputs)
    output:
      html   = "04_gcapc_{tile_prefix}_{prefix}.html",
      nf     = "nf_gcapc_{tile_prefix}_{prefix}.rds",
      curves = "gcapc_curves_{tile_prefix}_{prefix}.rds",
    wildcard_constraints:
      tile_prefix = "tiles[0-9]+",
    threads: 8   # single threaded; 8 cpus for the memory of the tiles x samples matrix (--mem-per-cpu=3G)
    shell: env + render("04_gcapc.Rmd", 'gse = "'+gse+'"; tile_prefix = "{wildcards.tile_prefix}"; peak_prefix = "{wildcards.prefix}";', "{output.html}")

# disabled; to re-enable: restore ruv_sets, ruv_froms, r_ruv_froms and k_max (git history), the W inputs of da_inputs and r_ruv_froms in the shells
# rule ruv:
#     # RUVg factors 1..k_max from the ctl_frac least significant features of the first-pass model ~<formula> (estimated on its samples)
#     input:
#       rmd  = "04_ruv.Rmd",
#       ewas = "ewas4combp_"+gse+"_{prefix}_{model_func_name}_~{formula}.bed",
#     output:
#       html = "04_ruv_{prefix}_{model_func_name}_~{formula}.html",
#       w    = ["e_W"+str(i)+"_{prefix}_{model_func_name}_~{formula}_ctl25.rds" for i in range(1, k_max + 1)],
#     threads: 4
#     shell: env + render("04_ruv.Rmd", 'prefix = "{wildcards.prefix}"; model_func_name = "'+model_func_name+'"; ruv_formula = "~{wildcards.formula}"; k_max = '+str(k_max)+';', "{output.html}")


def da_inputs(wildcards):
  ret = {
    "rmd":        "04_da.Rmd",
    "raw_counts": "datashare/"+gse+"/raw_counts_"+wildcards.prefix+".rds",
  }
  # GC bias of the libraries (exp_grp.R reads e_gc_slope_<prefix>.rds, else the common e_gc_slope.rds), made by 03_gc_slope.Rmd (no rule)
  if re.search("(^|\\+)gc_slope($|\\+)", wildcards.formula):
    ret["gc_slope"] = "e_gc_slope.rds"
  # latent factors: a model with LF<i> terms uses the factors of the same model without them (written by its da job)
  if re.search("(^|\\+)LF[0-9]", wildcards.formula):
    src = lf_source(wildcards.formula)
    ret["lf_src"] = ["e_LF"+str(i)+"_"+wildcards.prefix+"_{model_func_name}_~"+src+"_lfmm.rds" for i in range(1, lf_k + 1)]
  # GC normalization factors (deseq2gcapc<tile_prefix>): nf_gcapc_<tile_prefix>_<prefix>.rds, made by rule gcapc (04_gcapc.Rmd)
  if wildcards.model_func_name.startswith("deseq2gcapc"):
    ret["nf"] = "nf_gcapc_"+wildcards.model_func_name[len("deseq2gcapc"):]+"_"+wildcards.prefix+".rds"
  return ret

# model without its LF<i> terms (the model the latent factors come from)
def lf_source(formula):
  return re.sub("\\+LF[0-9]+", "", formula)

da_render = render("04_da.Rmd", 'gse = "'+gse+'"; prefix = "{wildcards.prefix}"; model_func_name = "{wildcards.model_func_name}"; model_formula = "~{wildcards.formula}";', "{output.html}")

rule da:
    # DESeq2 ~<formula>, coefficient status_CP_vs_SD (or status_<subset>_CP_vs_SD), results table and ewas bed for comb-p (positional feature sets);
    # formula without LF<i> terms: also its lfmm latent factors (04_da.Rmd, section "Latent factors"), read by the models <formula>+LF1+...
    input: unpack(da_inputs)
    output:
      html = "04_da_"+gse+"_{prefix}_{model_func_name}_~{formula}.html",
      tsv  = "da_"+gse+"_{prefix}_{model_func_name}_~{formula}.tsv",
      ewas = "ewas4combp_"+gse+"_{prefix}_{model_func_name}_~{formula}.bed",
      lf   = ["e_LF"+str(i)+"_{prefix}_{model_func_name}_~{formula}_lfmm.rds" for i in range(1, lf_k + 1)],
    wildcard_constraints:
      formula = "(?!.*\\+LF[0-9])[A-Za-z]+[0-9]*(_[A-Za-z0-9]+)*(\\+[A-Za-z]+[0-9]*(_[A-Za-z0-9]+)*)*",
    threads: 4
    shell: env + da_render

rule da_lf:
    # same as da for a formula with LF<i> terms: the latent factors are those of the formula without them (input lf_src, read by exp_grp.R), none written
    input: unpack(da_inputs)
    output:
      html = "04_da_"+gse+"_{prefix}_{model_func_name}_~{formula}.html",
      tsv  = "da_"+gse+"_{prefix}_{model_func_name}_~{formula}.tsv",
      ewas = "ewas4combp_"+gse+"_{prefix}_{model_func_name}_~{formula}.bed",
    wildcard_constraints:
      formula = "(?=.*\\+LF[0-9])[A-Za-z]+[0-9]*(_[A-Za-z0-9]+)*(\\+[A-Za-z]+[0-9]*(_[A-Za-z0-9]+)*)*",
    threads: 4
    shell: env + da_render

# disabled; to re-enable: restore nopos_features, nopos_re, nopos_da and the target_rmsk rule (git history)
# rule da_nopos:
#     # DESeq2 on a non positional feature set (comb-p threshold 0): results table only, size factors on all the features (deseq2) or on the controls (deseq2ctl)
#     input: unpack(da_inputs)
#     output:
#       html = "04_da_"+gse+"_{prefix}_{mfn}_~{formula}.html",
#       tsv  = "da_"+gse+"_{prefix}_{mfn}_~{formula}.tsv",
#     wildcard_constraints:
#       prefix = nopos_re,
#       mfn    = "deseq2(?:ctl)?",
#     threads: 4
#     shell: env + render("04_da.Rmd", 'gse = "'+gse+'"; prefix = "{wildcards.prefix}"; model_func_name = "{wildcards.mfn}"; model_formula = "~{wildcards.formula}"; '+r_ruv_froms+'', "{output.html}")


rule combp:
    # comb-p DER, seed threshold <thresh>; enrichment of the windows p < <thresh> and of the DER up / down in cytobands, ChromHMM states (ESC,
    #   placenta, testis), repeats and GO (features_classes_<prefix>*.tsv from rule features_classes, 04_features_classes.Rmd)
    input:
      rmd     = "04_combp.Rmd",
      ewas    = "ewas4combp_"+gse+"_{prefix}_{model_func_name}_~{formula}.bed",
      da      = "da_"+gse+"_{prefix}_{model_func_name}_~{formula}.tsv",
      classes = "features_classes_{prefix}.tsv",
      annot   = "features_classes_{prefix}_annot.tsv",
      genome  = "features_classes_{prefix}_genome.tsv",
      genes   = "features_classes_{prefix}_genes.tsv",
      go      = "features_classes_{prefix}_go_bp.tsv",
      rmsk    = "features_classes_{prefix}_rmsk.tsv",
    output:
      html    = "04_combp_"+gse+"_{prefix}_{model_func_name}_~{formula}_{thresh}.html",
      regions = "dmrcombp_{prefix}_{model_func_name}_~{formula}_{thresh}.regions-t.bed",
      slk     = "dmrcombp_{prefix}_{model_func_name}_~{formula}_{thresh}.slk.bed.gz",
      tsv     = "der_classes_{prefix}_{model_func_name}_~{formula}_{thresh}.tsv",
      go      = "der_go_{prefix}_{model_func_name}_~{formula}_{thresh}.tsv",
      rep     = "der_repeats_{prefix}_{model_func_name}_~{formula}_{thresh}.tsv",
    threads: 4
    shell: env + render("04_combp.Rmd", 'gse = "'+gse+'"; prefix = "{wildcards.prefix}"; model_func_name = "{wildcards.model_func_name}"; model_formula = "~{wildcards.formula}"; pval_thresh = "{wildcards.thresh}";', "{output.html}")


rule models:
    # all the models of a prefix: DER and their overlap, l2fc vs distance to TSS, l2fc correlation between models, tss_ratio vs status within strata
    input:
      rmd  = "04_models.Rmd",
      ewas = lambda wildcards: ["ewas4combp_"+gse+"_"+wildcards.prefix+"_"+model_func_name+"_~"+model+".bed" for model in models_combp for model_func_name in model_func_names],
      ders = lambda wildcards: ["dmrcombp_"+wildcards.prefix+"_"+model_func_name+"_~"+model+"_"+thresh+".regions-t.bed" for model in models_combp for thresh in pval_threshs for model_func_name in model_func_names],
    output:
      html = "04_models_{prefix}.html",
    threads: 1
    shell: env + render("04_models.Rmd", 'gse = "'+gse+'"; prefix = "{wildcards.prefix}"; model_func_names = c("'+'", "'.join(model_func_names)+'"); pval_threshs = c("'+'", "'.join(pval_threshs)+'"); models = c("~'+'", "~'.join(models_combp)+'");', "{output.html}")
