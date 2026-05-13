#!/bin/bash
# XvirMind 一键安装脚本

set -e

echo "=== XvirMind 一键安装脚本 ==="

# 1. 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "错误: 请先安装 Docker (https://docs.docker.com/get-docker/)"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "错误: 请先安装 docker-compose"
    exit 1
fi

# 2. 准备目录
echo "[1/5] 准备目录..."
mkdir -p data reports output database/{reference,nr,nt,kraken2,checkv,metaphlan4}

# 3. 复制数据库（如有）
echo "[2/5] 检查数据库..."
if [ -d "/home/bgi-chao/projects/XvirMind/Database" ]; then
    echo "找到已有数据库，复制到 database 目录..."
    cp -r Database/HMMs database/
    cp -r Database/Host_MT_identification database/
    cp -r Database/VirusIdentification_scripts scripts/
    cp -r Database/WDL_scripts wdl/
fi

# 4. 构建 Docker 镜像
echo "[3/5] 构建 Docker 镜像..."
docker build -t xvirmin/bioagent:latest -f docker/Dockerfile . --progress=plain

# 5. 启动容器
echo "[4/5] 启动容器..."
docker-compose -f docker/docker-compose.yml up -d

# 6. 验证安装
echo "[5/5] 验证安装..."
docker exec xvirmin conda run -n xvirmin python -c "import pandas; print('pandas OK')" 2>/dev/null || echo "Warning: 验证失败，请手动检查"

echo ""
echo "=== 安装完成 ==="
echo "进入容器: docker exec -it xvirmin bash"
echo "运行测试: docker exec -it xvirmin python agent.py --help"
echo ""
echo "注意: 请根据需要下载以下数据库:"
echo "  - NR/UniRef90 (用于 Diamond 比对)"
echo "  - CheckV 数据库"
echo "  - 人源宿主 Bowtie2DB"
echo ""
