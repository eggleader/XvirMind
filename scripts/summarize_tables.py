import argparse
import pandas as pd
from pathlib import Path

def main():
    # 设置命令行参数解析
    parser = argparse.ArgumentParser(description="Summarize viral data from various sources.")
    
    # 输入文件
    parser.add_argument('-con_len', required=True, help="Contig length stats file")
    parser.add_argument('-cover', required=True, help="Coverage info file")
    parser.add_argument('-clu_sum', required=True, help="Cluster summary file")
    parser.add_argument('-checkv_output', required=True, help="CheckV output file")
    parser.add_argument('-nr', required=True, help="NR results file")
    parser.add_argument('-nt', required=True, help="NT results file")
    parser.add_argument('-vhdb', required=True, help="VHDB results file")
    parser.add_argument('-rdrpscan', required=True, help="RdRpscan results file")    
    # 解析命令行参数
    args = parser.parse_args()

    # 读取输入数据
    contiglen = pd.read_table(args.con_len, header=None, names=['qseqid', 'qlen'])
    coverageinfo = pd.read_csv(args.cover)
    clusterinfo = pd.read_csv(args.clu_sum)[['qseqid', 'clusid']]
    rdrpscan_result = pd.read_csv(args.rdrpscan)
    checkv_result = pd.read_table(args.checkv_output).rename(columns={'contig_id':'qseqid'}).drop(['contig_length'], axis=1)

    # 读取 NR, NT, VHDB 结果
    blastnr_result = pd.read_csv(args.nr, low_memory=False)
    blastnr_result = blastnr_result[['qseqid', 'nr_FP', 'nr_sseqid', 'nr_svorder', 'nr_svfamily', 'nr_svgenus', 'nr_sscinames', 'nr_besthit', 'nr_pident', 'nr_vfamily_add75', 'nr_vote_vfamily', 'approval_rate', 'nr_vertebrate']].fillna('-')

    blastnt_result = pd.read_csv(args.nt, low_memory=False)
    blastnt_result = blastnt_result[['qseqid', 'nt_FP']]

    blastvhdb_result = pd.read_csv(args.vhdb, low_memory=False)
    blastvhdb_result = blastvhdb_result[['qseqid', 'vhdb_svorder', 'vhdb_svfamily', 'vhdb_vertebrate', 'vhdb_svname']]

    # 过滤长度小于 1kb 的 contig
    contiglen = contiglen[contiglen['qlen'] >= 1000]
    basicinfo = contiglen.merge(coverageinfo, how='left', on='qseqid').merge(checkv_result, how='left', on='qseqid').merge(clusterinfo, how='left')

    # 合并 fullinfo
    fullinfo = basicinfo.merge(rdrpscan_result, on='qseqid', how='left').merge(blastnr_result, on='qseqid', how='left').merge(blastnt_result, on='qseqid', how='left').merge(blastvhdb_result, on='qseqid', how='left')

    # 筛选病毒信息
    truepos_viruses = fullinfo[(fullinfo.valid_Profile_cov) & (~fullinfo.nt_FP.fillna(False)) & (~fullinfo.nr_FP.fillna(False))]  # Valid Coverage & drop FP
    truepos_vert_viruses = truepos_viruses[(truepos_viruses.nr_vertebrate) & (truepos_viruses.vhdb_vertebrate.fillna(True))]  # Select Vertebrate
    truepos_vert_viruses_rep = truepos_vert_viruses.sort_values('qlen', ascending=False).drop_duplicates('clusid')  # Select Representative sequences(longest)

    # 写入 Excel 文件 (输出到当前目录)
    with pd.ExcelWriter('./vertebrate_viruses.xlsx') as writer:
        truepos_vert_viruses_rep.to_excel(writer, sheet_name='RepVertViruses', index=False)
        truepos_vert_viruses.to_excel(writer, sheet_name='VertViruses', index=False)

    # 写入 seqid 列表 (输出到当前目录)
    Path('./rep_vert_viruses.seqid.list').open('w').write('\n'.join(truepos_vert_viruses_rep['qseqid']))
    Path('./vert_viruses.seqid.list').open('w').write('\n'.join(truepos_vert_viruses['qseqid']))

    # 写入 Viruses 表 (输出到当前目录)
    with pd.ExcelWriter('./viruses.xlsx') as writer:
        truepos_viruses.to_excel(writer, sheet_name='RepViruses', index=False)
        truepos_viruses.sort_values('qlen', ascending=False).drop_duplicates('clusid', keep='first').to_excel(writer, sheet_name='Viruses', index=False)

    # 写入 fullinfo 表 (输出到当前目录)
    fullinfo.to_excel('./fullinfo.xlsx', index=False)

if __name__ == "__main__":
    main()
