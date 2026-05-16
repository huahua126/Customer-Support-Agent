# 灵活回答分支变更说明

## 1. 分支信息
- 当前分支：`灵活回答`
- 父分支：`中文显示`
- 对比基准分支：`中文显示`（commit `bdf260c`）
- 生成时间：2026-05-07
- 当前分支最新 commit：`762858a`（灵活回复i）

## 2. 分支创建背景

`中文显示` 分支完成了前端 customer 和 employee-dashboard 的中英文默认显示与切换功能，但后端客诉回复仍使用固定的英文模板，存在以下问题：

1. 回复内容千篇一律，无法根据投诉的具体内容、类别、情绪做个性化调整；
2. 回复一律使用英文，无法适配中文或其他语言客户；
3. 优先级判断仅依赖简单关键词匹配，缺乏模型对投诉全文的深层理解；
4. 缺少对高风险投诉（法律威胁、退款争议、严重不满等）的人工升级判断能力；
5. 高风险投诉缺少对内部管理员的紧急通知机制。

`灵活回答` 分支在 `中文显示` 分支的基础上，将固定模板回复改为 LLM 动态生成个性化回复，同时增强优先级判断、新增人工处理判断和内部紧急邮件提醒，并加入完整的 fallback 安全兜底机制。

## 3. 核心功能变化

- **固定模板回复已被替换**：原先 3 套英文硬编码模板 + 3 条 FAQ 片段（来自 `company_policies.json`）不再作为主要回复方式
- **引入 LLM 动态生成回复**：模型根据投诉内容、类别、情绪、优先级、建议动作、人工升级状态共六维上下文，生成个性化回复
- **支持投诉语言识别**：模型检测投诉文本语言（中文/英文/其他），并以相同语言生成回复。中文投诉 → 中文回复，英文投诉 → 英文回复
- **支持模型判断优先级**：LLM 综合投诉全文、类别、情绪、关键词规则提示进行评估，规则仅作为参考，最终判断由模型完成，并给出详细理由
- **支持人工处理判断**：模型根据 7 大类标准判断投诉是否需要人工介入，包括法律风险、财务争议、强烈不满、严重服务故障、敏感内容、模型不确定性、高优先级
- **支持高风险投诉内部邮件提醒**：若投诉被判定为需要人工处理，系统自动向管理员邮箱发送中文紧急提醒邮件，标题包含 `【紧急客诉处理】` 字样
- **加入 fallback 安全回复机制**：LLM 调用失败时自动降级为安全兜底模板（中英文各两套），不承诺赔偿或退款，高风险场景仍包含人工转交通知

## 4. Agent 流程变化

### 4.1 节点顺序调整

```
旧流程:
validate → categorize → sentiment → priority → response → suggestion
  → reevaluate → escalation → human / END

新流程:
validate → categorize → sentiment → priority → suggestion → escalation
  → response → reevaluate → END
```

关键变化：
- `suggestion` 和 `escalation` 移至 `response` 之前 → 回复生成时可获取建议动作和人工处理判断
- `human_node` 移除 → 人工升级由内部邮件通知取代，不再仅打印到控制台
- `route_after_escalation` 条件边移除 → 不再有 human 分支路由

### 4.2 被修改的节点

| 节点 | 修改内容 |
|------|----------|
| `priority_node` | 新增 `rule_hint` 参数，将关键词检测结果作为上下文传给 LLM |
| `escalation_node` | 输入参数从 `(complaint, reevaluated_priority, reason)` 改为 `(complaint, category, sentiment, priority, suggestions)`；prompt 扩展为 7 类人工判断标准 |
| `response_node` | 输入参数从 3 个增至 6 个（+ sentiment, suggestions, escalation_required）；输出从纯字符串改为 `ResponseOutput(subject, body)`，分别存入 `response_email` 和 `response_subject` |
| `reevaluate_node` | 不再写入 `escalation_reason`（该字段已由 escalation_node 设置） |

### 4.3 被移除的节点

- `human_node` — 原来仅 print 到控制台，实际无人工处理逻辑。人工升级由 worker 的内部邮件通知替代
- `route_after_escalation` 条件边 — 不再需要 human 分支路由

### 4.4 数据流转

```
complaint_text 进入 validate
  → [valid] → categorize → sentiment → priority（含 priority_reason）
  → suggestion（生成 actions） → escalation（生成 escalation_required + escalation_reason）
  → response（读取以上全部，生成 subject + body）
  → reevaluate（基于 response 重新评估 priority，生成 reevaluated_priority）
  → worker 读取：reevaluated_priority, escalation_required, response_email, response_subject
```

## 5. 后端变化

### 5.1 Backend/worker.py（修改）

- 新增 `_send_internal_alert()` 函数：当 `escalation_required == True` 时，向管理员邮箱（`.env` 中的 `EMAIL_ADDRESS`）发送中文紧急提醒邮件，标题格式为 `【紧急客诉处理】{类别} - 优先级{优先级} - 客户{邮箱}`，正文包含投诉原文、优先级、人工处理原因、客户回复草稿、客户信息
- 邮件主题改为使用 LLM 生成的 `response_subject`，fallback 为原硬编码值
- 客户邮件发送、`mark_email_sent`、resolution 决策、DB 更新均独立 try/except 包裹，单步失败不崩溃
- resolution 决策失败时，fallback 为 `escalated` 状态

### 5.2 数据库结构

**本分支未修改数据库结构。**
`Backend/models.py`、`Backend/schemas.py`、`Backend/crud.py`、`Backend/api.py` 均未修改。
数据库字段名和 API 返回字段名保持不变。

### 5.3 邮件服务

`Email/email_service.py` 和 `Email/config.py` 未修改。内部紧急邮件复用现有 `send_email()` 函数，新增对 `EMAIL_ADDRESS` 常量的引用（从 `Email/config.py` 导入）。

## 6. 前端变化

**本分支未涉及前端核心显示逻辑修改。**

`Frontend/customer/` 和 `Frontend/employee-dashboard/` 目录下所有文件未修改。
前端中英文切换功能（i18n）、语言切换按钮、翻译字典、localStorage 持久化全部保持不变。

## 7. 回复生成机制

### 7.1 输入信息

`response` agent 接收以下 6 项输入：
- `complaint_text` — 客户投诉原文
- `category` — LLM 判断的投诉类别（payment_issue / delivery_issue / technical_issue / feedback / other）
- `sentiment` — LLM 判断的情绪（angry / neutral / chill）
- `priority` — LLM 判断的优先级（high / medium / low）
- `suggestions` — LLM 建议的处理动作列表
- `escalation_required` — LLM 判断的是否需要人工处理（true / false）

### 7.2 生成方式

通过 `ChatPromptTemplate` 构造 prompt，调用 DashScope qwen-plus 模型（`langchain_openai.ChatOpenAI`，temperature=0.2），模型输出 JSON 格式的 `ResponseOutput`（subject + body）。

### 7.3 安全约束

Prompt 中明确规定：
- 严禁承诺具体赔偿金额、退款金额或经济补偿
- 严禁承认法律责任或公司过错
- 严禁保证除24小时人工回复外的确定性处理时间
- 严禁做出无法兑现的承诺

### 7.4 人工转交通知

若 `escalation_required == True`，模型在回复末尾追加同语言的人工转交通知：
- 中文：`"我们已将您的问题转交给专门客服人员，将在24小时之内回复您。"`
- 英文：`"We have forwarded your case to a dedicated support specialist who will respond within 24 hours."`
- 其他语言：尽量以投诉语言表达相同含义

## 8. 优先级与人工处理判断

### 8.1 优先级判断

由 `priority.py` agent 完成，机制为规则+模型混合判断：
- 先通过 `policy_agent.detect_high_priority_keywords()` 检测是否命中高优先级关键词（double payment、fraud、legal、chargeback 等）
- 将关键词检测结果作为 `rule_hint` 传入 LLM prompt
- LLM 综合投诉内容、类别、情绪、严重程度、紧急性、客户流失风险等因素，给出低/中/高优先级及详细理由
- 规则仅作为参考提示，最终判断权在模型

### 8.2 人工处理触发条件

由 `escalation.py` agent 判断，以下任一条件满足即判定为需要人工处理：

1. **法律/合规风险**：法律威胁、诉讼提及、欺诈指控、chargeback 威胁
2. **财务争议**：退款要求、双倍扣款、价格争议、赔偿请求
3. **强烈不满**：愤怒情绪 + 具体诉求、威胁不再使用服务
4. **严重服务故障**：订单长期未收到、服务完全不可用、多次未解决
5. **敏感/不安全内容**：骚扰、歧视、暴力威胁、自残暗示
6. **模型不确定性**：信息不足、跨类别混合、投诉文本模糊
7. **高优先级**：priority 为 "high" 时自动触发

## 9. 内部邮件提醒机制

### 9.1 触发条件

`escalation_required == True` 时触发。

### 9.2 收件人

系统管理员邮箱（`.env` 中的 `EMAIL_ADDRESS`，即发件邮箱自身）。

### 9.3 邮件内容

| 字段 | 内容 |
|------|------|
| 标题 | `【紧急客诉处理】{category} - 优先级{priority} - 客户{email}` |
| 投诉原文 | 客户提交的原始投诉文本 |
| 优先级 | 模型判断的优先级（high / medium / low） |
| 是否需要人工处理 | 是 |
| 人工处理原因 | 模型给出的详细原因（命中了哪些标准） |
| 客户回复草稿 | 模型生成的客户回复全文 |
| 客户信息 | 邮箱、订单号、投诉类别、情绪 |

### 9.4 邮件语言

内部紧急邮件统一使用中文。

## 10. fallback 机制

### 10.1 回复生成 fallback

`response.py` 中 LLM 调用被 try/except 包裹。若调用失败（网络异常、API 不可用、返回格式错误等），系统：
1. 通过 `_detect_language()` 检测投诉文本的中文/英文倾向
2. 选择对应语言的 fallback 模板
3. 根据 `escalation_required` 选择含/不含人工转交通知的版本
4. 返回安全的 `ResponseOutput`
5. 打印 `⚠️  Response LLM failed, using fallback template` 日志

### 10.2 Worker 各环节 fallback

- **客户邮件发送失败** → 打印错误日志，继续处理后续步骤
- **邮件标记失败** → 打印错误日志，继续处理
- **内部紧急邮件发送失败** → 打印错误日志，不影响主流程
- **Resolution 决策失败** → `decision = None`，fallback 将投诉标记为 `escalated`
- **DB 更新失败** → 打印错误日志
- **整个 Agent 调用失败** → 打印错误日志，跳过该投诉，继续处理下一条

### 10.3 系统不崩溃保障

每个投诉的处理流程从 Agent 调用到邮件发送到 DB 更新，每一步均独立 try/except，任意环节失败不会导致 worker 崩溃。

## 11. 依赖变化

**本分支未新增依赖。**
`requirements.txt`、`package.json`、`package-lock.json` 均未修改。
所有新增代码复用项目已有的 `langchain_core`、`langchain_openai`、`pydantic` 等依赖。

## 12. 新增文件

本分支未新增业务代码文件。
仅新增本文档 `FLEXIBLE_RESPONSE_CHANGES.md`。
比对 `中文显示` 分支时，检测到 `.claude/settings.json` 被新增，该文件为 Claude Code 本地配置文件，不应提交到仓库。

## 13. 修改文件

| 文件 | 修改原因 |
|------|----------|
| `Agent/state.py` | 新增 `response_subject` 字段，存储 LLM 生成的个性化邮件主题 |
| `Agent/graph.py` | 调整节点顺序（suggestion→escalation→response→reevaluate）；response_node 传入更多上下文；移除 human_node 和 route_after_escalation |
| `Agent/agents/response.py` | 完全重写：从固定模板规则匹配改为 LLM 动态生成个性化回复（含语言识别、人工转交通知、fallback 安全兜底） |
| `Agent/agents/priority.py` | 引入关键词规则检测作为 LLM 参考上下文，增强 prompt 使模型综合判断并输出详细理由 |
| `Agent/agents/escalation.py` | 增强 prompt 加入 7 类人工判断标准；调整函数签名以接收更多上下文信息 |
| `Backend/worker.py` | 新增内部紧急邮件通知；使用 LLM 生成的动态邮件主题；各环节独立 try/except 容错；resolution 失败 fallback |

## 14. 不建议提交或需要忽略的文件

| 文件 | 原因 |
|------|------|
| `.idea/workspace.xml` | IDE 配置，不同开发者环境不同 |
| `.claude/settings.json` | Claude Code 本地配置，不应提交 |
| `.env` | 包含 API Key 和邮箱密码等敏感信息 |
| `.env.example` | 本地环境配置模板，已从仓库忽略 |
| `complaints.db` | SQLite 数据库文件，本地测试数据，已从仓库忽略 |
| `node_modules/` | npm 依赖，已在 .gitignore 中 |
| `__pycache__/` | Python 编译缓存，已在 .gitignore 中 |
| `*.pyc` | Python 编译文件，已在 .gitignore 中 |
| `Agent/agents.zip` | Agent 代码压缩备份 |

## 15. 测试与验证方式

### 15.1 前置条件

```bash
conda activate langchain   # 后端 Python 环境
conda activate node20      # 前端 Node.js 20+ 环境（如仅测后端可跳过）
```

### 15.2 启动后端 API

```bash
conda activate langchain
cd 项目根目录
python main_api.py
# 后端运行在 http://localhost:8000
```

### 15.3 启动 Worker

```bash
conda activate langchain
cd 项目根目录
python main_worker.py
# Worker 读取数据库中 status=new 的投诉，处理后发送邮件，然后退出
```

### 15.4 启动前端（可选，验证中英文切换未被破坏）

```bash
# 终端 A: Customer 前端
conda activate node20
cd Frontend/customer
npm run dev
# 运行在 http://localhost:5173

# 终端 B: Employee-Dashboard 前端
conda activate node20
cd Frontend/employee-dashboard
npm run dev
# 运行在 http://localhost:5174
```

### 15.5 提交测试投诉

```bash
# 中文低风险投诉
curl -s -X POST http://localhost:8000/complaints \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","order_id":"ORD-001","complaint_text":"我的订单显示已发货但物流信息三天没更新了，能帮我查一下吗？"}' | python -m json.tool

# 中文高风险投诉（双倍扣款 + 法律威胁）
curl -s -X POST http://localhost:8000/complaints \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","order_id":"ORD-002","complaint_text":"你们多扣了我两次钱！这是欺诈！我要求立刻退款，否则我会向消费者协会投诉并起诉你们！"}' | python -m json.tool

# 英文低风险投诉
curl -s -X POST http://localhost:8000/complaints \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","order_id":"ORD-003","complaint_text":"I would like to give some feedback on the new website design. The checkout button color is hard to see."}' | python -m json.tool

# 英文高风险投诉（chargeback 威胁）
curl -s -X POST http://localhost:8000/complaints \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","order_id":"ORD-004","complaint_text":"I never received my order and you refuse to refund me. I will file a chargeback with my bank immediately if this is not resolved today."}' | python -m json.tool
```

### 15.6 验证动态回复是否生效

运行 `python main_worker.py` 后，检查 Worker 日志输出：
- 每条投诉显示 `Processing complaint <id>` → Agent 各节点执行 → `Auto-resolved` 或 `Escalated`
- 成功标志：无 `❌` 错误日志，无 `⚠️ Response LLM failed` 日志

### 15.7 验证中英文/多语言回复

检查收件箱（`.env` 中 `EMAIL_ADDRESS` 配置的邮箱）中的客户邮件：
- 中文投诉 → 邮件 subject 和 body 使用中文
- 英文投诉 → 邮件 subject 和 body 使用英文
- 回复内容为个性化内容，非固定模板（每次提交内容不同则回复也应不同）

### 15.8 验证人工处理和内部邮件提醒

检查收件箱中是否存在标题以 `【紧急客诉处理】` 开头的邮件：
- ORD-002（双倍扣款+法律威胁）→ 应收到内部紧急邮件
- ORD-004（chargeback 威胁）→ 应收到内部紧急邮件
- ORD-001（物流延迟）→ 不应收到内部紧急邮件
- ORD-003（英文反馈）→ 不应收到内部紧急邮件

### 15.9 验证 fallback 机制

临时将 `.env` 中的 `DASHSCOPE_API_KEY` 改为无效值，重新运行 Worker，确认：
- Worker 日志中出现 `⚠️  Response LLM failed, using fallback template`
- 客户邮件仍然正常发送（使用 fallback 安全模板）
- Worker 不崩溃

完成后恢复正确的 API Key。

### 15.10 验证中英文切换未被破坏

1. 打开 http://localhost:5173，确认页面默认显示中文
2. 在 Sidebar 底部找到语言切换按钮，切换为英文，确认页面文案变为英文
3. 刷新页面，确认语言偏好保持（localStorage 持久化）
4. 对 http://localhost:5174 重复以上测试

## 16. 推荐测试用例

| # | 投诉文本 | 预期结果 |
|---|----------|----------|
| 1 | `"我的订单显示已发货但物流信息三天没更新了，能帮我查一下吗？"` | 中文回复；不包含人工转交通知；无内部紧急邮件 |
| 2 | `"你们多扣了我两次钱！这是欺诈！我要起诉你们！"` | 中文回复；末尾含"我们已将您的问题转交给专门客服人员，将在24小时之内回复您。"；收到内部紧急邮件 |
| 3 | `"I want to give feedback on the new UI, it looks great but the button is too small."` | 英文回复；不包含 human notice；无内部紧急邮件 |
| 4 | `"I was charged twice for my order and nobody is helping me. I will contact my lawyer."` | 英文回复；末尾含"respond within 24 hours"；收到内部紧急邮件 |
| 5 | `"请问你们支持货到付款吗？"` | 中文回复（咨询类）；不包含人工转交通知；无内部紧急邮件 |

## 17. 合并到父分支或 main 前的注意事项

- [ ] 已测试 LLM 动态回复功能正常（至少 2 条中文 + 2 条英文投诉）
- [ ] 已测试高风险投诉的内部邮件提醒功能正常
- [ ] 已确认 `.env`、`complaints.db`、`.idea/`、`.claude/` 不会被提交
- [ ] 已确认没有破坏"中文显示"分支的中英文切换功能（customer:5173 + employee:5174 均正常）
- [ ] 已确认 fallback 逻辑有效（模拟 API 不可用场景）
- [ ] 已确认回复内容谨慎、专业，无不恰当的赔偿承诺或法律责任承认
- [ ] 已确认 `requirements.txt` 无新增依赖，环境无需额外安装
- [ ] 如果要合并到 main，建议先合并 `中文显示` → main，再合并 `灵活回答` → main；或按项目实际情况直接合并 `灵活回答` → main（因为 `灵活回答` 已包含 `中文显示` 的全部提交）
