已统一为一级章节使用 `一、二、三……`，二级章节使用 `1. 2. 3.`，三级章节使用 `（1）（2）（3）`。同时调整了标题，使其更符合技术学习笔记的结构，删除重复的“第几部分”表述。

# Python 带参数装饰器详解：每调用 N 次执行指定函数

## 一、代码功能与运行结果

### 1. 代码功能

这段代码实现的功能是：

**每当某个函数被调用指定次数的整数倍时，就自动执行另一个指定函数。**

例如：

- `aa()` 每执行一次，计数器加 1。
- 每调用 3 次 `aa()`，就额外执行一次 `bb()`。
- `aa()` 本身的功能不受影响。

### 2. 完整代码

```
def execute_after_n_calls(n, w2set):
    def decorator(func):
        def wrapper(*args, **kwargs):
            wrapper.count += 1
            result = func(*args, **kwargs)
            if wrapper.count % n == 0:
                w2set()
            return result

        wrapper.count = 0
        return wrapper

    return decorator


# 定义被触发的函数
def bb():
    print('b')


# 使用带参数的装饰器
@execute_after_n_calls(3, bb)
def aa():
    print('a')


# 调用 aa() 6 次
aa()
aa()
aa()
aa()
aa()
aa()
```

### 3. 运行结果

```
a
a
a
b
a
a
a
b
```

### 4. 执行次数分析

| 调用次数 | wrapper.count | 执行 aa() | 是否执行 bb() |
|------|---------------|---------|-----------|
| 第1次  | 1             | a       | 否         |
| 第2次  | 2             | a       | 否         |
| 第3次  | 3             | a       | 是         |
| 第4次  | 4             | a       | 否         |
| 第5次  | 5             | a       | 否         |
| 第6次  | 6             | a       | 是         |

核心判断条件：

```
if wrapper.count % n == 0:
    w2set()
```

这里的 `%` 是取模运算符。

例如：

```
3 % 3 == 0
6 % 3 == 0
9 % 3 == 0
```

因此，每调用 3 次，就会执行一次 `bb()`。

---

## 二、高阶函数与函数对象

### 1. 函数对象与函数调用的区别

注意：代码中传入的是 `bb`，而不是 `bb()`。

```
bb    # 函数对象：传递函数本身
bb()  # 函数调用：立即执行函数
```

两者的区别：

- `bb` 表示函数对象，可以作为参数传递。
- `bb()` 表示执行函数，得到函数的返回值。

例如：

```
def hello():
    print("Hello")


def test(func):
    func()


test(hello)
```

输出：

```
Hello
```

这里 `hello` 被当作参数传递给 `test`，然后在 `test` 内部执行。

### 2. 高阶函数（Higher-Order Function）

高阶函数指的是满足以下任意条件的函数：

1. 接收函数作为参数。
2. 将函数作为返回值。

例如：

```
def hello():
    print("Hello")


def test(func):
    return func


new_func = test(hello)
new_func()
```

在原始代码中：

- `execute_after_n_calls` 返回 `decorator`。
- `decorator` 接收原函数 `func`。
- `decorator` 返回包装函数 `wrapper`。

因此，这段代码涉及高阶函数的使用。

---

## 三、嵌套函数与装饰器基本原理

### 1. 嵌套函数 decorator

```
def decorator(func):
```

这里定义了一个内部函数，它接收一个参数 `func`。

那么 `func` 是谁？

当使用：

```
@execute_after_n_calls(3, bb)
def aa():
    print('a')
```

Python 实际上会执行：

```
aa = execute_after_n_calls(3, bb)(aa)
```

可以拆分为两步：

第一步：

```
decorator = execute_after_n_calls(3, bb)
```

此时，`decorator` 是一个函数。

第二步：

```
aa = decorator(aa)
```

这时候，原来的 `aa` 函数就作为参数传入 `decorator`。

因此：

```
func = 原来的 aa 函数
```

### 2. 装饰器的本质

**装饰器本质上就是一个接收函数并返回新函数的函数。**

通过包装原函数，可以在不修改原函数代码的情况下，为原函数增加额外功能。

例如：

- 统计函数执行次数。
- 记录日志。
- 检查用户权限。
- 限制函数调用频率。

---

## 四、包装函数 wrapper 的工作原理

这是整段代码最核心的部分：

```
def wrapper(*args, **kwargs):
    wrapper.count += 1
    result = func(*args, **kwargs)

    if wrapper.count % n == 0:
        w2set()

    return result
```

### 1. \*args 和 \*\*kwargs

```
def wrapper(*args, **kwargs):
```

它们的作用是接收任意数量的位置参数和关键字参数。

例如：

```
def aa(name, age):
    print(name, age)
```

使用位置参数调用：

```
aa("张三", 20)
```

包装函数接收参数时：

```
args = ("张三", 20)
kwargs = {}
```

使用关键字参数调用：

```
aa(name="张三", age=20)
```

那么：

```
args = ()
kwargs = {
    "name": "张三",
    "age": 20
}
```

为什么要这样写？

因为装饰器应该尽量不限制原函数的参数形式。

无论原函数有几个参数，都可以通过：

```
func(*args, **kwargs)
```

将参数原样传递给原函数。

两个重要知识点：

- `*args`：接收不定数量的位置参数。
- `**kwargs`：接收不定数量的关键字参数。

### 2. 使用函数属性实现计数

```
wrapper.count += 1
```

这是计数器，用来记录 `wrapper` 被调用的次数。

为什么可以直接给函数添加 `count` 属性？

因为 Python 中函数也是对象，函数对象允许动态添加属性。

例如：

```
def test():
    print("Hello")


test.count = 0

test.count += 1

print(test.count)
```

输出：

```
1
```

所以：

```
wrapper.count = 0
```

就是给 `wrapper` 这个函数对象添加一个名为 `count` 的属性，并初始化为 0。

每次调用：

```
wrapper.count += 1
```

计数器就增加 1。

注意：`wrapper.count` 并不是局部变量，而是函数对象的属性。

### 3. 执行原始函数并保存返回值

```
result = func(*args, **kwargs)
```

这句话的作用是执行原始函数。

例如：

```
def aa():
    print('a')
```

这里的 `func` 就是原始的 `aa`。

所以：

```
func(*args, **kwargs)
```

实际上就是执行原始的 `aa()`。

为什么需要：

```
result = ...
```

因为原始函数可能有返回值。

例如：

```
def aa():
    return 100
```

那么：

```
result = func()
```

就会让 `result` 等于 100。

最后：

```
return result
```

将原函数的返回值继续返回出去。

这样装饰器就不会破坏原函数的返回值功能。

### 4. 使用取模运算判断触发条件

```
if wrapper.count % n == 0:
    w2set()
```

这是整个程序的触发条件。

假设：

```
n = 3
```

每次调用之后：

| count | count % 3 | 是否执行 bb |
|-------|-----------|---------|
| 1     | 1         | 否       |
| 2     | 2         | 否       |
| 3     | 0         | 是       |
| 4     | 1         | 否       |
| 5     | 2         | 否       |
| 6     | 0         | 是       |

当余数为 0 时，就执行：

```
w2set()
```

而前面传入的是：

```
bb
```

因此：

```
w2set()
```

相当于：

```
bb()
```

注意：这里没有传入参数，所以 `w2set` 对应的函数必须能够无参数调用，否则会报错。

---

## 五、闭包（Closure）

这是这段代码中非常重要的一个知识点。

### 1. 闭包的概念

观察代码：

```
def execute_after_n_calls(n, w2set):

    def decorator(func):

        def wrapper(*args, **kwargs):
            wrapper.count += 1
            result = func(*args, **kwargs)

            if wrapper.count % n == 0:
                w2set()

            return result

        wrapper.count = 0
        return wrapper

    return decorator
```

你会发现：

`wrapper` 内部使用了三个外部变量：

```
func
n
w2set
```

但是它们并没有在 `wrapper` 内部定义，而是来自外层函数作用域。

**闭包：内部函数引用了外部函数作用域中的变量，并且外部函数执行结束后，内部函数仍然可以访问这些变量。**

### 2. 闭包示例

```
def outer():
    name = "Python"

    def inner():
        print(name)

    return inner


f = outer()

f()
```

输出：

```
Python
```

执行过程：

1. 调用 `outer()`。
2. 创建变量 `name`。
3. 创建内部函数 `inner()`。
4. 返回 `inner` 函数。
5. `outer()` 执行结束。
6. 调用 `f()`，仍然可以访问 `name`。

这就是闭包。

### 3. 原代码中的闭包变量

```
@execute_after_n_calls(3, bb)
def aa():
    print('a')
```

执行装饰器后，`wrapper` 仍然可以访问：

```
n = 3
w2set = bb
func = 原始 aa
```

即使外层函数已经执行完毕，这些变量仍然可以被内部函数使用。

### 4. 闭包结构示意

```
execute_after_n_calls(n, w2set)
│
│ 外层作用域
│ n = 3
│ w2set = bb
│
└── decorator(func)
    │
    │ 中间作用域
    │ func = 原始 aa
    │
    └── wrapper(*args, **kwargs)
        │
        ├── 访问 n
        ├── 访问 w2set
        ├── 访问 func
        └── 维护 wrapper.count
```

内部函数通过闭包保留对外层作用域变量的访问能力。

---

## 六、带参数的装饰器

### 1. @ 装饰器语法

代码中使用：

```
@execute_after_n_calls(3, bb)
def aa():
    print('a')
```

这实际上是 Python 的语法糖。

等价于：

```
def aa():
    print('a')


decorator = execute_after_n_calls(3, bb)

aa = decorator(aa)
```

还可以进一步理解为：

```
def aa():
    print('a')


aa = execute_after_n_calls(3, bb)(aa)
```

### 2. 为什么需要三层函数？

因为你的装饰器需要接收两个参数：

```
n
w2set
```

因此它属于：

**带参数的装饰器（Decorator with Arguments）。**

两种装饰器的区别：

| 装饰器类型 | 写法               |
|-------|------------------|
| 不带参数  | `@decorator`     |
| 带参数   | `@decorator(参数)` |

### 3. 带参数装饰器的标准结构

带参数的装饰器通常有三层函数：

```
def 装饰器(装饰器参数):

    def decorator(原函数):

        def wrapper(*args, **kwargs):
            # 装饰逻辑
            return 原函数(*args, **kwargs)

        return wrapper

    return decorator
```

三层函数分别负责：

| 函数层级 | 主要作用         |
|------|--------------|
| 第一层  | 接收装饰器参数      |
| 第二层  | 接收被装饰的原函数    |
| 第三层  | 包装原函数，增加额外功能 |

你的代码正是这种标准结构。

---

## 七、装饰器的完整执行流程

按照实际执行顺序梳理：

1. **定义 bb()**

   创建函数对象 `bb`，暂时不执行。
2. **执行 execute_after_n_calls(3, bb)**

   将 `3` 和 `bb` 保存在闭包环境中，返回 `decorator`。
3. **执行 decorator(aa)**

   将原始 `aa` 作为 `func` 传入，创建 `wrapper`。
4. **初始化计数器**

   执行 `wrapper.count = 0`。
5. **返回 wrapper**

   原来的 `aa` 名称现在指向 `wrapper`。
6. **调用 aa()**

   实际调用的是 `wrapper()`。
7. **执行原始 aa()**

   输出 `a`。
8. **判断计数器**

   每当计数器是 3 的整数倍，就执行 `bb()`，输出 `b`。

### 特别注意

装饰器是在函数定义阶段执行一次，而 `wrapper` 是在每次调用 `aa()` 时执行。

---

## 八、Python 知识点总结

| 知识点        | 重要程度  | 在代码中的体现                         |
|------------|-------|---------------------------------|
| 函数对象       | ★★★★★ | `bb`、`aa`                       |
| 高阶函数       | ★★★★★ | 函数作为参数和返回值                      |
| 嵌套函数       | ★★★★★ | `decorator`、`wrapper`           |
| 闭包         | ★★★★★ | 内部函数访问外部变量                      |
| 装饰器        | ★★★★★ | `@execute_after_n_calls(3, bb)` |
| 带参数装饰器     | ★★★★★ | `n`、`w2set`                     |
| `*args`    | ★★★★☆ | 接收任意位置参数                        |
| `**kwargs` | ★★★★☆ | 接收任意关键字参数                       |
| 函数属性       | ★★★★☆ | `wrapper.count`                 |
| 取模运算       | ★★★☆☆ | `% n == 0`                      |
| 函数返回值      | ★★★☆☆ | `result`                        |

---

## 九、代码优化与注意事项

### 1. 使用 functools.wraps 保留原函数信息

因为装饰后的函数名称和文档信息会发生变化。

可以使用 `functools.wraps` 解决：

```
from functools import wraps


def execute_after_n_calls(n, w2set):

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):
            wrapper.count += 1

            result = func(*args, **kwargs)

            if wrapper.count % n == 0:
                w2set()

            return result

        wrapper.count = 0
        return wrapper

    return decorator
```

`@wraps(func)` 会保留原函数的名称、文档字符串等元信息。

### 2. 原函数报错时，计数器也会增加

因为计数器在原函数执行之前：

```
wrapper.count += 1
result = func(*args, **kwargs)
```

如果原函数发生异常，计数器已经加 1，但后面的触发判断不会执行。

这不一定是错误，只是需要明确计数规则。

如果希望只有原函数成功执行后才计数，可以改成：

```
def wrapper(*args, **kwargs):
    result = func(*args, **kwargs)

    wrapper.count += 1

    if wrapper.count % n == 0:
        w2set()

    return result
```

### 3. 其他注意事项

- `n` 应当是大于 0 的整数，否则可能出现除零错误或不符合预期的行为。
- `w2set` 必须是可调用对象。
- 当前计数器属于对应的包装函数，不同被装饰函数之间的计数互不影响。
- 当前实现不是线程安全的，多线程同时调用时可能出现计数竞争。

---

## 十、动手练习

### 1. 问题一：修改触发次数

如果把装饰器改成：

```
@execute_after_n_calls(2, bb)
```

调用 `aa()` 6 次，会输出多少个 `a` 和多少个 `b`？

A. 6个a，2个b

B. 6个a，3个b

C. 3个a，3个b

**答案：B**

解释：每2次调用触发一次 `bb()`，因此6次调用会触发3次 `bb()`。

### 2. 问题二：理解函数对象

下面这段代码中，为什么传入 `hello` 而不是 `hello()`？

```
def hello():
    print("Hello")


def test(func):
    func()


test(hello)
```

A. 因为 hello 是函数对象，hello() 会立即执行

B. 因为 Python 不允许传递函数返回值

C. 因为 hello() 是语法错误

**答案：A**

解释：`hello` 表示函数对象，`hello()` 表示执行函数。这里需要把函数交给 `test`，让 `test` 决定何时执行。

### 3. 问题三：理解函数属性

如果删除：

```
wrapper.count = 0
```

会发生什么？

A. 程序仍然正常运行

B. 第一次调用 `wrapper.count += 1` 就会报 AttributeError

C. 计数器自动从0开始

**答案：B**

解释：函数对象不会自动生成 `count` 属性，必须先初始化才能进行加法运算。

---

## 十一、学习建议与实际应用

结合 Python、LangChain 和 Agent 开发，尤其值得理解的是：

1. **闭包**：理解内部函数如何访问外部函数的变量。
2. **高阶函数**：理解函数为什么可以作为参数和返回值。
3. **带参数装饰器**：理解三层函数的结构和执行顺序。
4. **函数包装**：理解 `*args`、`**kwargs` 如何传递原函数参数。
5. **函数属性**：理解如何使用函数对象保存状态。

这些知识在实际开发中经常出现，例如：

- 工具调用包装
- 执行次数统计
- 日志记录
- 权限检查
- 重试机制
- API 调用次数限制

掌握这段代码，有助于理解 Python 装饰器的底层机制，也有助于后续阅读 LangChain 等框架中的源码。

统一所有章节与小节编号规范标题层级与标题表述