#!/bin/bash

# 确保用户提供了文件或文件夹路径
if [ -z "$1" ]; then
    echo "Usage: $0 <file_or_directory_path>"
    exit 1
fi

# 回退指定的文件或文件夹
git checkout HEAD~1 -- "$1"

# 提交更改
git add "$1"
commit_message=${2:-"Revert changes for $1"}
git commit -m "$commit_message"
git push origin $(git branch --show-current)
