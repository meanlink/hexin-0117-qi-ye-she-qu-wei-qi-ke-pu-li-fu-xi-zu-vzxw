# 十三路串讲课排课

零基础班按棋盘大小（9/13/19）管理谱库与课目，在限定总时长内排出一节先修有序、五课目封顶的串讲课，并支持讲谱登记与中断恢复。

## 领域对象

- 课目 `lesson_topics`：带分支（死活、手筋、收官……）、级别（1-9）和状态（在用 `active` / 停用 `held`）。先修关系存于 `topic_prerequisites`，挂接时拒绝成环。
- 谱 `library_scores`：归属一个课目，带棋盘大小、用时和状态（在用 `ready` / 已撤 `withdrawn`）。
- 课表 `lessons` 与讲谱明细 `lesson_items`：一堂课最多五个不同课目，每个课目选一张在用谱，位置即讲谱顺序。

## 排课规则（`open-lesson`）

输入课号、棋盘大小、总时长和目标课目列表。系统先求目标课目的先修闭包（共用基础课只出现一次），再按 Kahn 拓扑确定出列顺序：先修课目必在相应课目之前；同条件下教练点名的目标课与级别、分支共同决定确定次序，因此同一份数据重复排课结果完全一致。

- 每个课目只选一张该棋盘下在用、用时最短的谱；停用课目、已撤谱都不入选。
- 先修课目排不进去（停用、无在用谱或时长不足）时，其全部下游课目连锁不可排。
- 总时长内依次装箱，最多五个课目；一张也排不进返回 `lesson_short` 缺课错误。
- 同一课号重复或并发提交不报错，返回同一份已落库课表，讲谱顺序天然相同。

## 讲谱登记与中断恢复

- `deliver-library-score` 每讲完一张登记一次；未登记先修谱时下游谱不能登记，已登记的谱不能重复登记。全部登记完课表置为 `completed`。
- `lesson-record` 按课号回查讲谱顺序、每张用时、已用分钟数和剩余分钟数。
- 中断后若教研员停用了某个课目，`lesson-resume` 仍返回已讲谱与已用时长，并把停用课目从余单移到 `dropped_topics`；被移出的先修不再阻塞登记，余下谱可按任意顺序登记。

## 谱数统计

`level-score-counts` 按级别汇总某棋盘下仍在用的谱数：已撤的谱不计，停用课目名下的谱也不计。`withdrawn-library-scores` 单独统计已撤谱存量（例如三万余张历史撤谱），便于核对容量。

## 性能

排课与计数全部走 `(board_size, state, topic)` 索引，先修闭包用递归 CTE 一次求出。存储层按线程复用 WAL 连接并采用 `synchronous=NORMAL`，在含 32768 张已撤谱的库上连排 64 堂课时，开课与计数的 95 分位耗时均低于 3 毫秒。

## 命令与角色

| 命令 | 角色 |
|---|---|
| `register-lesson-topic`、`hold-lesson-topic`、`attach-topic-prerequisite`、`withdraw-library-score` | admin |
| `register-library-score`、`open-lesson`、`deliver-library-score`、`withdrawn-library-scores` | operator、admin |
| `level-score-counts`、`topic-library`、`topic-record`、`lesson-record`、`lesson-resume` | viewer、operator、admin |
