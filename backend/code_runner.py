import ast
import math
import operator


class CodeRunError(Exception):
    pass


CHALLENGES = {
    "sum_even_numbers": {
        "function": "sum_even_numbers",
        "cases": [
            {"input": [], "expected": 0},
            {"input": [1, 2, 3, 4], "expected": 6},
            {"input": [-3, -2, 7, 10], "expected": 8},
            {"input": [0, 0, 1], "expected": 0},
            {"input": [12], "expected": 12},
        ],
    },
    "is_palindrome": {
        "function": "is_palindrome",
        "cases": [
            {"input": "", "expected": True},
            {"input": "level", "expected": True},
            {"input": "python", "expected": False},
            {"input": "abba", "expected": True},
            {"input": "ExamGuard", "expected": False},
        ],
    },
}

_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_COMPARE_OPERATORS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda left, right: left in right,
    ast.NotIn: lambda left, right: left not in right,
}
_SAFE_FUNCTIONS = {
    "abs": abs,
    "all": all,
    "any": any,
    "len": len,
    "max": max,
    "min": min,
    "sorted": sorted,
    "sum": sum,
}
_MAX_STEPS = 10000
_MAX_COLLECTION_SIZE = 10000
_MAX_RANGE_SIZE = 1000


def _safe_range(*args):
    if not 1 <= len(args) <= 3 or any(type(value) is not int for value in args):
        raise CodeRunError("range() requires one to three integer arguments.")
    result = range(*args)
    if len(result) > _MAX_RANGE_SIZE:
        raise CodeRunError("A loop may not run more than 1000 iterations.")
    return result


class _ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class _BreakSignal(Exception):
    pass


class _ContinueSignal(Exception):
    pass


class _Interpreter:
    def __init__(self, function, argument_name, argument_value):
        self.function = function
        self.argument_name = argument_name
        self.locals = {argument_name: argument_value}
        self.steps = 0

    def tick(self):
        self.steps += 1
        if self.steps > _MAX_STEPS:
            raise CodeRunError("Code exceeded the execution limit.")

    def run(self):
        try:
            self.execute_block(self.function.body)
        except _ReturnSignal as result:
            return self.validate_result(result.value)
        raise CodeRunError("The function must return a value.")

    def execute_block(self, statements):
        for statement in statements:
            self.tick()
            if isinstance(statement, ast.Return):
                value = self.evaluate(statement.value) if statement.value else None
                raise _ReturnSignal(value)
            if isinstance(statement, ast.Assign):
                if len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name):
                    raise CodeRunError("Only simple variable assignments are supported.")
                self.locals[statement.targets[0].id] = self.evaluate(statement.value)
                continue
            if isinstance(statement, ast.AugAssign):
                if not isinstance(statement.target, ast.Name):
                    raise CodeRunError("Only simple variable updates are supported.")
                name = statement.target.id
                if name not in self.locals:
                    raise CodeRunError(f"Unknown variable: {name}")
                self.locals[name] = self.apply_binary(
                    statement.op,
                    self.locals[name],
                    self.evaluate(statement.value),
                )
                continue
            if isinstance(statement, ast.If):
                branch = statement.body if self.evaluate(statement.test) else statement.orelse
                self.execute_block(branch)
                continue
            if isinstance(statement, ast.For):
                if not isinstance(statement.target, ast.Name):
                    raise CodeRunError("Loop variables must be simple names.")
                values = self.evaluate(statement.iter)
                if not isinstance(values, (list, tuple, str, range)):
                    raise CodeRunError("Loops can only iterate over lists, tuples, strings, or range().")
                if len(values) > _MAX_RANGE_SIZE:
                    raise CodeRunError("A loop may not run more than 1000 iterations.")
                for value in values:
                    self.tick()
                    self.locals[statement.target.id] = value
                    try:
                        self.execute_block(statement.body)
                    except _ContinueSignal:
                        continue
                    except _BreakSignal:
                        break
                else:
                    self.execute_block(statement.orelse)
                continue
            if isinstance(statement, ast.Expr):
                self.evaluate(statement.value)
                continue
            if isinstance(statement, ast.Break):
                raise _BreakSignal()
            if isinstance(statement, ast.Continue):
                raise _ContinueSignal()
            if isinstance(statement, ast.Pass):
                continue
            raise CodeRunError(
                f"Unsupported statement: {type(statement).__name__}."
            )

    def evaluate(self, node):
        self.tick()
        if isinstance(node, ast.Constant):
            return self.validate_value(node.value)
        if isinstance(node, ast.Name):
            if node.id in self.locals:
                return self.locals[node.id]
            if node.id == "range":
                return _safe_range
            if node.id in _SAFE_FUNCTIONS:
                return _SAFE_FUNCTIONS[node.id]
            raise CodeRunError(f"Unknown name: {node.id}")
        if isinstance(node, ast.List):
            return self.validate_value([self.evaluate(item) for item in node.elts])
        if isinstance(node, ast.Tuple):
            return self.validate_value(tuple(self.evaluate(item) for item in node.elts))
        if isinstance(node, ast.ListComp):
            if not node.generators or any(generator.is_async for generator in node.generators):
                raise CodeRunError("Only synchronous list comprehensions are supported.")
            values = []

            def evaluate_generator(index):
                if index == len(node.generators):
                    if len(values) >= _MAX_COLLECTION_SIZE:
                        raise CodeRunError("Comprehension result is too large.")
                    values.append(self.evaluate(node.elt))
                    return

                generator = node.generators[index]
                if not isinstance(generator.target, ast.Name):
                    raise CodeRunError("Comprehension targets must be simple names.")
                iterable = self.evaluate(generator.iter)
                if not isinstance(iterable, (list, tuple, str, range)):
                    raise CodeRunError("Comprehensions can only iterate over lists, tuples, strings, or range().")
                if len(iterable) > _MAX_RANGE_SIZE:
                    raise CodeRunError("A comprehension may not iterate over more than 1000 items.")

                name = generator.target.id
                had_previous_value = name in self.locals
                previous_value = self.locals.get(name)
                try:
                    for value in iterable:
                        self.tick()
                        self.locals[name] = value
                        if all(self.evaluate(condition) for condition in generator.ifs):
                            evaluate_generator(index + 1)
                finally:
                    if had_previous_value:
                        self.locals[name] = previous_value
                    else:
                        self.locals.pop(name, None)

            evaluate_generator(0)
            return self.validate_value(values)
        if isinstance(node, ast.BinOp):
            return self.apply_binary(
                node.op,
                self.evaluate(node.left),
                self.evaluate(node.right),
            )
        if isinstance(node, ast.UnaryOp):
            value = self.evaluate(node.operand)
            if isinstance(node.op, ast.Not):
                return not value
            if isinstance(node.op, ast.USub):
                return self.validate_value(-value)
            if isinstance(node.op, ast.UAdd):
                return self.validate_value(+value)
            raise CodeRunError("Unsupported unary operator.")
        if isinstance(node, ast.BoolOp):
            value = self.evaluate(node.values[0])
            for item in node.values[1:]:
                if isinstance(node.op, ast.And) and not value:
                    return value
                if isinstance(node.op, ast.Or) and value:
                    return value
                value = self.evaluate(item)
            return value
        if isinstance(node, ast.Compare):
            left = self.evaluate(node.left)
            for comparison, comparator in zip(node.ops, node.comparators):
                right = self.evaluate(comparator)
                operation = _COMPARE_OPERATORS.get(type(comparison))
                if operation is None:
                    raise CodeRunError("Unsupported comparison operator.")
                if not operation(left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.IfExp):
            branch = node.body if self.evaluate(node.test) else node.orelse
            return self.evaluate(branch)
        if isinstance(node, ast.Subscript):
            value = self.evaluate(node.value)
            if not isinstance(value, (list, tuple, str)):
                raise CodeRunError("Indexing is only supported for lists, tuples, and strings.")
            if isinstance(node.slice, ast.Slice):
                lower = self.evaluate(node.slice.lower) if node.slice.lower else None
                upper = self.evaluate(node.slice.upper) if node.slice.upper else None
                step = self.evaluate(node.slice.step) if node.slice.step else None
                return self.validate_value(value[slice(lower, upper, step)])
            return self.validate_value(value[self.evaluate(node.slice)])
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.keywords:
                raise CodeRunError("Only direct calls to approved built-in functions are supported.")
            function = self.evaluate(node.func)
            if function not in (*_SAFE_FUNCTIONS.values(), _safe_range):
                raise CodeRunError("This function call is not allowed.")
            arguments = [self.evaluate(argument) for argument in node.args]
            if function is sorted and arguments and len(arguments[0]) > _MAX_RANGE_SIZE:
                raise CodeRunError("sorted() input may not exceed 1000 items.")
            return self.validate_value(function(*arguments))
        raise CodeRunError(f"Unsupported expression: {type(node).__name__}.")

    def apply_binary(self, operation_node, left, right):
        operation = _BINARY_OPERATORS.get(type(operation_node))
        if operation is None:
            raise CodeRunError("Unsupported arithmetic operator.")
        if isinstance(operation_node, ast.Pow):
            if type(right) not in (int, float) or abs(right) > 1000:
                raise CodeRunError("Exponents must be between -1000 and 1000.")
        if isinstance(operation_node, ast.Mult):
            if isinstance(left, (str, list, tuple)) and type(right) is int:
                if len(left) * max(0, right) > _MAX_COLLECTION_SIZE:
                    raise CodeRunError("Result is too large.")
            if isinstance(right, (str, list, tuple)) and type(left) is int:
                if len(right) * max(0, left) > _MAX_COLLECTION_SIZE:
                    raise CodeRunError("Result is too large.")
        try:
            return self.validate_value(operation(left, right))
        except (ArithmeticError, TypeError, ValueError, OverflowError) as error:
            raise CodeRunError("Invalid arithmetic operation.") from error

    @staticmethod
    def validate_value(value):
        if value is None or type(value) in (bool, int, float, str):
            if type(value) is int and value.bit_length() > 4096:
                raise CodeRunError("Integer result is too large.")
            if type(value) is float and not math.isfinite(value):
                raise CodeRunError("Non-finite numbers are not supported.")
            if type(value) is str and len(value) > _MAX_COLLECTION_SIZE:
                raise CodeRunError("String result is too large.")
            return value
        if type(value) in (list, tuple):
            if len(value) > _MAX_COLLECTION_SIZE:
                raise CodeRunError("Collection result is too large.")
            return value
        if isinstance(value, range):
            return value
        if callable(value):
            return value
        raise CodeRunError("This value type is not supported.")

    @classmethod
    def validate_result(cls, value):
        if type(value) in (list, tuple):
            if len(value) > _MAX_COLLECTION_SIZE:
                raise CodeRunError("Collection result is too large.")
            converted = [cls.validate_result(item) for item in value]
            return converted if type(value) is list else tuple(converted)
        if callable(value) or isinstance(value, range):
            raise CodeRunError("Functions and ranges cannot be returned.")
        return cls.validate_value(value)


def _parse_function(source, expected_name):
    if len(source) > 8000:
        raise CodeRunError("Code may not exceed 8000 characters.")
    try:
        module = ast.parse(source, mode="exec")
    except SyntaxError as error:
        raise CodeRunError(f"Syntax error on line {error.lineno or 1}.") from error
    except RecursionError as error:
        raise CodeRunError("Code is nested too deeply.") from error
    if len(list(ast.walk(module))) > 1000:
        raise CodeRunError("Code is too large.")
    if len(module.body) != 1 or not isinstance(module.body[0], ast.FunctionDef):
        raise CodeRunError("Submit one function definition and no other top-level code.")
    function = module.body[0]
    if (
        function.name != expected_name
        or function.decorator_list
        or function.args.defaults
        or function.args.kw_defaults
        or function.args.vararg
        or function.args.kwarg
        or function.args.kwonlyargs
        or len(function.args.args) != 1
    ):
        raise CodeRunError(
            f"Define {expected_name}(value) with exactly one parameter, no decorators, and no defaults."
        )
    return function, function.args.args[0].arg


def run_challenge(challenge_id, source):
    challenge = CHALLENGES.get(challenge_id)
    if challenge is None:
        raise ValueError("Unknown coding question.")

    try:
        function, argument_name = _parse_function(source, challenge["function"])
    except CodeRunError as error:
        cases = [
            {
                "input": case["input"],
                "expected": case["expected"],
                "actual": f"Code error: {error}",
                "passed": False,
            }
            for case in challenge["cases"]
        ]
    else:
        cases = []
        for case in challenge["cases"]:
            try:
                actual = _Interpreter(
                    function,
                    argument_name,
                    case["input"],
                ).run()
                passed = type(actual) is type(case["expected"]) and actual == case["expected"]
                display_actual = actual
            except (
                CodeRunError,
                ArithmeticError,
                IndexError,
                KeyError,
                RecursionError,
                TypeError,
                ValueError,
            ) as error:
                passed = False
                display_actual = f"Error: {error}"
            cases.append(
                {
                    "input": case["input"],
                    "expected": case["expected"],
                    "actual": display_actual,
                    "passed": passed,
                }
            )

    passed_count = sum(case["passed"] for case in cases)
    return {
        "challenge_id": challenge_id,
        "passed_count": passed_count,
        "total_count": len(cases),
        "all_passed": passed_count == len(cases),
        "test_cases": cases,
    }
