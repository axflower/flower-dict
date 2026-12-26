# 办公与生活实用词组

`practical_phrases.tsv` 是 Flower contributors 为本项目独立选编的 120 个中文词组。
Copyright (c) 2026 Flower contributors. MIT 许可，全文见仓库根目录的 `LICENSE-MIT`。
该许可只适用于本表，不改变其他数据的许可或再分发条件。

| 场景 | 词数 | 示例 |
|---|---:|---|
| 人工智能 | 25 | 大语言模型、检索增强生成、本地推理 |
| 协作与开发 | 25 | 会议链接、协作文档、版本回滚 |
| 输入法与无障碍 | 25 | 词库更新、屏幕朗读、轮椅坡道 |
| 办事与配送 | 25 | 数电发票、取餐码、医保共济 |
| 出行与充电 | 20 | 地铁乘车码、值机选座、充电地图 |

## 读音和排序

选词时核对了提交 `8123086` 的完整词目目录和全部默认表。120 个词均为新增文字。
用 pypinyin 0.55.0 生成初稿后逐条核对，按“调整”的语义将“模型微调”和“接口联调”
的末字改为 `tiao`。所有读音均已写入表中。运行时无需 Python。

去除音节分隔符后，118 个全拼键无旧词，权重为 128。两个键有同音词，
“会议链接”和“核销码”采用较低权重 8，旧词“会议连接”和“盒小马”保留权重 1。
这些权重由项目指定，实际候选位置还受输入法排序和个人词典影响。

## 维护

本表随 `DEFAULT_TSV` 追加，也可通过 `table("practical")` 单独读取。
它属于已知读音表。完整目录中对应词目标记为 `E`，不会重复生成权重 1 的自动注音。
更新时同步 `vocabulary/words.txt`，重新构建词目与来源覆盖报告并运行下列检查。

```text
python scripts/build_recent_phrases.py --check --table practical
python scripts/build_vocabulary.py --check
python -m scripts.sync_rime_ice --check
cargo test --locked
```

表的 SHA-256 为 `e6ece26211994d0b411860215f173d6412c0a9c31b27a29575e307b040556b68`。
校验依据保存在 `vocabulary/coverage.json` 的 `baseline_sha256` 中。
