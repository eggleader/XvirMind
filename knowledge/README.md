# XvirMind 知识库

## 项目概述
XvirMind 是一个宏转录组未知病毒自动鉴定系统，支持从原始 FASTQ 数据到病毒鉴定报告的全流程自动化分析。

## 核心能力
1. **质量控制**: fastp 接头去除、质量过滤、去重复
2. **序列组装**: MEGAHIT de novo 组装
3. **病毒鉴定**: HMM 迭代搜索 (RdRp/DNA病毒标记基因)
4. **分类注释**: MMseqs2 聚类、CheckV 评估、BLAST/Diamond 比对
5. **报告生成**: 结构化病毒检测报告

## 分析流程
```
输入 FASTQ → fastp QC → MEGAHIT 组装 → getorf ORF预测
                                              ↓
                    ┌────────────────────────┴────────────────────────┐
                    ↓                                                 ↓
            RNA病毒 HMM鉴定                                    DNA病毒 HMM鉴定
            (rdrpscan)                                        (dnavirus)
                    └────────────────────────┬────────────────────────┘
                                             ↓
                                    MMseqs2 聚类
                                             ↓
                    ┌────────────────────────┴────────────────────────┐
                    ↓                                                 ↓
              CheckV 评估                                      BLAST/Diamond 比对
                    └────────────────────────┬────────────────────────┘
                                             ↓
                                       结果报告
```

## 支持的病毒类型
- RNA病毒 (RdRp标记基因)
- DNA病毒 (DNA病毒RAP标记基因)

## 参考标准
- ICTV VMR (Virus Metadata Resource)
- NCBI Taxonomy
