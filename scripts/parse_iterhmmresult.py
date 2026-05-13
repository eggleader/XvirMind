import pandas as pd
from pathlib import Path
import os
import sys
import numpy as np


def filt_motifcov(itersearch_path):
    hmmsearch_cols_clean = 'target_name target_accession tlen query_name query_accession qlen seq_evalue seq_score seq_bias domain_# domain_of domain_c-evalue domain_i-evalue domain_score domain_bias hmm_start hmm_end aln_start aln_end env_start env_end acc desc'.split()
    iterpaths = list(Path(itersearch_path).glob('Iteration_*/*.domtblout'))
    fulliter = pd.concat(list(map(lambda x: pd.read_table(x, comment='#', delim_whitespace=True, names=hmmsearch_cols_clean), iterpaths)))
    
    fulliter['iteration'] = fulliter['query_name'].apply(lambda x: x[-1]).astype(int) + 1
    fulliter['target_name_withquery'] = fulliter['target_name'] + '_' + fulliter['query_name']
    
    covresult = []
    keep_bestlist = fulliter.sort_values('seq_score', ascending=False).drop_duplicates('target_name')['target_name_withquery']
    fulliter_bestresult = fulliter[fulliter['target_name_withquery'].isin(keep_bestlist)]
    for seq, seqdf in fulliter_bestresult.groupby('target_name'):
        profilemin = 99999999999
        profilemax = 0
        hmmlen = seqdf.loc[seqdf.index[0],'qlen']
        seqvec = np.zeros(hmmlen)
        for index, record in seqdf.iterrows():
            seqvec[record['hmm_start']:record['hmm_end']] = 1
            if record['hmm_start'] < profilemin:
                profilemin = record['hmm_start']
            if record['hmm_end'] > profilemax:
                profilemax = record['hmm_end']
        cov = np.count_nonzero(seqvec) / seqvec.size
        covresult.append([seq, record['query_name'], profilemin, profilemax, cov])
        
    
    fulliter_domaincov_sum = pd.DataFrame(covresult, columns=['qorfid', 'besthit_hmm', 'Profile_start', 'Profile_end', 'Profile_cov'])
    fulliter_domaincov_sum['qseqid'] = fulliter_domaincov_sum['qorfid'].apply(lambda x: '_'.join(x.split('_')[:-1]))
    fulliter_domaincov_sum['valid_Profile_cov'] = False
    fulliter_domaincov_sum.loc[fulliter_domaincov_sum.Profile_cov >= 0.50, 'valid_Profile_cov'] = True
    #fulliter_domaincov_sum = fulliter_domaincov_sum[['qseqid', 'target_name', 'Profile_cov', 'valid_Profile_cov']]
    bestorflist = list(fulliter_domaincov_sum['qorfid'])
    return fulliter_domaincov_sum, bestorflist


def func_caller(virusidentify_type):
    if virusidentify_type == 'RNA':
        fulliter_domaincov_sum, bestorflist = filt_motifcov('output_rna')
        fulliter_domaincov_sum['viral_type'] = 'RNA'
    elif virusidentify_type == 'DNA':
        fulliter_domaincov_sum, bestorflist = filt_motifcov('output_dna')
        fulliter_domaincov_sum['viral_type'] = 'DNA'
    else:
        fulliter_domaincov_sum_rna, bestorflist_rna = filt_motifcov('output_rna')
        fulliter_domaincov_sum_rna['viral_type'] = 'RNA'
        fulliter_domaincov_sum_dna, bestorflist_dna = filt_motifcov('output_dna')
        fulliter_domaincov_sum_dna['viral_type'] = 'DNA'
        fulliter_domaincov_sum = pd.concat([fulliter_domaincov_sum_rna, fulliter_domaincov_sum_dna], axis=0)
        bestorflist = bestorflist_rna + bestorflist_dna

    return fulliter_domaincov_sum, bestorflist


if __name__ == '__main__':
    assert len(sys.argv) == 2, "Invalid number of parameters"
    virusidentify_type = sys.argv[1]
    fulliter_domaincov_sum, bestorflist = func_caller(virusidentify_type)
    fulliter_domaincov_sum = fulliter_domaincov_sum.sort_values('Profile_cov', ascending=False).drop_duplicates('qseqid')
    bestcontiglist = list(map(lambda x: '_'.join(x.split('_')[:-1]), bestorflist))
    fulliter_domaincov_sum.to_csv('./coverage.csv', index=False)
    Path('./putative_markerproteins.seqid.list').open('w').write('\n'.join(fulliter_domaincov_sum['qorfid']))
    Path('./putative_viralcontigs.seqid.list').open('w').write('\n'.join(fulliter_domaincov_sum['qseqid']))