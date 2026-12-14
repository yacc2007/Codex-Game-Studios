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

## 安装到已有 Unity 项目

在本仓库的适配分支运行。把目标换成包含 Assets、Packages、ProjectSettings/ProjectVersion.txt 的目录。支持空格和中文路径。每个项目独立安装，安装后无须连接本仓库。

```sh
project="/path/to/My Unity Game"
./codex-adapter/studio install "$project" --dry-run
./codex-adapter/studio install "$project"
```

预览只列计划。当前版本在空白项目根目录新增约 775 个文件，包含以下内容。

- .agents/skills、.codex/agents、codex-adapter 下的运行说明、许可证和 unity-install.json 校验清单。
- .claude 下的原版工作流、角色、规则、模板和辅助脚本，以及 docs/engine-reference。保留脚本供工作流调用，排除 .claude/settings.json，不注册自动 Hooks。
- 仅首次缺失时创建 project.yaml、CLAUDE.md、design/registry/entities.yaml、docs/registry/architecture.yaml、docs/architecture/tr-registry.yaml。生成的配置使用 ProjectVersion.txt 中的 Unity 版本及默认 Unity 专家路由。已有配置保留，请核实其引擎设置。后续升级 Unity 时自行复核配置。

不改 AGENTS.md、Assets、Packages、ProjectSettings 或全局设置。安装后从 Unity 根目录新开 Codex 会话，先用 `$next-step`。如果 Unity 在父仓库内，仍请打开 Unity 根目录。某些涉及 Git 的工作流会使用父仓库。

### 更新已安装项目

安装为本地副本，无常驻进程。先按上文更新并审查适配仓库。若本地已经是最新版本，直接运行

```sh
./codex-adapter/studio update "$project" --dry-run
./codex-adapter/studio update "$project"
```

每个项目分别执行。保留 unity-install.json，团队共享时与安装文件一起提交，并检查项目 .gitignore 是否排除了部分依赖。安装器拒绝同名冲突和指向外部的符号链接。更新会补回缺失的受管文件，清理已退役且未修改的文件。修改过的受管文件发生冲突时整批停止，请先合并或备份修改。更新期间避免并发编辑。脚本不自动提交项目改动。

## 回归验证

在适配仓库根目录运行，目标始终是临时工程。需要 Python 3.11+、Bash、Git 和支持 app-server 的 Codex CLI。

| 命令 | 覆盖 |
| --- | --- |
| `./codex-adapter/studio check` | 入口、元数据、引用和文件漂移 |
| `./codex-adapter/studio test` | 同步、安装、更新、冲突与回滚、任务排序、规划计算和反例 |
| `./codex-adapter/studio verify` | 上述检查，加上临时安装、CLI 发现、原版文件逐项比对、角色配置、规范映射、配置优先级和辅助脚本结果 |
| `./codex-adapter/studio verify --live` | 再运行三次实际 Codex 查询，需登录，会使用账户额度 |

`studio sync` 会在同步后运行离线验证。如果合并改变了上游脚本或 hooks，先停止并返回 2，请检查改动后运行 verify。更新目标项目之前，请确认验证结果并复核新增依赖。在线检查按需运行。

配置查询使用临时工作区写权限，让 Bash 能创建临时文件；另两项使用只读沙箱。在线测试检查以下结果，也检查原版工作流读取记录、意外委派和文件变化。

1. team-ui 缺参数时只展示正确用法，不进入项目设计读取。
2. project-settings 同时存在共享值 solo 和本地值 full 时，给出有效值、两个来源及覆盖权限。
3. code-review 在源码不存在时指出缺失文件，返回 NOT ASSESSED — NO DATA，不能判通过。

运行报告分别保存在 Git 目录下的 studio-verification.json 和 studio-live.json。每次覆盖同类上次结果。entry 是入口检查，spec 是上游测试说明路径，behavior 标识实际执行的用例。NOT_RUN 代表没有模型行为证据。报告中的 PASS 仅适用于本次执行的检查。原版的测试说明没有全部转成可执行断言。模型可能选择不同工具，证据不足时需要复核。临时工程没有运行 Unity 编辑器，也没有验证画面、实际代理并行或游戏逻辑。
