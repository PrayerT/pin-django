#!/bin/bash

# 添加所有更改
git add .

# 检查是否有未提交的更改
if git diff-index --quiet HEAD --; then
    echo "No changes to commit."
else
    # 提示用户输入提交信息
    echo "Enter commit message (leave empty for default):"
    read user_commit_message

    # 如果用户没有输入，使用默认的日期时间信息
    if [ -z "$user_commit_message" ]; then
        commit_message="Automated commit on $(date)"
    else
        commit_message="$user_commit_message"
    fi

    # 提交更改
    git commit -m "$commit_message"

    # 推送到远程仓库
    git push origin $(git branch --show-current)
fi
