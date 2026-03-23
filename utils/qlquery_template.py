import json

def assemble_inter_ql_template(target_line, llm_constraint, role):
    # 根据 LLM 第一步的判断，决定是找 Source 还是找 Sink
    # 解析 llm_constraint 拿到目标函数和方法信息
    if isinstance(llm_constraint, str):
        try:
            constraint_data = json.loads(llm_constraint)
        except Exception:
            constraint_data = {}
    elif isinstance(llm_constraint, dict):
        constraint_data = llm_constraint
    else:
        constraint_data = {}

    # 从 json 中提取所需属性，固定字段名
    method_name = constraint_data.get("member_name", "")
    callable_name = constraint_data.get("target_callable", "")
    
    # 行号优先使用 LLM 解析回来的，如果没有则使用探针给的 target_line
    line_number = constraint_data.get("target_line", target_line)

    if role == "Sink":
        pass 
    elif role == "Source":
        pass 
    
    # 使用基础字符串模板，利用 replace 来避免 f-string 大括号转义的麻烦
    template = """
/**
 * @name Interprocedural NPD candidate flow to a locked dereference sink
 * @kind path-problem
 */

import python
import semmle.python.dataflow.new.DataFlow

module NPDConfig implements DataFlow::ConfigSig {
predicate isSource(DataFlow::Node source) {
  exists(DataFlow::ExprNode e, None n |
    source = e and
    e.asExpr() = n
  )
  or
  exists(DataFlow::ExprNode e |
    source = e and
    e.asExpr().toString().regexpMatch(".*\\\\(.*\\\\)")
  )
  or
  exists(Parameter p |
    source = DataFlow::parameterNode(p)
  )
}

predicate isSink(DataFlow::Node sink) {
  exists(Call c, Attribute attr, Expr recv, DataFlow::ExprNode recvNode |
    c.getFunc() = attr and
    attr.getName() = "$METHOD_NAME" and
    recv = attr.getObject() and
    recvNode.asExpr() = recv and
    sink = recvNode and
    c.getLocation().getStartLine() = $LINE and
    recvNode.getEnclosingCallable().getQualifiedName() = "$CALLABLE"
  )
}

}
module NPDFlow = DataFlow::Global<NPDConfig>;
import NPDFlow::PathGraph

from NPDFlow::PathNode source, NPDFlow::PathNode sink
where NPDFlow::flowPath(source, sink)
select sink.getNode(), source, sink,
  "Possible nullability-relevant value reaches this dereference sink."    
"""
    # 替换变量到模板中
    template = template.replace("$METHOD_NAME", str(method_name))
    template = template.replace("$LINE", str(line_number))
    template = template.replace("$CALLABLE", str(callable_name))
    
    return template
