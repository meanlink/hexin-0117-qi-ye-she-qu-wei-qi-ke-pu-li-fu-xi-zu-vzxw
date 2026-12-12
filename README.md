# 棋页 · 社区围棋课谱例复习组

围棋班谱例、能力证据和重复节制经在线校验后生成满足先修证据与可用练习时长的已下发复习卡组。主要处理迟到或撤回的先修证据及重复投放会令推荐退化或旧卡组复检。

## 启动和演示

```sh
python3 -m app demo
python3 -m app seed
python3 -m app commands --role operator
python3 -m app call suggest-review --role viewer --body '{"group_key":"wk2","learner":"Mina","day":6,"minutes":8,"board_size":9}'
python3 -m unittest -q
```

Docker 启动使用 `docker compose up -d --build --wait`。Gateway 监听 `http://127.0.0.1:19826`，可用 `GET /health` 探测。`SERVICE_PORT` 可覆盖端口，`SERVICE_DATABASE` 可覆盖本地 SQLite 路径。`./data/service.sqlite3` 为默认本地文件。结束时运行 `docker compose down`；仅需清除本地状态时追加 `-v`。

HTTP 先 `POST /session` 取得短期令牌，然后将 JSON 发送给 `POST /commands/<命令>`。角色和本地演示口令对应 `admin/admin-demo`、`operator/operator-demo`、`viewer/viewer-demo`。详细 HTTP 协议见 [接口说明](docs/http.md)，通用配置见 [.env.example](.env.example)。

## 业务操作

- 三角色均可用 `skill-record`、`branch-outline`、`first-grades`、`graded-branches`、`direct-children`、`learner-record`、`club-roster`、`learner-interests`、`band-waitlist`、`shortcut-targets`、`card-record`、`board-examples`、`theme-examples`、`short-examples`、`note-record`、`approved-proofs`、`evidence-age`、`evidence-for-day`、`plan-record`、`student-sets`、`delivered-members`、`suggest-review`。
- 操作员和管理员可用 `mastery-cuts`、`enrol-learner`、`weekly-capacity`、`resting-members`、`pause-lessons`、`update-preferences`、`record-card`、`coach-examples`、`removed-examples`、`challenges-by-grade`、`log-lesson`、`student-proofs`、`proof-owners`、`issue-cards`、`skill-exposure`、`school-load`。
- 管理员专用 `teach-skill`、`held-skills`、`hold-skill`、`attach-prerequisite`、`retire-example`、`withdrawn-proofs`、`invalidate-proof`、`held-sets`、`register-lesson-topic`、`hold-lesson-topic`、`attach-topic-prerequisite`、`withdraw-library-score`。
- 串讲课排课另有 `register-library-score`、`level-score-counts`、`withdrawn-library-scores`、`topic-library`、`topic-record`、`open-lesson`、`lesson-record`、`deliver-library-score`、`lesson-resume`，规则与恢复流程见 [串讲课说明](docs/lesson.md)。

[值班交接](docs/shift.md)列出工作流、业务规则和故障分支。实例数据放在 `fixtures/day.json`，业务处理位于 `domain/`，`runtime/` 提供本地 HTTP、授权、审计与 SQLite WAL，`tests/` 包含回归测试。

## 运行环境

使用 Python 3.11.2 标准库及 SQLite WAL。Compose 启动 API、Gateway、Worker、存储健康检查和审计五个服务，共用名为 `state` 的持久化卷。自带 `unittest` 测试套件，也可用环境已有的 `pytest -q` 执行。许可见 [MIT LICENSE](LICENSE)。
