#!/bin/bash

# 确保用户提供了要回退的提交数量
if [ -z "$1" ]; then
    echo "Usage: $0 <number_of_commits>"
    exit 1
fi

# 回退n个提交
git reset --hard HEAD~$1
git push origin $(git branch --show-current) --force
