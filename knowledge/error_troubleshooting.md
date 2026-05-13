# 宏转录组分析常见问题与解决

## 常见错误

### 1. fastp 失败
**症状**: "Error: unable to detect adapter"
**解决**: 使用 `--detect_adapter_for_pe` 或手动指定接头序列

### 2. MEGAHIT 内存不足
**症状**: "Error: failed to allocate memory"
**解决**:
- 降低 `--memory` 参数
- 减少线程数
- 分割输入文件

### 3. HMMsearch 无结果
**症状**: 迭代搜索后无命中序列
**可能原因**:
- 输入序列不是目标病毒
- E-value 过严
- 数据库不完整

**解决**:
- 降低 E-value 阈值 (如 1e-5)
- 检查输入 ORF 是否正常
- 使用不同 HMM 数据库

### 4. MMseqs2 聚类失败
**症状**: "Error: unable to create output directory"
**解决**:
- 检查输出目录权限
- 确保有足够磁盘空间

## 注意事项
1. **数据质量**: 低质量数据会影响组装和鉴定效果
2. **测序深度**: 深度过低可能导致病毒漏检
3. **宿主污染**: 高宿主污染可能掩盖病毒信号
4. **数据库更新**: 定期更新 HMM 数据库以检测新病毒
