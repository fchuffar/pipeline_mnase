source ~/conda_config.sh
# conda create -n mnase_env
conda activate mnase_env
mamba install -c bioconda -c conda-forge -c r snakemake=7.* samtools bedtools fastqc libxcrypt libxcrypt1 multiqc fastq-screen fastx_toolkit bowtie2 deeptools r-base libopenblas bioconductor-geoquery bioconductor-affy bioconductor-biobase r-seqinr r-rcpparmadillo r-devtools r-fastmap r-matrix r-kernsmooth r-catools r-gtools r-nortest r-survival r-beanplot r-gplots r-dbi snakemake=7.* macs3 subread bioconductor-deseq2 bioconductor-annotatr bioconductor-vplotr r-openxlsx r-writexls toolshed interlap bioconductor-txdb.hsapiens.ucsc.hg38.knowngene bioconductor-org.hs.eg.db bioconductor-jaspar2022 bioconductor-biostrings bioconductor-tfbstools r-remotes gsl r-mclust bioconductor-go.db r-rcppeigen r-foreach r-rspectra
# -c anaconda 
# devtools::install_github("mtmorgan/DirichletMultinomial")
# R CMD INSTALL ~/projects/epimedtools/
# R CMD INSTALL ~/projects/lfmm/

# devtools::install_github("fchuffar/epimedtools")
# devtools::install_github("fchuffar/deeptoolsr")
# mamba install -c anaconda -c bioconda -c conda-forge -c r r-fork
# devtools::install_github("fchuffar/bot")


conda create -n deeptools_env \
  python=3.9 \
  numpy=1.23.5 \
  -c anaconda -c bioconda -c conda-forge -c r 
conda create -n deeptools_env 
conda activate deeptools_env
mamba install  -c anaconda -c bioconda -c conda-forge -c r python=3.9 numpy=1.23.5 deeptools



# # conda deactivate
# # rm -Rf /summer/epistorage/miniconda3/*
# # ~/Miniconda3-latest-Linux-x86_64.sh -u -p /summer/epistorage/minconda3/*
# # ~/Miniconda3-latest-Linux-x86_64.sh -u -p /summer/epistorage/miniconda3 -b
# # conda update -n base -c defaults conda
#
# __conda_setup="$('/summer/epistorage/miniconda3/bin/conda' 'shell.bash' 'hook' 2> /dev/null)"
# if [ $? -eq 0 ]; then
#    eval "$__conda_setup"
# else
#    if [ -f "/summer/epistorage/miniconda3/etc/profile.d/conda.sh" ]; then
#        . "/summer/epistorage/miniconda3/etc/profile.d/conda.sh"
#    else
#        export PATH="/summer/epistorage/miniconda3/bin:$PATH"
#    fi
# fi
# unset __conda_setup


# conda create --name mnase_env
conda activate mnase_env


# conda install  -c bioconda snakemake fastqc samtools star deeptools
# pip install --upgrade snakemake
# conda install -c bioconda -c conda-forge multiqc
#
# conda install -c bioconda bowtie2
# conda install -c bioconda fastx_toolkit
#
# conda install -c r -c bioconda \
#   r-base=3.6.1          \
#   r-rmarkdown           \
#   r-devtools            \
#   r r-xml               \
#   bioconductor-Biobase  \
#   bioconductor-affy     \
#   bioconductor-GEOquery
#
#
# conda install -c bioconda bioconductor-deseq2
#
# install.packages("https://cran.r-project.org/src/contrib/Archive/locfit/locfit_1.5-9.tar.gz")
#
#
# # # https://github.com/fchuffar/epimedtools
# # Sys.sete