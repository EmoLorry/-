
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
    e.asExpr().toString().regexpMatch(".*\\(.*\\)")
  )
  or
  exists(Parameter p |
    source = DataFlow::parameterNode(p)
  )
}

predicate isSink(DataFlow::Node sink) {
  exists(Call c, Attribute attr, Expr recv, DataFlow::ExprNode recvNode |
    c.getFunc() = attr and
    attr.getName() = "test1_foo" and
    recv = attr.getObject() and
    recvNode.asExpr() = recv and
    sink = recvNode and
    c.getLocation().getStartLine() = 22 and
    recvNode.getEnclosingCallable().getQualifiedName() = "test1_main"
  )
}
}
module NPDFlow = DataFlow::Global<NPDConfig>;
import NPDFlow::PathGraph

from NPDFlow::PathNode source, NPDFlow::PathNode sink
where NPDFlow::flowPath(source, sink)
select sink.getNode(), source, sink,
  "Possible nullability-relevant value reaches this dereference sink."    
