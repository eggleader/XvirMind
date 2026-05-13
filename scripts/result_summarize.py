import pandas as pd
import numpy as np
import sys
import re
from tqdm import tqdm
from multiprocessing.pool import Pool
import time
import os

try:
    depth_result = sys.argv[1]
    blast_result = sys.argv[2]
    samplelist = sys.argv[3]
    output = sys.argv[4]
except:
    raise KeyError('Lack of input parameters!')

# %%
taxonomy = pd.read_csv('/jdfssz1/ST_HEALTH/P20Z10200N0206/renzirui/DATABASE/EukaMarker/taxonomy/full.csv')

taxonomy.columns = ['rname'] + list(taxonomy.columns)[1:]
taxonomy['marker_clean'] = taxonomy['marker'].apply(lambda x: x.split('-')[0])

# %%
coverage_data = pd.read_table(depth_result, header=None, names='sn rname startpos endpos numreads covbases coverage meandepth meanbaseq meanmapq'.split())
coverage_data['rcontig'] = coverage_data['rname'].apply(lambda x:x.split('_')[0])
coverage_data['sn-query'] = coverage_data['sn'] + '-' + coverage_data['rname']

coverage_data

# %%
cvgdata_merge_taxonomy = pd.merge(coverage_data, taxonomy, on='rname', how='left').dropna(axis=0, how='any', subset=['s'])

# %%
megablast_data = pd.read_table(blast_result, header=None, names='sn query rname pident length mismatch gapopen qstart qend sstart send evalue bitscore'.split(' '))
megablast_data['rcontig'] = megablast_data['rname'].apply(lambda x:x.split('_')[0])
megablast_data['sn-query'] = megablast_data['sn'] + '-' + megablast_data['rname']
blastdata = megablast_data
blastdata

# %%
megablast_merge_taxonomy = pd.merge(megablast_data, taxonomy, on='rname', how='left').dropna(axis=0, how='any', subset=['s'])

# %%
merge_mmseqs = pd.merge(coverage_data, blastdata.drop(['sn','rname'], axis=1), on='sn-query', how='left').dropna(axis=0, how='any').drop('sn-query', axis=1)
merge_taxonomy = pd.merge(merge_mmseqs, taxonomy, on='rname', how='left').dropna(axis=0, how='any', subset=['s'])
merge_taxonomy['mitochondrial_species'] = merge_taxonomy['s'].apply(lambda x: ' '.join(x.split()[:2])).copy()
merge_taxonomy

# %%
metadata = pd.read_table(samplelist, header=None, names=['sn', 'fq1', 'fq2', 'assembly'], sep='\t')
merge_metadata = pd.merge(metadata[['sn']], merge_taxonomy, how='left', on='sn')
merge_metadata = merge_taxonomy

merge_metadata = merge_metadata[(merge_metadata['p'].isin(['Chordata'])) & (~merge_metadata['s'].isna())]

merge_metadata['mitochondrial_species'] = merge_metadata['s'].copy()


# %%
output_dict = dict()
for marker, markerdf in merge_metadata.groupby('marker_clean'):
	coverage_cutoff = 40
	markerdf = markerdf[(markerdf['coverage']>=coverage_cutoff) & (markerdf['length']>=300) ]
	markerdf['if_speciesconfident'] = False
	markerdf.loc[(markerdf['pident']>=98) & (markerdf['length']>=300), 'if_speciesconfident'] = True

	merge_metadata_best = markerdf.sort_values(by=['sn', 'if_speciesconfident','numreads','pident'], ascending=[True, False, False, False]).drop_duplicates('sn', keep='first')
	merge_metadata_best = merge_metadata_best[['sn','mitochondrial_species', 'if_speciesconfident', 'pident']]

	merge_metadata_best.columns = ['sn', marker+'_species', marker+'_speciesconfiednt', marker+'_pident']
	output_dict[marker] = merge_metadata_best
	print('Num Successfully identified: %d' % (len(merge_metadata_best)))




# %%
merged_cytb = pd.merge(metadata[['sn']], output_dict['CYTB'], on='sn', how='left')
merged_coi = pd.merge(merged_cytb, output_dict['COI'], on='sn', how='left')
merged_nd1 = pd.merge(merged_coi, output_dict['ND1'], on='sn', how='left')

# %%
markers = ['CYTB', 'COI', 'ND1']
result = []
for index, record in merged_nd1.set_index('sn').iterrows():
    vote_dict = dict()
    for marker in markers:
        if record[marker+'_speciesconfiednt']:
            try:
                if np.isnan(float(record[marker+'_species'])):
                    continue
            except:
                pass
            try:
                vote_dict[record[marker+'_species']] += [record[marker+'_pident']]
            except:
                vote_dict[record[marker+'_species']] = [record[marker+'_pident']]
    #print(vote_dict, len(vote_dict))
    vote_result = { key: [len(pidentlist), np.mean(pidentlist)] for key, pidentlist in vote_dict.items()}
    if len(vote_result) == 1:
        result.append([index, list(vote_result.keys())[0]] + vote_result[list(vote_result.keys())[0]] + [1, True, list(vote_result.keys())[0].split()[0]])
    elif len(vote_result) == 2:
        vote_result_items = list(vote_result.items())
        if vote_result_items[0][1][0] == vote_result_items[1][1][0]:
            vote_result_items.sort(reverse=True, key=lambda x: x[1][1])
            result.append([index, vote_result_items[0][0]]+vote_result_items[0][1]+[2, True, vote_result_items[0][0].split()[0]])
        else:
            vote_result_items.sort(reverse=True, key=lambda x: x[1][0])
            result.append([index, vote_result_items[0][0]]+vote_result_items[0][1]+[2, True, vote_result_items[0][0].split()[0]])
            
    elif len(vote_result) == 3: 
        vote_result_items = list(vote_result.items())
        vote_result_items.sort(reverse=True, key=lambda x: x[1][1])
        result.append([index, vote_result_items[0][0]]+vote_result_items[0][1]+[3, True, vote_result_items[0][0].split()[0]])
    else:
        genus_result = []
        for marker in markers:
            if not type(record[marker+'_species'])==type(np.nan):
                genus_result.append([record[marker+'_species'], record[marker+'_pident']])
        if len(genus_result):
            genus_result.sort(reverse=True, key=lambda x: x[1])
            result.append([index, '', '', '',0, False, genus_result[0][0].split()[0]])
        else:
            result.append([index, '', '', '',0, False, ''])

# %%
vote_result = pd.DataFrame(result, columns = ['sn', 'inferred_mt_species', 'species_level_marker_count', 'mean_pident', 'annotated_species_count', 'known_species', 'inferred_mt_genus']).drop('mean_pident', axis=1)
merge_voteresult = merged_nd1.merge(vote_result, how='left', on='sn')


df_yunnanspec_chinese = pd.read_excel('/jdfssz1/ST_HEALTH/P20Z10200N0206/renzirui/Projects/WIV_ChinaBatVirome_3863/yunnan_speciesindex.xlsx')
df_yunnanspec_chinese.columns = ['inferred_mt_species', 'inferred_mt_species_chinese']
voteresult_mergemetadata = pd.merge(merge_voteresult, df_yunnanspec_chinese, on='inferred_mt_species', how='left').drop(['CYTB_speciesconfiednt','COI_speciesconfiednt','ND1_speciesconfiednt'], axis=1)

#voteresult_mergemetadata.to_excel('hostidentify_chinabats_3markers_v2.xlsx')
print(len(voteresult_mergemetadata[voteresult_mergemetadata.known_species]))


# %%
besths_dict = merge_voteresult[['sn', 'inferred_mt_species']].set_index('sn').to_dict(orient='dict')['inferred_mt_species']
print(besths_dict)
hg2hf = taxonomy[['g', 'f']].set_index('g').to_dict()['f']

marker_results = dict()
for marker, markerdf in merge_metadata.groupby('marker_clean'):
	coverage_cutoff = 40
	markerdf = markerdf[(markerdf['coverage']>=coverage_cutoff) & (markerdf['length']>=300) ]
	markerdf['if_speciesconfident'] = False
	markerdf.loc[(markerdf['pident']>=98) & (markerdf['length']>=300), 'if_speciesconfident'] = True

	result = []
	for sn, sndf in markerdf[markerdf.if_speciesconfident].groupby('sn'):
		notbest_species = len(set(sndf.loc[sndf.mitochondrial_species != besths_dict[sn], 'mitochondrial_species']))
		notbest_genus = set(sndf.loc[sndf.g != besths_dict[sn].split()[0], 'g'])
		notbest_family = set()
		notbest_genuslist = ', '.join(notbest_genus)
		result.append([sn, len(notbest_genus), notbest_genuslist])
	notbest_stat = pd.DataFrame(result, columns=['sn', marker+'_notbest_genus', marker+'_notbest_genuslist'])
	marker_results[marker] = notbest_stat

notbest_statfull = merge_voteresult[['sn','inferred_mt_species']]
notbest_statfull.loc[notbest_statfull['inferred_mt_species']!='','inferred_mt_genus'] = notbest_statfull.loc[notbest_statfull['inferred_mt_species']!='', 'inferred_mt_species'].apply(lambda x: x.split()[0])
for marker in marker_results.keys():
    notbest_statfull = notbest_statfull.merge(marker_results[marker], on='sn', how='left')
    
notbest_statfull['notbest_genuslist'] = (notbest_statfull['COI_notbest_genuslist'].fillna('') + ', ' + notbest_statfull['CYTB_notbest_genuslist'].fillna('') + ', ' + notbest_statfull['ND1_notbest_genuslist'].fillna('')).apply(lambda x: ', '.join(list(filter(lambda x: x!='', set(x.split(', '))))))
notbest_statfull['notbest_genus'] = notbest_statfull['notbest_genuslist'].apply(lambda x: len(list(filter(lambda x: x!='', x.split(', ')))))
notbest_statfull['familynum'] = (notbest_statfull['notbest_genuslist'].fillna('') + ', ' + notbest_statfull['inferred_mt_genus'].fillna('')).apply(lambda x: len(set(map(lambda y: hg2hf[y], list(filter(lambda z: z!='', x.split(', ')))))))


# %%
output_full = voteresult_mergemetadata.merge(notbest_statfull.drop(['inferred_mt_species', 'inferred_mt_genus'], axis=1), on='sn', how='left')
output_full = output_full['sn CYTB_species CYTB_pident CYTB_notbest_genus CYTB_notbest_genuslist COI_species COI_pident COI_notbest_genus COI_notbest_genuslist ND1_species ND1_pident ND1_notbest_genus ND1_notbest_genuslist inferred_mt_species species_level_marker_count annotated_species_count known_species inferred_mt_genus inferred_mt_species_chinese notbest_genuslist notbest_genus l'.split()]
output_full.to_excel(output, index=False)


