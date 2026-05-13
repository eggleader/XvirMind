import pandas as pd
import sys

ani80_clustable, aai95_clustable = sys.argv[1:]


ani80data = pd.read_table(ani80_clustable, header=None, names=['ani80_repseq', 'qseqid'])

aai95data = pd.read_table(aai95_clustable, header=None, names=['aai95_repseq', 'aai95_cluschild'])
aai95data['ani80_repseq'] = aai95data['aai95_cluschild'].apply(lambda x: '_'.join(x.split('_')[:-1]))

_seqid2clusid = { x:'clus_%d' % i for i, x in enumerate(list(aai95data.aai95_repseq)) }
aai95data['clusid'] = aai95data['aai95_repseq'].apply(lambda x: str(_seqid2clusid[x]))
clusdata = pd.merge(ani80data, aai95data, on='ani80_repseq', how='left')
clusdata['clus_repseq'] = clusdata['aai95_repseq'].apply(lambda x: '_'.join(x.split('_')[:-1]))
clusdata['clus_sign'] = '-'
clusdata.loc[clusdata['qseqid']==clusdata['clus_repseq'], 'clus_sign'] = '*'


clusdata.to_csv('cluster_summary.csv', index=False)