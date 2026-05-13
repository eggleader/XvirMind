from multiprocessing.pool import ThreadPool as Pool
import pandas as pd
from tqdm import tqdm
import sys
import numpy as np
import time
import re
import os

# NR
def process_nr(nr_outpath):
    nr_vertebrate_vflist = '''Hepeviridae
Togaviridae
Picobirnaviridae
Arenaviridae
Hantaviridae
Nairoviridae
Peribunyaviridae
Phenuiviridae
Flaviviridae
Amnoonviridae
Orthomyxoviridae
Nodaviridae
Bornaviridae
Filoviridae
Paramyxoviridae
Pneumoviridae
Rhabdoviridae
Arteriviridae
Coronaviridae
Tobaniviridae
Caliciviridae
Picornaviridae
Sedoreoviridae
Spinareoviridae
Astroviridae
Adenoviridae
Asfarviridae
Anelloviridae
Circoviridae
Herpesviridae
Parvoviridae
Poxviridae
Papillomaviridae
Polyomaviridae'''.splitlines()

    blastnr_cols = ['qseqid', 'qlen'] + list(map(lambda x: 'nr_'+x, 'sseqid slen qstart qend sstart send evalue bitscore length pident mismatch gaps staxids sscinames sskingdoms skingdoms sphylums stitle qcovhsp scovhsp'.split()))
    blastnr_data = pd.read_table(nr_outpath, header=None, names=blastnr_cols)

    blastnr_best75_datalist = []
    blastnr_best40_datalist = []
    blastnr_bestresult_datalist = []
    blastnr_fp_datalist = []
    for qseqid, qseqdf in tqdm(blastnr_data.groupby('qseqid')):
        #选择最高的比对分数50%/75%以内的结果
        qseqdf_best75 = qseqdf[qseqdf.nr_bitscore > qseqdf.nr_bitscore.max()*0.75]
        qseqdf_best40 = qseqdf[qseqdf.nr_bitscore > qseqdf.nr_bitscore.max()*0.40]
        blastnr_best75_datalist.append(qseqdf_best75)
        blastnr_best40_datalist.append(qseqdf_best40)
        #最优比对（最高bitscore）的一个或多个结果
        qseqdf_bestscore = qseqdf[qseqdf.nr_bitscore == qseqdf.nr_bitscore.max()]    
        qseqdf_bestscore = qseqdf_bestscore.sort_values(['nr_pident', 'nr_scovhsp', 'nr_mismatch'], ascending=[False, False, True])
        qseqdf_bestscore_dropnil = qseqdf_bestscore[qseqdf_bestscore.nr_sskingdoms != '0']  #去除未知分类的结果        
        if not len(qseqdf_bestscore_dropnil):
            blastnr_bestresult_datalist.append(qseqdf_bestscore.reset_index().iloc[0,:]) #如果没有非0分类的结果，就用最优比对结果
            continue
        else:
            blastnr_fp = qseqdf_bestscore_dropnil[(qseqdf_bestscore_dropnil.dropna().nr_sskingdoms.apply(lambda x: 'Viruses' not in x)) & (qseqdf_bestscore_dropnil.nr_length >= 200)]
            blastnr_bestresult_datalist.append(qseqdf_bestscore_dropnil.reset_index().iloc[0,:])
        blastnr_fp_datalist.append(blastnr_fp)

    blastnr_fp_full = pd.concat(blastnr_fp_datalist).sort_values('nr_bitscore', ascending=False).drop_duplicates('qseqid', keep='first') #假阳性的结果
    blastnr_data_rmdup = pd.concat(blastnr_bestresult_datalist, axis=1).T.drop('index', axis=1).reset_index(drop=True)
    blastnr_data_rmdup['pair'] = blastnr_data_rmdup.qseqid + '=' + blastnr_data_rmdup.nr_bitscore.astype(str)

    blastnr_best40data = pd.concat(blastnr_best40_datalist)
    blastnr_best75data = pd.concat(blastnr_best75_datalist)

    blastnr_best40data['nr_staxids_clean'] = blastnr_best40data.dropna()['nr_staxids'].astype(str).apply(lambda x: str(list(filter(lambda y: y>0, list(map(int, x.split(';')))))[0]))
    blastnr_best75data['nr_staxids_clean'] = blastnr_best75data.dropna()['nr_staxids'].astype(str).apply(lambda x: str(list(filter(lambda y: y>0, list(map(int, x.split(';')))))[0]))
    with open('.tmpfile.taxid', 'w') as fd:
        fd.writelines(list(blastnr_best40data['nr_staxids_clean'].dropna().drop_duplicates() +'\n'))

    os.system(r'cat .tmpfile.taxid | taxonkit lineage | taxonkit reformat -f "{o}\t{f}\t{g}" > .taxonkit.result.tsv')
    nr_vtaxinfo = pd.read_table('.taxonkit.result.tsv', header=None, names='nr_staxids_clean nr_slineage nr_svorder nr_svfamily nr_svgenus'.split(), sep='\t')
    os.remove('.tmpfile.taxid')
    os.remove('.taxonkit.result.tsv')

    nr_vtaxinfo['nr_staxids_clean'] = nr_vtaxinfo['nr_staxids_clean'].astype(str)
    blastnr_addtaxinfo40 = pd.merge(blastnr_best40data, nr_vtaxinfo, on='nr_staxids_clean', how='left')
    blastnr_addtaxinfo75 = pd.merge(blastnr_best75data, nr_vtaxinfo, on='nr_staxids_clean', how='left')

    def votevf(input_tuple):
        qseqid, qseqdf = input_tuple
        try: 
            best_classified_bitscore = qseqdf.dropna(subset=['nr_svfamily']).reset_index().loc[0, 'nr_bitscore']  #获取最高比对分数的有分类结果的比对分数
        except:
            return [qseqid, '-', '-'] #如果在范围内都没有分类结果，则返回空并continue
        votedf = qseqdf[(qseqdf.nr_bitscore <= best_classified_bitscore) & (qseqdf.nr_bitscore > best_classified_bitscore*0.75)].dropna(subset=['nr_svfamily']) #选择最高比对分数的75%以内的有分类结果
        bitscore_voting = votedf.groupby('nr_svfamily')['nr_bitscore'].sum().sort_values(ascending=False) #对分类结果进行投票
        bitscore_sum = votedf['nr_bitscore'].sum() #计算总比对分数
        return [qseqid, bitscore_voting.index[0], bitscore_voting[bitscore_voting.index[0]]/bitscore_sum] #返回投票结果(即投票获得的bitscore最高的)

    time1 = time.time()
    input_tuplelist = blastnr_addtaxinfo40.groupby('qseqid')
    pool = Pool(processes=16)
    result = pool.map(votevf, input_tuplelist)
    pool.close()
    pool.join()
    time2 = time.time()

    votingdf = pd.DataFrame(result, columns=['qseqid', 'nr_vote_vfamily', 'approval_rate'])

    blastnr_filtedtaxinfo = blastnr_addtaxinfo75.dropna(axis=0, how='any', subset=['nr_slineage']).dropna(axis=0, how='all', subset=['nr_svorder', 'nr_svfamily'])
    nr_75svorderlist = blastnr_filtedtaxinfo.groupby('qseqid').apply(lambda x: ';'.join(set(x.nr_svorder.dropna())))
    nr_75svordercount = blastnr_filtedtaxinfo.groupby('qseqid').apply(lambda x: len(set(x.nr_svorder.dropna())))
    nr_75svfamilylist = blastnr_filtedtaxinfo.groupby('qseqid').apply(lambda x: ';'.join(set(x.nr_svfamily.dropna())))
    nr_75svfamilycount = blastnr_filtedtaxinfo.groupby('qseqid').apply(lambda x: len(set(x.nr_svfamily.dropna())))
    nr_taxstat = pd.concat([nr_75svordercount, nr_75svorderlist, nr_75svfamilycount, nr_75svfamilylist], axis=1)
    nr_taxstat.columns = ['nr_75svordercount', 'nr_75svorderlist', 'nr_75svfamilycount', 'nr_75svfamilylist']

    blastnr_filtedtaxinfo_rmdup = blastnr_filtedtaxinfo.sort_values('nr_bitscore', ascending=False).drop_duplicates('qseqid', keep='first')

    blastnr_filtedtaxinfo_rmdup['pair'] = blastnr_filtedtaxinfo_rmdup.qseqid + '=' + blastnr_filtedtaxinfo_rmdup.nr_bitscore.astype(str)
    blastnr_filtedtaxinfo_rmdup['nr_validtaxinfo'] = True

    lack = set(blastnr_data_rmdup.qseqid) - set(blastnr_filtedtaxinfo_rmdup.qseqid)
    blastnr_full = pd.concat([blastnr_filtedtaxinfo_rmdup, blastnr_data_rmdup[blastnr_data_rmdup.qseqid.isin(lack)]])
    blastnr_full['nr_validtaxinfo'].fillna(False, inplace=True)
    blastnr_full['nr_besthit'] = False
    blastnr_full.loc[blastnr_full.pair.isin(blastnr_data_rmdup.pair), 'nr_besthit'] = True
    blastnr_full = blastnr_full.drop(['pair'], axis=1)
    blastnr_full['nr_FP'] = False
    blastnr_full.loc[blastnr_full.qseqid.isin(blastnr_fp_full.qseqid), 'nr_FP'] = True

    blastnr_full = pd.merge(blastnr_full, votingdf, on='qseqid', how='left')
    blastnr_full = pd.merge(blastnr_full, nr_taxstat.reset_index(), on='qseqid', how='left')

    blastnr_full['nr_vfamily_add75'] = blastnr_full['nr_svfamily']
    blastnr_full.loc[(blastnr_full['nr_75svfamilycount']>0) & (blastnr_full['nr_vfamily_add75'].isna()) & (blastnr_full['nr_75svfamilycount']<2), 'nr_vfamily_add75'] = blastnr_full['nr_75svfamilylist']

    blastnr_full['nr_vertebrate'] = blastnr_full['nr_vote_vfamily'].isin(nr_vertebrate_vflist)

    nr_concise = blastnr_full[['qseqid', 'nr_FP', 'nr_sseqid' ,'nr_svorder', 'nr_svfamily', 'nr_svgenus', 'nr_sscinames', 'nr_besthit', 'nr_pident', 'nr_vfamily_add75', 'nr_vote_vfamily' , 'approval_rate', 'nr_vertebrate']].fillna('-')
    return blastnr_full, nr_concise


# NT
def process_nt(nt_outpath):
    blastnt_cols = ['qseqid', 'qlen'] + list(map(lambda x: 'nt_'+x, 'sseqid slen qstart qend sstart send evalue bitscore length pident mismatch gaps staxid ssciname scomname sblastname sskingdom staxids sscinames scomnames sblastnames sskingdoms stitle qcovs qcovhsp qcovus'.split()))
    blastnt_data = pd.read_table(nt_outpath, header=None, names=blastnt_cols)
    blastnt_data_rmdup = blastnt_data.sort_values('nt_bitscore', ascending=False).drop_duplicates('qseqid', keep='first')
    blastnt_fp = blastnt_data_rmdup[(blastnt_data_rmdup.nt_sskingdoms!='Viruses') & (blastnt_data_rmdup.nt_length >= 200)]
    blastnt_data_rmdup['nt_FP'] = False
    blastnt_data_rmdup.loc[blastnt_fp.index, 'nt_FP'] = True
    
    nt_concise = blastnt_data_rmdup[['qseqid', 'nt_FP']]
    return blastnt_data_rmdup, nt_concise


# VHDB
def process_vhdb(vhdb_outpath):
    bx_vhdb_cols = 'qseqid qlen vhdb_sseqid vhdb_slen vhdb_qstart vhdb_qend vhdb_sstart vhdb_send vhdb_evalue vhdb_bitscore vhdb_length vhdb_pident vhdb_mismatch vhdb_gaps vhdb_stitle vhdb_qcovhsp vhdb_scovhsp'.split()
    blastx_data = pd.read_table(vhdb_outpath, header=None, names=bx_vhdb_cols)
    
    blastx_data_rmdup = blastx_data.sort_values('vhdb_bitscore', ascending=False).drop_duplicates('qseqid', keep='first')
    blastx_data_rmdup['vhdb_svname'] = blastx_data_rmdup.vhdb_stitle.apply(lambda x: ' '.join(x.split('|')[0].split()[1:]))
    blastx_data_rmdup['vhdb_sprotein'] = blastx_data_rmdup.vhdb_stitle.apply(lambda x: x.split('|')[1])
    blastx_data_rmdup['vhdb_shost'] = blastx_data_rmdup.vhdb_stitle.apply(lambda x: x.split('|')[2])
    
    def find_viraltaxonomy(suffix, string):
        try:
            return re.search(suffix, string).group()
        except:
            return '-'
    
    def find_ifShiM(string):
        if re.search('ShiM', string):
            return True
        else:
            return False
    
    blastx_data_rmdup['vhdb_svorder'] = blastx_data_rmdup.vhdb_stitle.apply(lambda x: find_viraltaxonomy(r'\w+virales', x.split('|')[3]))
    blastx_data_rmdup['vhdb_svfamily'] = blastx_data_rmdup.vhdb_stitle.apply(lambda x: find_viraltaxonomy(r'\w+viridae', x.split('|')[3]))
    blastx_data_rmdup['vhdb_sifShiMang'] = blastx_data_rmdup.vhdb_stitle.apply(lambda x: find_ifShiM(x.split('|')[3]))
    blastx_data_rmdup['vhdb_vertebrate'] = blastx_data_rmdup.vhdb_stitle.apply(lambda x: 'Vertebrata' in x)
    
    vhdb_concise = blastx_data_rmdup[['qseqid','vhdb_svorder','vhdb_svfamily','vhdb_vertebrate']]
    return blastx_data_rmdup, vhdb_concise


# hmmsearch
def hmm_classify(hmmsearch_out):
    hmmsearch_cols = list(map(lambda x: 'rdrpscan_'+x, 'target_name target_accession tlen query_name query_accession qlen seq_evalue seq_score seq_bias domain_# domain_of domain_c-evalue domain_i-evalue domain_score domain_bias hmm_start hmm_end aln_start aln_end env_start env_end acc desc'.split()))
    rdrpscan = pd.read_table(hmmsearch_out, comment='#', delim_whitespace=True, names=hmmsearch_cols)
    rdrpscan['qseqid'] = rdrpscan['rdrpscan_target_name'].apply(lambda x: '_'.join(x.split('_')[:-1]))
    rdrpscan['rdrpscan_svorder'] = rdrpscan['rdrpscan_query_name'].apply(lambda x: x.split('_')[0])
    rdrpscan_besthit = rdrpscan.sort_values('rdrpscan_seq_score', ascending=False).drop_duplicates('rdrpscan_target_name')
    #stat = rdrpscan_besthit.value_counts('qseqid')
    
    rdrpscan_concise = rdrpscan_besthit[['qseqid', 'rdrpscan_svorder', 'rdrpscan_seq_evalue']]
    rdrpscan_full = rdrpscan_besthit[['qseqid', 'rdrpscan_svorder', 'rdrpscan_seq_evalue', 'rdrpscan_seq_score']]
    return rdrpscan_full, rdrpscan_concise


if __name__ == '__main__':
    nr_result, nt_result, vhdb_result, rdrpscan_result = sys.argv[1:]
    print(sys.argv[1:])
    
    if not os.path.exists('parsed_blastresults'):
        os.mkdir('parsed_blastresults')
    
    blastnr_full, nr_concise = process_nr(nr_result)
    blastnr_full.to_csv('parsed_blastresults/nr_result.csv', index=False)
    
    blastnt_data_rmdup, nt_concise = process_nt(nt_result)
    blastnt_data_rmdup.to_csv('parsed_blastresults/nt_result.csv', index=False)
    
    blastx_data_rmdup, vhdb_concise = process_vhdb(vhdb_result)
    blastx_data_rmdup.to_csv('parsed_blastresults/vhdb_result.csv', index=False)
    
    rdrpscan_full, rdrpscan_concise = hmm_classify(rdrpscan_result)
    rdrpscan_full.to_csv('parsed_blastresults/rdrpscan_result.csv', index=False)