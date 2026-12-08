# sample groups (GSE310360_design.tsv)
groups = {
  "H3K27ac" : ["GSM9294613", "GSM9294615", "GSM9294617"],
  "H3K4me3" : ["GSM9294619", "GSM9294622", "GSM9294625"],
  "H3K27me3": ["GSM9294620", "GSM9294623", "GSM9294626"],
  "input_ac"   : ["GSM9294614", "GSM9294616", "GSM9294618"],
  "input_me3"   : ["GSM9294621", "GSM9294624", "GSM9294627"],
}
chips = groups #[grp for grp in groups if grp != "input"]
