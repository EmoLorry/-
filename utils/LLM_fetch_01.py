import os
import json
from openai import OpenAI



def LLM_fetch_01(target_statement, full_context):
    prompt_template = """你是一个高级代码安全分诊与路由专家（Triage & Routing Agent），目标语言为 Python。

系统已经定位出一行疑似问题语句。你的任务是基于该语句及其局部上下文，做“候选漏洞类型识别”和“后续分析路由”。
你不能断言漏洞已真实存在；只能基于给定代码做保守判断，不能脑补不存在的路径、输入或运行环境。
输出必须是单个 JSON 对象，不要输出任何额外解释。

目标代码上下文：
{full_context}

疑似问题语句：
{target_statement}

请输出以下字段：
- candidate_vulnerability_type：只能取 NPD / SQL Injection / Command Injection / Unknown
- statement_role：只能取 Sink / Source / Guard / Propagation / Local API Misuse / Unknown
- target_entities：触发问题的核心变量、对象或参数名，返回数组
- local_analysis_reasoning：1~3句，只能基于局部代码事实，不得宣称漏洞已确认
- flow_scope：只能取 none / intraprocedural / interprocedural
- analysis_kind：只能取 taint / nullability / local_semantic_check / constant_propagation / unknown

路由规则：
1. flow_scope = none：
   当前上下文已足够完成局部判断，不需要继续做程序级数据流或路径分析。
   常见于：局部固定值、直接字面值、明确且直接生效的防护逻辑、局部 API 误用。

2. flow_scope = intraprocedural：
   需要继续分析，但关键实体的来源、传播、校验和触发条件都能在当前函数/方法内部闭环。

3. flow_scope = interprocedural：
   需要继续分析，且必须跨函数/方法边界追踪，例如调用返回值、实参到形参、返回值传播、对象属性、全局变量、模块变量或外部封装输入。

4. 若候选类型为 NPD：
   analysis_kind 通常为 nullability。
   若对象是否为 None 可在当前函数内判断，则优先 intraprocedural；
   若需追踪其他函数返回值、对象属性或全局状态，则为 interprocedural。

5. 若候选类型为 SQL Injection 或 Command Injection：
   analysis_kind 通常为 taint。
   若危险参数的构造与传播都在当前函数内，则优先 intraprocedural；
   若需追踪调用者、被调函数返回值、对象属性、全局状态或框架入口，则为 interprocedural。
   若参数是硬编码常量、固定安全值，或局部上下文已明确显示安全封装，则可设为 none。

6. 若证据不足但明显需要继续追踪，优先选择 intraprocedural 或 interprocedural，不要误判为 none。

请严格输出：
{{
  "candidate_vulnerability_type": "NPD | SQL Injection | Command Injection | Unknown",
  "statement_role": "Sink | Source | Guard | Propagation | Local API Misuse | Unknown",
  "target_entities": ["x"],
  "local_analysis_reasoning": "基于代码事实的简要分析",
  "flow_scope": "none | intraprocedural | interprocedural",
  "analysis_kind": "taint | nullability | local_semantic_check | constant_propagation | unknown"
}}"""

    context = prompt_template.format(
        target_statement=target_statement,
        full_context=full_context
    )

    client = OpenAI(
        #api_key=os.getenv("DASHSCOPE_API_KEY"),
        api_key='sk-d39e595c5f964c9da52e1d90b27c320a',
        # 注意: 不同地域的base_url不通用（下方示例使用北京地域的 base_url）
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )

    completion = client.chat.completions.create(
        model="qwen-plus",
        messages=[
            {"role": "system", "content": "你是严格的安全分诊路由器，只输出 JSON。"},
            {"role": "user", "content": context},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )

    content = completion.choices[0].message.content
    data = json.loads(content)

    required_keys = {
        "candidate_vulnerability_type",
        "statement_role",
        "target_entities",
        "local_analysis_reasoning",
        "flow_scope",
        "analysis_kind",
    }
    missing = required_keys - data.keys()
    if missing:
        raise ValueError(f"missing keys: {missing}")

    return data


