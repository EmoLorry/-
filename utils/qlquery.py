import os
import sys

# 将项目根目录加入模块搜索路径，以便能正常导入 utils 下的模块
project_root = '/home/lorry/桌面/demo'
if project_root not in sys.path:
    sys.path.append(project_root)

from utils.commend import run_cmd

def run_codeql_query(db_path, query_path, output_dir, format_type='json'):
    """
    通过 CodeQL CLI 在给定数据库上执行查询，并将结果导出为指定格式 (json/csv 等)。
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
        
    query_name = os.path.splitext(os.path.basename(query_path))[0]
    bqrs_out_path = os.path.join(output_dir, f"{query_name}_results.bqrs")
    decoded_out_path = os.path.join(output_dir, f"{query_name}_results.{format_type}")

    print(f"[*] 准备在数据库 [{db_path}] 上运行查询 [{query_path}]...")

    # ==========================
    # 步骤 1: 运行查询并输出 bqrs
    # ==========================
    # codeql query run --database=<db_path> --output=<bqrs_path> <query.ql>
    cmd_query = [
        "query", "run",
        f"--database={db_path}",
        f"--output={bqrs_out_path}",
        query_path
    ]
    
    print("[*] 正在执行 CodeQL 查询...")
    run_cmd(cmd_query, timeout=300)
    print(f"[+] 查询完成，生成了原生结果文件: {bqrs_out_path}")

    # ==========================
    # 步骤 2: 将 bqrs 解码为你需要的格式 (比如 json) 获得包含路径的值
    # ==========================
    # codeql bqrs decode --format=json --output=<json_path> <bqrs_path>
    cmd_decode = [
        "bqrs", "decode",
        f"--format={format_type}",
        f"--output={decoded_out_path}",
        bqrs_out_path
    ]
    
    print(f"[*] 正在将原生结果解码为 {format_type} 格式...")
    run_cmd(cmd_decode, timeout=60)
    print(f"[+] 解析成功！最终结果保存在: {decoded_out_path}")
    
    return decoded_out_path

if __name__ == "__main__":
    # 测试用例配置
    test_db_path = "/home/lorry/桌面/demo/codeql_dbs/case01"
    test_query_path = "/home/lorry/桌面/demo/codeql_query/query.ql"
    test_output_dir = "/home/lorry/桌面/demo/results/case01_query_test"

    print("========== 开始测试 CodeQL 调用 ==========")
    final_result_file = run_codeql_query(
        db_path=test_db_path,
        query_path=test_query_path,
        output_dir=test_output_dir,
        format_type="json"
    )
    print("========== 测试完成 ==========")
    print(f"你可以打开 {final_result_file} 查看路径的详细提取情况了！")
