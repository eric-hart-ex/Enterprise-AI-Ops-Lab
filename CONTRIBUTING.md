# 迭代与维护规范

## 建议工作流程

1. 提交功能需求或缺陷记录，写清业务问题、使用者、输入输出、验收条件。
2. 为较大功能建立独立分支，如 `feature/content-topic-pool` 或 `fix/seo-csv-import`。
3. 最小可运行修改后执行本地测试，检查页面在桌面和手机宽度下的可用性。
4. 审核新增数据、公开内容、模型输入与权限；不提交任何真实凭据。
5. 合并至 main 后更新 CHANGELOG，按版本号记录可验证成果。

## 提交示例

- feat(content): add topic pool
- fix(seo): handle empty position values
- docs: update iteration roadmap
- test: cover knowledge retrieval
- chore: update deployment workflow

## 本地检查

```bash
python -m unittest discover -s tests
node --check assets/app.js
node tests/test_frontend.cjs
```

## 业务验证证据

每个迭代建议记录：使用场景、改进前耗时、改进后耗时、质量问题、失败样例、人工复核和下一步。请用虚构或脱敏样例展示过程，不公布企业机密。

## 版本原则

- Patch：修复现有功能，不改变业务流程。
- Minor：新增兼容能力。
- Major：数据模型或接口发生不兼容变化，提供迁移说明。
