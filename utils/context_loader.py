import json
import os
import ast

class EnclosingNodeFinder(ast.NodeVisitor):
    def __init__(self, target_line):
        self.target_line = target_line
        self.best_node = None

    def generic_visit(self, node):
        if hasattr(node, 'lineno') and hasattr(node, 'end_lineno'):
            if node.lineno <= self.target_line <= node.end_lineno:
                # 获取函数或类作为局部上下文
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    self.best_node = node
        ast.NodeVisitor.generic_visit(self, node)

def load_context(scan_path, initial_json_path='/home/lorry/桌面/demo/data/example/initial.json'):
    # 1. 从 initial.json 查找对应的漏洞所在行
    filename = os.path.basename(scan_path)
    target_line = None
    
    if os.path.exists(initial_json_path):
        with open(initial_json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            for item in data:
                if item.get('文件名') == filename:
                    target_line = item.get('疑似漏洞代码行')
                    break
    
    if not target_line:
        raise ValueError(f"Could not find target line for {filename} in {initial_json_path}")
        
    # 2. 读取源代码
    with open(scan_path, 'r', encoding='utf-8') as f:
        source_code = f.read()
    
    lines = source_code.split('\n')
    target_statement = lines[target_line - 1].strip() if 0 < target_line <= len(lines) else ""
    
    # 3. 提取局部上下文 (所在函数)
    try:
        tree = ast.parse(source_code)
        finder = EnclosingNodeFinder(target_line)
        finder.visit(tree)
        
        if finder.best_node:
            start = finder.best_node.lineno - 1
            end = finder.best_node.end_lineno
            # 保留原本的换行符缩进
            local_context = '\n'.join(lines[start:end])
        else:
            # 若没找到合适的函数节点，回退到前后10行
            start = max(0, target_line - 10)
            end = min(len(lines), target_line + 10)
            local_context = '\n'.join(lines[start:end])
    except Exception:
        start = max(0, target_line - 10)
        end = min(len(lines), target_line + 10)
        local_context = '\n'.join(lines[start:end])
        
    return target_statement, local_context



def load_line(scan_path, initial_json_path='/home/lorry/桌面/demo/data/example/initial.json'):
    # 从 initial.json 查找对应的漏洞所在行
    filename = os.path.basename(scan_path)
    target_line = None
    
    if os.path.exists(initial_json_path):
        with open(initial_json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            for item in data:
                if item.get('文件名') == filename:
                    target_line = item.get('疑似漏洞代码行')
                    break
    
    if not target_line:
        raise ValueError(f"Could not find target line for {filename} in {initial_json_path}")
        
    return target_line