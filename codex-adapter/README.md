# Codex 版游戏工作室

在 Codex 中打开整个仓库，切换到 `codex/skills-agents` 并新建会话。无需安装 Claude Code。首次使用可输入

- `$next-step`　只读检查当前阶段
- `$prototype`　按原版流程构思或验证玩法
- `$team-ui 背包界面`　按项目配置组织 UI 工作
- `请调用 unity-specialist 子代理，只读审查当前 Unity 项目的架构。`

角色可用性取决于客户端和项目授权。项目默认配置可能选择单人模式。独立评审需要实际委派，不能用单会话分析代替。

## 日常验证

在仓库根目录运行，使用临时工程，不需要指定 Unity 项目。

| 想做什么 | 命令 |
| --- | --- |
| 快速检查，不消耗模型额度 | `./codex-adapter/studio verify` |
| 同步上游后自动检查并实际运行每个入口的代表场景 | `./codex-adapter/studio sync --full` |

第二条需要已登录的 Codex CLI，首次最多运行 127 个场景，子代理也会使用额度。异常时查看命令末尾的报告。同步不会自动提交或更新正式项目。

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

它会检查当前入口、获取 upstream/main、显示差异、合并到工作区并重新生成。无更新时跳过合并，继续验证。不会自动提交或推送。若上游开始维护同名适配目录，合并前会停止。若合并冲突或遇到未知工具，先查看 `git status`。保留合并时解决冲突，复核工具语义并更新 studio.py 和 runtime.md，再执行 generate。若要放弃正在进行的合并，使用 `git merge --abort`，再对照状态复查生成文件。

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

预览只列计划。当前版本在空白项目根目录新增约 905 个文件，包含以下内容。

- .agents/skills、.codex/agents、codex-adapter 下的运行说明、许可证和 unity-install.json 校验清单。
- .claude 下的原版工作流、角色、规则、模板和辅助脚本，以及 docs/engine-reference 和 studio-tests 原版测试规范。保留脚本供工作流调用，排除 .claude/settings.json，不注册自动 Hooks。
- 仅首次缺失时创建 project.yaml、CLAUDE.md、design/registry/entities.yaml、docs/registry/architecture.yaml、docs/architecture/tr-registry.yaml。生成的配置使用 ProjectVersion.txt 中的 Unity 版本及默认 Unity 专家路由。已有配置保留，请核实其引擎设置。后续升级 Unity 时自行复核配置。

不改 AGENTS.md、Assets、Packages、ProjectSettings 或全局设置。安装后从 Unity 根目录新开 Codex 会话，先用 `$next-step`。如果 Unity 在父仓库内，仍请打开 Unity 根目录。某些涉及 Git 的工作流会使用父仓库。

### 更新已安装项目

安装为本地副本，无常驻进程。先按上文更新并审查适配仓库。若本地已经是最新版本，直接运行

```sh
./codex-adapter/studio update "$project" --dry-run
./codex-adapter/studio update "$project"
```

每个项目分别执行。保留 unity-install.json，团队共享时与安装文件一起提交，并检查项目 .gitignore 是否排除了部分依赖。安装器拒绝同名冲突和指向外部的符号链接。更新会补回缺失的受管文件，清理已退役且未修改的文件。修改过的受管文件发生冲突时整批停止，请先合并或备份修改。更新期间避免并发编辑。脚本不自动提交项目改动。

## 测试范围与复核

快速检查复用原版脚本，检查入口、原文、配置、安装更新与测试目录。原版 [skill-test](../.claude/skills/skill-test/SKILL.md) 的四种模式只读取文件。组合命令中的在线阶段按 [原版测试规范](../studio-tests/README.md) 选择每个入口的一个代表情境，额外核对实际调用、操作记录、结果与未批准的文件变动。别名验证转发。上游脚本或钩子变更时同步暂停，请先审查脚本。

实际运行使用合成数据，包含改编的前置条件、审批停点和缺失数据分支。Agent 通过临时配置绑定，随机回执和派发记录只能验证父会话可见部分。未观察的子代理内部步骤、后续审批、真实发布、引擎编译和其他模型上的表现仍需单独验证。一个场景通过不能证明全部分支等价。

<details>
<summary>排查问题</summary>

- 审查完成后可用 `./codex-adapter/studio verify --full` 继续，无需重新合并。仅复用输入、版本、文件与校验记录一致且当前规则仍通过的结果。
- `./codex-adapter/studio regress skills sprint-status` 单独重跑。角色使用 `regress agents producer`。
- `./codex-adapter/studio audit` 只重算已有证据。报告位于 `.git/studio-runs/summary.md`，原始记录留在本地。非通过项目返回非零状态。工作树请用 `git rev-parse --git-path studio-runs` 定位。
- `./codex-adapter/studio verify --live` 单独运行三项边界测试，覆盖缺参数、配置覆盖和缺失源码。

</details>
