# Codex 版游戏工作室

在 Codex 中打开整个仓库，切换到 `codex/skills-agents` 并新建会话。无需安装 Claude Code。首次使用可输入

- `$next-step`　只读检查当前阶段
- `$prototype`　按原版流程构思或验证玩法
- `$team-ui 背包界面`　按项目配置组织 UI 工作
- `请调用 unity-specialist 子代理，只读审查当前 Unity 项目的架构。`

角色可用性取决于客户端和项目授权。项目默认配置可能选择单人模式。独立评审需要实际委派，不能用单会话分析代替。

## 文件归属

| 位置 | 维护方式 |
| --- | --- |
| `.claude/`、`CLAUDE.md`、`project.yaml` 以及原有模板与脚本 | 保持上游内容，执行时按需读取 |
| `codex-adapter/` | 手写规则、生成与同步工具、测试、说明，以及自动生成的文件校验清单 |
| `.agents/skills/` | 自动生成的 Skill 入口和显式调用策略 |
| `.codex/agents/` | 自动生成的角色 TOML |

仅在本仓库中启用。保留原始目录才能解析引用。未安装 Codex Hooks，未修改全局配置。原版需要自动触发的事件不随本适配生效。运行时按 [映射说明](runtime.md) 处理原版工具、协作和审批。生成器只读取元数据，不执行上游脚本。工作流本身可能需要 Bash、Python、游戏引擎等。

## 更新上游

需要 Git 和 Python 3.11 以上版本。macOS 或 Linux 在仓库根目录运行以下命令。首次从自己的 Fork 重新克隆时，若 `git remote -v` 中没有 upstream，先运行

```sh
git remote add upstream https://github.com/Donchitos/Claude-Code-Game-Studios.git
```

在干净的适配分支上运行

```sh
git switch codex/skills-agents
./codex-adapter/studio sync
```

它会检查当前入口、获取 upstream/main、显示差异、合并到工作区并重新生成。无更新时直接退出。不会自动提交或推送。若上游开始维护同名适配目录，合并前会停止。若合并冲突或遇到未知工具，先查看 `git status`。保留合并时解决冲突，复核工具语义并更新 studio.py 和 runtime.md，再执行 generate。若要放弃正在进行的合并，使用 `git merge --abort`，再对照状态复查生成文件。

```sh
./codex-adapter/studio generate
./codex-adapter/studio check
./codex-adapter/studio test
git status --short
git diff --cached --stat
```

检查新增工具、权限、辅助脚本和提示词正文。校验通过只代表结构与引用正确。确认后将变更提交到自己的分支。

```sh
git add .agents/skills .codex/agents codex-adapter
git diff --cached --check
git commit -m "Sync upstream studio workflows and refresh Codex entries"
git push origin codex/skills-agents
```

也可以用 `python3.12 codex-adapter/studio.py check` 等价调用 Python 脚本。请勿手改生成文件。清单记录 SHA-256，遇到冲突会停止，删除过期入口时只清理哈希仍匹配的受管文件。升级后在新会话中重新验证只读 Skill、代表性团队流程和实际子代理调用。
