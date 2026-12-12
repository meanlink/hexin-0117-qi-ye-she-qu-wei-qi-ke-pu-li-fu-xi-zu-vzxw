# 棋页 · 社区围棋课谱例复习组值班交接

上游提供围棋班谱例、能力证据和重复节制，下游采用满足先修证据与可用练习时长的已下发复习卡组。

迟到或撤回的先修证据及重复投放会令推荐退化或旧卡组复检。在线计算依据为递归能力先修闭包、事件时态证据与用时装箱。

## 模块和业务规则

- 围棋先修图。能力等级与分支用于维护有向先修图，持久化依赖后可搜索深层先修缺口。
- 学员节奏。每周触达上限和学习兴趣可由教练修订，休息期暂停个性化卡组。
- 原题谱例。按棋盘尺寸和用时筛选例题，教案撤销与能力版本独立。
- 课后证据时序。只使用卡组生成时已发生的独立评分，老师可撤销错误归档；有效证据须满足分数和有效期。
- 复习卡组与频控。按先修拓扑、棋盘尺寸、时间和兴趣选例；下发卡组保存成员及版次、撤销先修后降级。

## 使用演示记录走完整班次

1. `suggest-review`（viewer）提交 `{"group_key": "wk2", "learner": "Mina", "day": 6, "minutes": 8, "board_size": 9}`。响应状态 200，核对 `{"reason": "matches"}`。
2. `issue-cards`（operator）提交 `{"group_key": "wk2", "learner": "Mina", "day": 6, "minutes": 8, "board_size": 9}`。响应状态 200，核对 `{"group_key": "wk2"}`。
3. `delivered-members`（viewer）提交 `{"group_key": "wk2"}`。响应状态 200，核对 `{"count": 1}`。
4. `suggest-review`（viewer）提交 `{"group_key": "wk2", "learner": "Mina", "day": 7, "minutes": 8, "board_size": 9}`。响应状态 200，核对 `{"reason": "needs_prereq"}`。
5. `invalidate-proof`（admin）提交 `{"note": "d12", "revision": 1}`。响应状态 200，核对 `{"revision": 2}`。
6. `issue-cards`（operator）提交 `{"group_key": "wk3", "learner": "Mina", "day": 14, "minutes": 8, "board_size": 9}`。响应状态 409，核对 `{"error": "no_safe_cards"}`。
