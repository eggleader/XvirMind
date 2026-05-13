# XvirMind Agent Docker 配置文件

FROM continuumio/miniconda3:4.12

# 安装系统基础工具
RUN apt-get update && apt-get install -y \
    wget curl git vim jq tree aria2c \
    libboost-all-dev \
    && rm -rf /var/lib/apt/lists/*

# 安装 HMMER, EMBOSS, cd-hit
RUN conda install -y -c bioconda \
    hmmer \
    emboss \
    cd-hit \
    && conda clean -a

# 复制项目文件
COPY . /app
WORKDIR /app

# 复制已有的脚本和数据库
COPY Database/ /app/Database/

# 创建 Conda 环境
RUN conda env create -f environment.yml && \
    conda clean -a

# 激活环境并安装额外工具
RUN conda run -n xvirmin pip install \
    pandas \
    biopython \
    progressbar2 \
    openpyxl \
    xlsxwriter \
    requests \
    pyyaml \
    httpx

# 设置 Python 路径
ENV PYTHONPATH=/app:$PYTHONPATH
ENV PATH=/app/tools:/app/scripts:$PATH

# 设置入口
ENTRYPOINT ["conda", "run", "-n", "xvirmin", "python", "/app/agent.py"]
CMD ["--help"]
