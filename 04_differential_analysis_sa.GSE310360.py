# parameters of 04_differential_analysis.py (included by it): feature sets, normalizations, models and comb-p seeds
prefixes        = ["peaks5", "peaks10", "peaks25"]
model_func_names = ["deseq2", "deseq2gcapctiles1000"]   # positional pipeline (count -> da -> combp -> models)
model_func_names = ["deseq2gcapctiles1000"]   # positional pipeline (count -> da -> combp -> models)
models = [
  "mark",                              
  # "status",                    
  # "status+LF1",                
  # "status+LF1+LF2",            
  # "status+LF1+LF2+LF3",        
  # "status+LF1+LF2+LF3+LF4",    
  # "status+LF1+LF2+LF3+LF4+LF5",
  # "status+study+experimenter",                              
  # "status+study+experimenter+LF1",                              
  # "status+study+experimenter+LF1+LF2",                              
  # "status+study+experimenter+LF1+LF2+LF3",                              
  # "status+study+experimenter+LF1+LF2+LF3+LF4",                              
  # "status+study+experimenter+LF1+LF2+LF3+LF4+LF5",                              
]
pval_threshs = ["0.05", "0.01", "0.001", "0.0001"]
pval_threshs = ["0.05", "0.01"]
pval_threshs = ["0.05"]
# rule count (03_count.Rmd): "TRUE" runs featureCounts, "FALSE" reads back the counts already there (<prefix>_count.txt)
count = "TRUE"
