import sys
import os
import shutil
import json
# 将项目根目录加入模块搜索路径，以便能正常导入 utils 下的模块
project_root = '/home/lorry/桌面/demo'
if project_root not in sys.path:
    sys.path.append(project_root)

from utils import context_loader
from utils.LLM_fetch_01 import LLM_fetch_01
from utils.LLM_fetch_02 import LLM_fetch_02
from utils.qlquery_template import assemble_inter_ql_template
from utils.commend import run_cmd
from utils.qlquery import run_codeql_query

def step_01(scan_path):
    # 1. 通过 context_loader 提取上下文
    target_statement, local_context = context_loader.load_context(scan_path)
    
    print(f"[*] 扫描目标: {scan_path}")
    print(f"[*] 漏洞语句: {target_statement}")
    print(f"[*] 提取的局部上下文代码:\n{local_context}")
    print(f"[*] 提取的局部上下文代码长度: {len(local_context)} 字符\n")
    #breakpoint()
    # 2. 调用大模型分析
    print("[*] 正在请求大模型进行 Triage 分析...")
    step01_result = LLM_fetch_01(target_statement, local_context)
    
    return step01_result


def step_02(scan_path,result1,codeql_database_path):
#result1结构
#{
#    "candidate_vulnerability_type": "NPD",
#    "statement_role": "Sink",
#    "target_entities": [
#        "obj"
#    ],
#    "local_analysis_reasoning": "obj 是 test1_get_object(False) 的返回值，其是否可能为 None 无法从当前 statement 判断；test1_foo() 被调用在 obj 上，若 obj 为 None 则触发 NPD。",
#    "flow_scope": "interprocedural",
#    "analysis_kind": "nullability"
#}
#第二步判断，如果flow_scope == none，则直接输出结果，否则继续调用大模型进行分析,
#否则后续需要调用Codeql和Z3进行分析。现在先给Codeql查路径做准备

#如果flow_scope是intraprocedural，则是函数内的查询，若flow_scope是interprocedural，则是跨函数查询
#这部分应该不需要LLM分析

#但是source约束或sink约束需要由LLM生成
#现在需要我们约束codeql的查询规则，我们需要调用LLM来生成codeql的查询规则

# 1. 提取基础信息
    target_line = context_loader.load_line(scan_path)
    flow_scope = result1.get("flow_scope")
    target_entities = result1.get("target_entities", [])
    statement_role = result1.get("statement_role")
    vuln_type = result1.get("candidate_vulnerability_type")
    # 获取完整的语句（用于 LLM 分析）
    target_statement, local_context = context_loader.load_context(scan_path)
    
    # 2. 终止条件拦截
    if flow_scope == "none":
        print(f"🟢 [安全/局部问题] 当前语句已在局部闭环，无需 CodeQL 分析。")
        return result1

    if statement_role == "Sink" or statement_role == "Source":
        print(f"🟡 [准备物理取证] 启动 CodeQL {flow_scope} 分析...")
    else:
        print(f"🟢 非source/sink类型，无需 CodeQL 分析。")
        return result1
    # 3. 呼叫 LLM 翻译 CodeQL 约束 (只生成核心 Predicate 代码片段)
    #这里首先实现的是NPD漏洞的codeql查询规则生成(针对method_call、sink的情况)
    llm_constraint_code = LLM_fetch_02(
        target_statement=target_statement,
        local_context=local_context,
        target_entities=target_entities,
    )

    # 4. 根据 flow_scope 选择基础模板，并组装最终的 QL 代码
    if flow_scope == "intraprocedural":
        final_ql_code = assemble_intra_ql_template(llm_constraint_code, statement_role)
    elif flow_scope == "interprocedural":
        final_ql_code = assemble_inter_ql_template(target_line,llm_constraint_code,statement_role)
    else:
        raise ValueError(f"Unknown flow_scope: {flow_scope}")

    # 5. 落盘写入文件
    query_path = '/home/lorry/桌面/demo/codeql_query/dynamic_query.ql'
    with open(query_path, 'w', encoding='utf-8') as f:
        f.write(final_ql_code)
        
    print(f"📝 CodeQL 脚本已生成至: {query_path}")

    # 6. 执行 CodeQL 查询 (通过 subprocess 调用 CLI)
    filename = os.path.basename(scan_path)
    filename_without_ext = os.path.splitext(filename)[0]+"new_query"
    test_db_path = codeql_database_path
    test_query_path = query_path
    # 拼接出存放到 results/<xxx> 目录的绝对路径
    test_output_dir = os.path.join(os.path.dirname(os.path.dirname(codeql_database_path)), 'results', filename_without_ext)

    print("========== 开始测试 CodeQL 调用 ==========")
    final_result_file = run_codeql_query(
        db_path=test_db_path,
        query_path=test_query_path,
        output_dir=test_output_dir,
        format_type="json"
    )
    print("========== 测试完成 ==========")
    print(f"可以打开 {final_result_file} 查看路径的详细提取！")
    return llm_constraint_code

if __name__ == "__main__":
    scan_path = '/home/lorry/桌面/demo/data/example/case01/case01.py'
    #scan_path = '/home/lorry/桌面/demo/data/example/case06/case06.py'
    #scan_path = '/home/lorry/桌面/demo/data/example/case07/case07.py'
    # 创建结果目录
    filename = os.path.basename(scan_path)
    filename_without_ext = os.path.splitext(filename)[0]
    results_dir = os.path.join(project_root, 'results', filename_without_ext)
    if not os.path.exists(results_dir): 
        os.makedirs(results_dir, exist_ok=True)
    

    #创建codeql数据库目录
    codeql_root_path = os.path.join(project_root, 'codeql_dbs')
    #os.makedirs(codeql_root_path, exist_ok=True)
    
    codeql_database_path = os.path.join(codeql_root_path, filename_without_ext)
    if os.path.exists(codeql_database_path):  
        print("删除已存在的数据库: %s" % codeql_database_path)
        shutil.rmtree(codeql_database_path)
        
    #创建codeql数据库
    code_path = os.path.dirname(scan_path)
    db_name = os.path.basename(code_path)
    print(f"正在创建 CodeQL 数据库: {codeql_database_path} (源码: {code_path})")
    run_cmd([
        "database", "create",
        codeql_database_path,
        "--language=python",
        f"--source-root={code_path}",
    ], timeout=600)
    print(f"数据库创建成功: {codeql_database_path}")


    # # 执行 step 1 分析
    # result1 = step_01(scan_path)
    # # 输出最终结果
    # print("\n========== LLM 分析结果 ==========")
    # print(json.dumps(result1, indent=2, ensure_ascii=False))
    # print("==================================")
    # # 保存结果到 results/<filename>/step01.json
    # output_path = os.path.join(results_dir, 'step01.json')
    # with open(output_path, 'w', encoding='utf-8') as f:
    #     json.dump(result1, f, indent=4, ensure_ascii=False)
    # print(f"[*] 分析结果已保存至: {output_path}")

    # 执行 step 2 分析

#这里先不执行step1，直接读取step01.json，方便调试
    step01_filepath = os.path.join(results_dir, 'step01.json')
    if os.path.exists(step01_filepath):
        with open(step01_filepath, 'r', encoding='utf-8') as f:
            result1 = json.load(f)
    else:
        print("[!] 未找到 step01.json，请先确保执行过 step_01")
        result1 = {}
      
    result2=step_02(scan_path, result1,codeql_database_path)


    # 输出最终结果
    print("\n========== LLM 分析结果 ==========")
    print(json.dumps(result2, indent=2, ensure_ascii=False))
    print("==================================")
    # 保存结果到 results/<filename>/step02.json
    output_path = os.path.join(results_dir, 'step02.json')
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result2, f, indent=4, ensure_ascii=False)
    print(f"[*] 分析结果已保存至: {output_path}")