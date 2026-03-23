import os
import json
from openai import OpenAI


def LLM_fetch_02(target_statement, local_context, target_entities):
    prompt_template = """你是一个 Python 代码语义抽取助手。

你的任务非常简单：针对一条已经定位的疑似问题语句，从给定局部上下文中提取用于生成 CodeQL sink 规则的两个字段。

你只需要回答：
1. member_name：目标语句中方法调用的属性名（例如 obj.foo() 中的 foo）
2. target_callable：该目标语句所在的函数/方法名

重要约束：
1. 只根据给定代码回答，不能脑补。
2. 如果目标语句不是“对象方法调用”形式，member_name 返回空字符串。
3. 如果无法确定所在函数/方法，target_callable 返回空字符串。
4. 输出必须是单个 JSON 对象，不要输出 markdown，不要输出代码块，不要输出额外解释。

疑似问题语句：
{target_statement}

局部代码上下文：
{local_context}

已锁定核心实体：
{target_entities}

请严格输出如下 JSON：
{{
  "member_name": "",
  "target_callable": ""
}}"""
    
    context = prompt_template.format(
        target_statement=target_statement,
        local_context=local_context,
        target_entities=target_entities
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
        "member_name",
        "target_callable",
    }
    missing = required_keys - data.keys()
    if missing:
        raise ValueError(f"missing keys: {missing}")

    return data