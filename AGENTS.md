# AGENTS.md

本文件面向在本仓库工作的 AI 编码助手（Codex、Claude 等）。请严格遵守。

## 分支与 PR

- 禁止直接推送到 `main`。
- 从 `main` 新建分支，命名为 `<人的GitHub账号>/<模块>/<主题>`，例如 `alice/beatjapgun/muzzle-flash`。
  - `<模块>` 优先用 `roadmap.json` 里的模块 id；没有合适的就用模组目录名（`region-meme`、`beatjap`、`beatjap-music`、`beatjapgun`）。
- 推送该分支，再向 `main` 开 PR。不要自行合并。

## 提交信息

- 使用中文，风格与现有提交一致，例如：`[需求 REQ-001] 重绘工坊矢量线稿`。
- 属于需求的工作以 `[需求 REQ-xxx]` 开头。
- 末尾加 trailer：`Agent: <agent名>`，例如 `Agent: codex`。
- 如果你的 git 身份是 `Codex <codex@localhost>` 这类 agent 身份，且那个人已完成一次性设置，仓库钩子会自动追加 `Owner: <GitHub账号>`。
- 如果钩子没有生效（`git config core.hooksPath` 不是 `.githooks`），而你知道对应人的 GitHub 账号，请手动加 `Owner: <账号>`。

一次性设置（由人执行）：

```sh
git config core.hooksPath .githooks
git config devconsole.owner <你的GitHub账号>
```

## 提交 PR 前

- 构建你改动过的每个模组：`./gradlew -p <目录> build`。Windows 上 `.\dev.ps1 build` 只覆盖 region-meme 和 beatjap（及其验证）；beatjap-music、beatjapgun 和 beatjap-world 请用 `.\gradlew.bat -p <目录> build`。
- PR 必须通过 CI 的 `build` 检查。
- 构建环境：Minecraft 26.3、NeoForge 26.3.0.118、Java 25。

## 任务进度与人工确认

- 任务的实时状态（认领、提交、驳回、确认完成）记在 GitHub Issue 上，由人在开发控制台里操作。
- 你（agent）**不得**把任何任务标记为 `done`，**不得**关闭、评论或修改 Issue。任务做完后，由任意一位人类成员在控制台里确认完成。
- `roadmap.json` 是计划清单。需要改它时（新增任务、补描述），保持“一个任务一行”的格式，不要重排或格式化整个文件。
- 修改模块清单、任务计划、模块路径或团队名单（roadmap.json、.devconsole.json）时，用开发控制台的「提交计划修改」，它会自动开 PR 并在构建通过后自动合并。
- 任务可以带 `type`（feature / bug / optimize / texture / model / copy / audio / balance / gameplay / infra）和 `priority`（P0 紧急阻塞、P1 高、P2 中、P3 低）。

## 禁止提交

- 构建产物和运行目录：`build/`、`.gradle/`、`.gradle-user-home/`、`run/`、`run-server/`、`logs/`。
- 密钥和凭据：`.env`、令牌、密码等。
- IDE 个人配置：`.idea/`、`.vscode/`。
