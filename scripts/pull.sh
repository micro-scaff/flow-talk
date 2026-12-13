#!/bin/sh
# 在主仓库完成快进拉取后，将子模块同步到主仓库记录的提交。

set -eu

CDPATH='' cd -- "$(dirname -- "$0")/.."

if ! unmerged_paths=$(git ls-files --unmerged); then
    printf '%s\n' '无法检查主仓库的冲突状态。' >&2
    exit 1
fi

if [ -n "$unmerged_paths" ]; then
    printf '%s\n' '主仓库存在未解决的冲突，请处理后再运行。' >&2
    exit 1
fi

if ! staged_changes=$(git diff --cached --raw --no-renames --ignore-submodules=none --); then
    printf '%s\n' '无法检查主仓库暂存区中的子模块指针。' >&2
    exit 1
fi

if printf '%s\n' "$staged_changes" | grep -Eq '^:160000 |^:[0-7]{6} 160000 '; then
    printf '%s\n' '主仓库暂存区有子模块指针变更，请处理后再运行。' >&2
    exit 1
fi

# 递归检查各子模块的工作区和暂存区，允许重试时子模块暂未跟上父仓。
if ! git submodule foreach --quiet --recursive '
    if ! local_changes=$(
        git status --porcelain --untracked-files=normal --ignore-submodules=all &&
        git diff --cached --name-only --ignore-submodules=none --
    ); then
        printf "无法检查子模块 %s 的本地改动。\n" "$displaypath" >&2
        exit 1
    fi

    if [ -n "$local_changes" ]; then
        printf "子模块 %s 有本地改动，请处理后再运行。\n" "$displaypath" >&2
        exit 1
    fi
'; then
    exit 1
fi

if ! git pull --ff-only --no-recurse-submodules; then
    printf '%s\n' '主仓库拉取失败，子模块同步未开始。' >&2
    exit 1
fi

if ! git submodule update --init --recursive --checkout -- .; then
    printf '%s\n' '主仓库拉取已完成，子模块同步失败。请处理错误后重跑脚本。' >&2
    exit 1
fi

printf '%s\n' '主仓库和子模块拉取完成。'
