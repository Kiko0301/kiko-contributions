# Kiko · 开源贡献

[查看统计数据](contributions.json) · [查看工作流](https://github.com/Kiko0301/kiko-contributions/actions/workflows/sync.yml) · [GitHub PR 列表](https://github.com/search?q=author%3AKiko0301+is%3Apublic+is%3Apr+is%3Amerged&type=pullrequests)

每 6 小时统计一次由 Kiko0301 创建、已合并到公开仓库的 PR。按目标仓库分组，最近 30 天包含统计当天和此前 29 个北京时间自然日。手动触发可在 Actions 中选择 Run workflow。

JSON v1 提供统计时间、累计合并数、仓库数、近 30 天合并数及各仓库的合并数量和最近 5 条记录。每条记录只保留编号、公开标题和合并时间。

使用 Python 3.9 以上版本与已登录的 GitHub CLI，在本地运行 `python3 collect.py` 即可生成数据。脚本遍历全部分页，超过 1,000 条时按合并日期分段查询。遇到不完整结果、重复记录或合并总数回落，会保留上一份数据。仓库转为私有或项目迁移时，请检查可见范围变化后再更新基线。
