"""Host-only behavioral cross-check, independent of the NASM bytecode."""
import operator
import random

OPS = {'+': operator.add, '-': operator.sub, '*': operator.mul}


def evaluate(tree, x):
    if tree == 'x':
        return x
    if isinstance(tree, int):
        return tree
    op, left, right = tree
    out = OPS[op](evaluate(left, x), evaluate(right, x))
    if not 0 <= out <= 65535:
        raise ArithmeticError
    return out


def outcome(tree):
    previous = 0
    for x in range(51):
        try:
            y = evaluate(tree, x)
        except ArithmeticError:
            return f'REJECT arithmetic x={x}'
        if y > 100:
            why = 'ceiling'
        elif y < x:
            why = 'shortfall'
        elif y < previous:
            why = 'decrease'
        elif x == 0 and y != 0:
            why = 'idle'
        else:
            previous = y
            continue
        return f'REJECT {why} x={x} y={y}'
    return None


def source(tree):
    if not isinstance(tree, tuple):
        return str(tree)
    op, a, b = tree
    return f'({op} {source(a)} {source(b)})'


def exercise(check):
    rng = random.Random(0xA105)
    def tree(depth):
        if not depth or rng.random() < 0.3:
            return rng.choice(['x', 'x', 0, 1, 2, 3, 50, 100, 256, 65535])
        return rng.choice(list(OPS)), tree(depth-1), tree(depth-1)

    cases = [tree(3) for _ in range(192)]
    # Force some valid but nontrivial candidates as well as late overflows.
    for factor in range(32):
        cases.append(('-', ('*', 'x', factor+1), ('*', factor, 'x')))
        cases.append(('+', 'x', ('*', 0, ('+', 65535-factor, 'x'))))
    version = 1
    for expr in cases:
        line = f'(stage {source(expr)})'
        assert len(line) <= 127
        rejection = outcome(expr)
        if not rejection:
            version += 1
        check(line, rejection or f'PASS 51/51 id={version}')
        check('(quota 50)', 50)  # shadow runs must never mutate the live rule
    print(f'Oracle: {len(cases)} matches; accepted {version-1}, rejected {len(cases)-version+1}')
