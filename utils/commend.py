import subprocess
import sys

def run_cmd(args, timeout=600):
    """
    封装的 subprocess 调用命令工具
    """
    try:
        # 这里假设系统中已经装好了 codeql 并且在环境变量中
        # 如果 args 里面没有带 codeql 的主命令，自动补上
        if args[0] != "codeql":
            args = ["codeql"] + args

        print(f"[CMD] 执行命令: {' '.join(args)}")
        
        result = subprocess.run(
            args, 
            capture_output=True, 
            text=True, 
            timeout=timeout,
            check=True  # 如果非 0 退出状态码抛出 CalledProcessError
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"[!] 命令执行失败，返回码: {e.returncode}", file=sys.stderr)
        print(f"[!] 错误输出:\n{e.stderr}", file=sys.stderr)
        raise
    except subprocess.TimeoutExpired as e:
        print(f"[!] 命令执行超时 ({timeout}s)", file=sys.stderr)
        raise
