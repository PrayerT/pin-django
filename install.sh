#!/bin/bash

# 清华源地址
MIRROR_URL="https://pypi.tuna.tsinghua.edu.cn/simple"

# 检查 requirements.txt 文件是否存在
if [ ! -f "requirements.txt" ]; then
  echo "requirements.txt 文件不存在，请确保文件在当前目录中。"
  exit 1
fi

# 创建一个临时文件，用于存储错误日志
ERROR_LOG=$(mktemp)

# 逐行读取 requirements.txt 文件
while IFS= read -r package
do
  if [[ -z "$package" || "$package" =~ ^# ]]; then
    # 跳过空行或注释
    continue
  fi

  echo "正在通过清华源安装: $package"
  
  # 通过清华源安装包，将错误重定向到临时文件
  pip install "$package" -i "$MIRROR_URL" 2>> "$ERROR_LOG"
  
  # 检查是否成功
  if [ $? -eq 0 ]; then
    echo "成功安装: $package"
  else
    echo "安装失败: $package，错误日志如下："
    # 输出具体的错误信息
    cat "$ERROR_LOG"
    echo "继续安装下一个包..."
  fi

done < "requirements.txt"

# 删除临时文件
rm -f "$ERROR_LOG"

echo "所有包已处理完毕。"
