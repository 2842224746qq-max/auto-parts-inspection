# Python 正则表达式实战：字符串切分、匹配与列表提取详解

## 一、代码功能概述

这段代码主要实现一个功能：
从多个字符串中提取符合指定格式的内容，并将所有提取结果合并到一个列表中。

具体来说，代码定义了两种匹配规则：

1. 字母数字混合规则：字符串必须包含至少一个英文字母和一个数字，只允许出现英文字母、数字和连字符 `-`，长度为 2～8 位。
2. 纯数字规则：字符串必须完全由数字组成，长度为 4～7 位。

程序会先使用 `split()` 将字符串切分成多个部分，再逐个进行正则匹配。匹配成功的内容会被提取出来，最终统一保存到 `ylist` 列表中。

这段代码涉及的核心知识点：

- Python 正则表达式模块 `re`
- `re.compile()` 正则表达式预编译
- `split()` 字符串切分
- 正则表达式前瞻断言
- `match()` 正则匹配
- `append()` 和 `extend()` 列表操作
- 函数定义、调用与返回值
- 双层 for 循环

## 二、完整代码

```python
import re


def process_string(input_string):
    aa = []
    # 用空格切分字符串
    parts = input_string.split()
    # 正则表达式1：包含数字和字母
    pattern_alphanumeric = re.compile(
        r'(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z\d-]{2,8}$'
    )
    # 正则表达式2：4～7个纯数字
    pattern_digits = re.compile(
        r'^\d{4,7}$'
    )
    # 遍历每个切分后的部分
    for part in parts:
        # 检查是否包含数字和字母，或者是否为纯数字
        if (
                pattern_alphanumeric.match(part)
                or pattern_digits.match(part)
        ):
            aa.append(part)
    return aa


a = 'Aceite p04476'
b = 'sdighsg'
c = 's4967xl'
d = 'v0-4985'
e = 'shfsf v0-4985'
```

运行结果： `['p04476', 's4967xl', 'v0-4985', 'v0-4985', '45825']`

## 三、整体执行流程

在分析具体代码之前，先理解程序整体的执行过程。

```mermaid
flowchart TD
    A["定义 process_string()"] --> B[接收一个字符串参数]
    B --> C[创建空列表 aa]
    C --> D["split() 切分字符串"]
    D --> E[得到切分后的 parts]
    E --> F[遍历 parts 列表]
    F --> G[获取当前 part]
    G --> H[正则表达式匹配]
    H --> I{匹配成功?}
    I -->|是| J["aa.append()"]
    I -->|否| K[跳过]
    J & K --> L[return aa]
    L --> M[主程序接收返回结果]
    M --> N["ylist.extend()"]
    N --> O[合并所有提取结果]
    O --> P["print()"]
```

这里需要注意，程序实际上存在两层循环：

- 外层循环：遍历 `llist`，依次处理每个原始字符串。
- 内层循环：遍历 `parts`，依次检查当前字符串切分出来的每个部分。

## 四、逐行分析 process_string() 函数

### 4.1 导入正则表达式模块

```python
import re
```

`re` 是 Python 内置的正则表达式模块。

正则表达式（Regular Expression）是一种用于匹配、查找、提取和替换字符串内容的工具。

例如：

```python
import re

text = '我的手机号是13812345678'
result = re.findall(r'\d+', text)
print(result)
```

输出： `['13812345678']`

这里：

- `re.findall()`：查找字符串中所有符合条件的内容。
- `\d+`：匹配一个或多个连续数字。

正则表达式在爬虫、数据清洗、日志分析和文本提取中都非常常见。

### 4.2 定义函数

```python
def process_string(input_string):
```

定义一个名为 `process_string` 的函数。

参数：

- `input_string`：需要处理的原始字符串。

例如：

```python
process_string('Aceite p04476')
```

调用函数时，`input_string` 接收到：`input_string = 'Aceite p04476'`

函数的任务是从这个字符串中提取符合指定规则的内容。

### 4.3 创建空列表

```python
aa = []
```

创建一个空列表 `aa`，用于保存当前字符串中匹配成功的内容。

例如：
`input_string = 'Aceite p04476'`

经过后续处理，可能得到： `aa = ['p04476']`

这里要注意：
`aa` 是函数内部的局部变量。
每次调用 `process_string()`，都会重新创建一个新的 `aa`。

例如：

```python
ma1 = process_string('Aceite p04476')
ma2 = process_string('s4967xl')
```

两个函数调用分别拥有自己的局部列表。

### 4.4 使用 split() 切分字符串

```python
parts = input_string.split()
```

`split()` 是字符串对象的内置方法，用于切分字符串。

默认情况下，`split()` 按照连续的空白字符切分，包括：

- 普通空格。
- 制表符 `\t`。
- 换行符 `\n`。

例如：

```python
input_string = 'Aceite p04476'
parts = input_string.split()
print(parts)
```

输出： `['Aceite', 'p04476']`

再看一个例子：

```python
input_string = 'Aceite    p04476   abc123'
parts = input_string.split()
print(parts)
```

输出： `['Aceite', 'p04476', 'abc123']`

可以看到，即使字符串中有多个连续空格，也不会产生额外的空字符串。

因此： `parts = input_string.split()`

就是将一个较长的字符串拆分成多个独立的字符串片段，方便后续逐个匹配。

## 五、正则表达式1：字母数字混合匹配

代码：

```python
pattern_alphanumeric = re.compile(
    r'(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z\d-]{2,8}$')
```

这是整个程序中最值得理解的部分。

先将正则表达式拆分：
`(?=.*[a-zA-Z])`
`(?=.*\d)`
`[a-zA-Z\d-]{2,8}`
`$`

它们分别承担不同的任务。

### 5.1 re.compile() 的作用

```python
pattern_alphanumeric = re.compile(...)
```

`re.compile()` 的作用是将正则表达式字符串编译成一个正则表达式对象。

例如：

```python
import re

pattern = re.compile(r'\d+')
result = pattern.match('12345')
print(result)
```

这里：

- `r'\d+'` 是正则表达式字符串。
- `re.compile()` 将它编译成正则表达式对象。
- `pattern` 保存这个对象。
- `pattern.match()` 使用这个对象进行匹配。

这样做的好处是，如果需要多次使用同一个正则表达式，可以先编译，再重复使用。

### 5.2 r'' 的作用

```python
r'(?=.*[a-zA-Z])'
```

这里的 `r` 表示原始字符串（Raw String）。

普通字符串： `'\d'`
原始字符串： `r'\d'`

正则表达式中经常需要使用反斜杠 `\`。
使用 `r''` 可以减少字符串转义带来的干扰，让正则表达式更容易阅读。

### 5.3 (?=.*[a-zA-Z])：正向前瞻

`(?=.*[a-zA-Z])`

这是一个正向前瞻断言（Positive Lookahead）。

它的作用是：
要求当前位置后面的字符串中，至少存在一个英文字母。

逐个解释：

|符号|含义|
| ---- | ---- |
|`(?=...)`|正向前瞻，检查后面是否满足条件|
|`.`|匹配任意字符，默认不包括换行符|
|`*`|前面的内容出现零次或多次|
|`[a-zA-Z]`|匹配一个英文字母|

其中： `.*[a-zA-Z]`

表示任意数量的字符后面，至少出现一个英文字母。

例如：
`p04476` 包含字母 p，满足条件。
`123456` 不包含英文字母，不满足条件。

这里有一个关键点：
前瞻断言只负责检查条件，不会消耗字符串中的字符。
也就是说，它只检查，不会真正把匹配到的内容取出来。

### 5.4 (?=.*\d)：要求至少包含一个数字

`(?=.*\d)`

同样是正向前瞻。

其中：

|符号|含义|
| ---- | ---- |
|`\d`|匹配一个数字|
|`.*`|匹配任意数量的字符|
|`(?=...)`|正向前瞻|

它的作用是：
要求字符串中至少包含一个数字。

例如：
`p04476` 包含数字，满足条件。
`abcdef` 没有数字，不满足条件。

因此，前面两个前瞻组合起来：
`(?=.*[a-zA-Z])(?=.*\d)`

表示：

- 必须至少包含一个英文字母。
- 必须至少包含一个数字。

两个条件必须同时满足。

### 5.5 [a-zA-Z\d-]：限定允许出现的字符

`[a-zA-Z\d-]`

方括号 `[]` 表示字符集合。
它表示匹配其中任意一个字符。

这里允许的字符包括：

|字符|含义|
| ---- | ---- |
|`a-z`|小写英文字母|
|`A-Z`|大写英文字母|
|`\d`|数字|
|`-`|连字符|

例如： `p04476` `s4967xl` `v0-4985`

这些字符串中的字符都属于允许范围。

但是： `p04476@` `p04476_`

包含不允许的字符，因此无法匹配。

### 5.6 {2,8}：限制字符串长度

`{2,8}`

表示前面的字符集合至少出现 2 次，最多出现 8 次。

例如：

|字符串|长度|是否满足|
| ---- | ---- | ---- |
|`a1`|2|是|
|`p04476`|6|是|
|`v0-4985`|7|是|
|`a1234567`|8|是|
|`a`|1|否|
|`a12345678`|9|否|

### 5.7 $：匹配字符串结尾

`$`

表示匹配字符串的结尾位置。

它与前面的内容组合起来： `[a-zA-Z\d-]{2,8}$`

表示：
从当前位置开始，匹配 2～8 个指定字符，并且一直匹配到字符串结尾。

### 5.8 整个正则表达式的含义

将所有部分组合起来：
`(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z\d-]{2,8}$`

可以理解为：
字符串长度为 2～8 位，只允许包含英文字母、数字和连字符，并且至少包含一个字母和一个数字。

匹配示例：

|字符串|是否匹配|原因|
| ---- | ---- | ---- |
|`p04476`|是|有字母、有数字|
|`s4967xl`|是|有字母、有数字|
|`v0-4985`|是|有字母、有数字、有连字符|
|`abcdef`|否|没有数字|
|`123456`|否|没有字母|
|`a1`|是|长度及字符符合要求|
|`a12345678`|否|长度超过 8 位|
|`a1@`|否|包含不允许的字符|

## 六、正则表达式2：纯数字匹配

代码：

```python
pattern_digits = re.compile(
    r'^\d{4,7}$')
```

这个正则表达式相对简单。

拆开来看：=

|符号|含义|
| ---- | ---- |
|`^`|匹配字符串开头|
|`\d`|匹配一个数字|
|`{4,7}`|数字出现 4～7 次|
|`$`|匹配字符串结尾|

组合起来： `^\d{4,7}$`

表示：
整个字符串必须由 4～7 个数字组成，不能包含其他字符。

例如：

|字符串|是否匹配|原因|
| ---- | ---- | ---- |
|`1234`|是|4 位数字|
|`45825`|是|5 位数字|
|`1234567`|是|7 位数字|
|`123`|否|只有 3 位|
|`12345678`|否|有 8 位|
|`12a45`|否|包含字母|

这里需要注意：
正则表达式1和正则表达式2的要求不同。

- 正则表达式1：字母和数字混合，允许连字符，长度 2～8 位。
- 正则表达式2：只能是纯数字，长度 4～7 位。

## 七、遍历和匹配

### 7.1 遍历切分后的字符串

```python
for part in parts:
```

`for` 循环依次取出 `parts` 中的每一个元素。

例如： `parts = ['Aceite', 'p04476']`

执行过程：
第一次循环： `part = 'Aceite'`
第二次循环： `part = 'p04476'`

每次循环都会对当前的 `part` 进行正则匹配。

### 7.2 match() 方法

```python
if (
        pattern_alphanumeric.match(part)
        or pattern_digits.match(part)):
```

这里使用了两个正则表达式对象的 `match()` 方法。

`match()` 的作用是从字符串开头开始尝试匹配。

这里的 `or` 是 Python 的逻辑或运算符。
意思是：
只要两个条件中有一个成立，就执行下面的代码。

等价于： `if 条件1 or 条件2:`

也就是： `if 字母数字混合匹配成功 or 纯数字匹配成功:`

需要注意，`match()` 和 `search()` 不一样：

|方法|作用|
| ---- | ---- |
|`match()`|从字符串开头开始匹配|
|`search()`|在字符串任意位置寻找匹配内容|
|`fullmatch()`|要求整个字符串完全匹配|

由于当前两个正则表达式都包含了结尾锚点 `$`，第二个还使用了开头锚点 `^`，所以这里的 `match()` 最终都要求整个字符串符合相应格式。

### 7.3 append() 添加匹配结果

```python
aa.append(part)
```

如果当前字符串符合其中一个正则表达式，就将它添加到列表 `aa` 中。

例如：

```python
aa = []
part = 'p04476'
aa.append(part)
print(aa)
```

输出： `['p04476']`

`append()` 的作用是：
将一个元素作为整体添加到列表末尾。

### 7.4 return 返回结果

```python
return aa
```

函数执行结束后，将当前处理结果返回给调用者。

例如：

```python
ma = process_string('Aceite p04476')
print(ma)
```

输出： `['p04476']`

这里的 `ma` 接收的是函数返回的列表。

## 八、主程序逐行解析

### 8.1 定义测试字符串

```python
a = 'Aceite p04476'
b = 'sdighsg'
c = 's4967xl'
d = 'v0-4985'
e = 'shfsf v0-4985'
f = '123'
g = '1234568956'
h = '45825'
```

这里定义了 8 个字符串变量。

这些字符串分别用于测试不同情况：

- 包含符合要求的内容。
- 只包含字母。
- 字母数字混合。
- 包含连字符。
- 一个字符串中包含多个片段。
- 纯数字但长度不足。
- 纯数字但长度过长。
- 符合要求的纯数字。

### 8.2 创建结果列表

```python
ylist = []
```

创建一个空列表。

这个列表用于保存所有字符串处理后的最终结果。

注意它和函数中的 `aa` 不一样：

|变量|作用域|用途|
| ---- | ---- | ---- |
|`aa`|函数内部|保存当前字符串的匹配结果|
|`ylist`|函数外部|保存所有字符串的匹配结果|

### 8.3 将字符串放入列表

```python
llist = [a, b, c, d, e, f, g, h]
```

将前面定义的 8 个字符串放入一个列表中。

此时：

```python
llist = [
    'Aceite p04476',
    'sdighsg',
    's4967xl',
    'v0-4985',
    'shfsf v0-4985',
    '123',
    '1234568956',
    '45825']
```

### 8.4 外层循环

```python
for i in llist:
```

遍历 `llist` 中的每一个字符串。

每次循环，将当前字符串赋值给 `i`。

例如：
第一次循环： `i = 'Aceite p04476'`
第二次循环： `i = 'sdighsg'`
第三次循环： `i = 's4967xl'`

依次执行，直到所有元素遍历结束。

### 8.5 调用函数

```python
ma = process_string(i)
```

将当前字符串 `i` 传递给 `process_string()` 函数。

函数执行后返回一个列表，再将这个列表赋值给 `ma`。

例如：

```python
i = 'Aceite p04476'
ma = process_string(i)
```

执行结果： `ma = ['p04476']`

如果没有符合要求的内容：

```python
i = 'sdighsg'
ma = process_string(i)
```

那么： `ma = []`

### 8.6 extend() 合并列表

```python
ylist.extend(ma)
```

这是另一个非常重要的知识点。

`extend()` 用于将一个可迭代对象中的元素逐个添加到列表末尾。

例如：

```python
ylist = ['p04476']
ma = ['s4967xl']
ylist.extend(ma)
print(ylist)
```

输出： `['p04476', 's4967xl']`

这里要特别区分 `append()` 和 `extend()`。

`append()`：

```python
ylist = []
ma = ['p04476', 's4967xl']
ylist.append(ma)
print(ylist)
```

输出： `[['p04476', 's4967xl']]`

因为 `append()` 将整个列表作为一个元素添加进去。

`extend()`：

```python
ylist = []
ma = ['p04476', 's4967xl']
ylist.extend(ma)
print(ylist)
```

输出： `['p04476', 's4967xl']`

因为 `extend()` 将列表中的元素逐个添加进去。

所以，在你的代码中： `ylist.extend(ma)`

是正确的，因为你希望所有提取结果都放在同一个一维列表中。

## 九、完整执行过程分析

下面把 8 个字符串逐个分析。

| 原始字符串           | split() 切分结果           | 最终匹配结果    |
|-----------------|------------------------|-----------|
| `Aceite p04476` | `['Aceite', 'p04476']` | `p04476`  |
| `sdighsg`       | `['sdighsg']`          | 无         |
| `s4967xl`       | `['s4967xl']`          | `s4967xl` |
| `v0-4985`       | `['v0-4985']`          | `v0-4985` |
| `shfsf v0-4985` | `['shfsf', 'v0-4985']` | `v0-4985` |
| `123`           | `['123']`              | 无         |
| `1234568956`    | `['1234568956']`       | 无         |
| `45825`         | `['45825']`            | `45825`   |

注意几个容易混淆的地方：

1. `Aceite` 虽然包含字母，但不包含数字，因此不匹配。
2. `sdighsg` 只有字母，因此不匹配。
3. `123` 虽然是纯数字，但不足 4 位，因此不匹配。
4. `1234568956` 虽然是纯数字，但超过 7 位，因此不匹配。
5. `45825` 是 5 位纯数字，因此匹配。

最终结果：

```python
[
    'p04476',
    's4967xl',
    'v0-4985',
    'v0-4985',
    '45825'
]
```

## 十、代码优化

原代码逻辑没有问题，但有一些可以优化的地方。

### 10.1 将正则表达式移到函数外部

原代码：

```python
def process_string(input_string):
    aa = []
    parts = input_string.split()
    pattern_alphanumeric = re.compile(
        r'(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z\d-]{2,8}$'
    )
    pattern_digits = re.compile(
        r'^\d{4,7}$'
    )
    for part in parts:
        if (
                pattern_alphanumeric.match(part)
                or pattern_digits.match(part)
        ):
            aa.append(part)
    return aa
```

每次调用函数时，都会执行两次 `re.compile()`。
但正则表达式本身没有变化，因此可以将它们放在函数外部。

优化后：

```python
import re

pattern_alphanumeric = re.compile(
    r'(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z\d-]{2,8}$')
pattern_digits = re.compile(
    r'^\d{4,7}$')


def process_string(input_string):
    aa = []
    parts = input_string.split()
    for part in parts:
        if (
                pattern_alphanumeric.match(part)
                or pattern_digits.match(part)
        ):
            aa.append(part)
    return aa
```

这样正则表达式只需要编译一次，后续函数调用直接使用已经编译好的对象。

### 10.2 使用 fullmatch() 让代码更直观

因为这里要求整个字符串都符合规则，所以可以使用 `fullmatch()`。

优化后的代码：

```python
import re

pattern_alphanumeric = re.compile(
    r'(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z\d-]{2,8}')
pattern_digits = re.compile(r'\d{4,7}')


def process_string(input_string):
    aa = []
    parts = input_string.split()
    for part in parts:
        if (
                pattern_alphanumeric.fullmatch(part)
                or pattern_digits.fullmatch(part)
        ):
            aa.append(part)
    return aa
```

`fullmatch()` 本身就要求整个字符串匹配，因此不再需要使用 `^` 和 `$`。
这种写法更直观，也更容易理解。

### 10.3 完整优化版本

```python
import re

# 编译正则表达式
pattern_alphanumeric = re.compile(
    r'(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z\d-]{2,8}')
pattern_digits = re.compile(r'\d{4,7}')


def process_string(input_string):
    result = []
    # 按空白字符切分
    parts = input_string.split()
    # 遍历切分结果
    for part in parts:
        # 字母数字混合，或者4～7位纯数字
        if (
                pattern_alphanumeric.fullmatch(part)
                or pattern_digits.fullmatch(part)
        ):
            result.append(part)
    return result


llist = [
    'Aceite p04476',
    'sdighsg',
    's4967xl',
    'v0-4985',
    'shfsf v0-4985',
    '123',
]
```

输出不变：

```python
[
    'p04476',
    's4967xl',
    'v0-4985',
    'v0-4985',
    '45825'
]
```

## 十一、核心知识点总结

| 知识点   | 代码             | 作用             |
|-------|----------------|----------------|
| 正则模块  | `import re`    | 导入正则表达式模块      |
| 正则编译  | `re.compile()` | 编译正则表达式        |
| 原始字符串 | `r''`          | 减少反斜杠转义干扰      |
| 字符串切分 | `split()`      | 按空白字符切分字符串     |
| 正向前瞻  | `(?=...)`      | 检查后续是否满足条件     |
| 字符集合  | `[a-zA-Z\d-]`  | 限制允许出现的字符      |
| 数字匹配  | `\d`           | 匹配数字           |
| 长度限制  | `{2,8}`        | 限制匹配长度         |
| 字符串开头 | `^`            | 匹配字符串开头        |
| 字符串结尾 | `$`            | 匹配字符串结尾        |
| 正则匹配  | `match()`      | 从字符串开头匹配       |
| 完整匹配  | `fullmatch()`  | 要求整个字符串匹配      |
| 列表添加  | `append()`     | 添加一个元素         |
| 列表扩展  | `extend()`     | 将可迭代对象中的元素逐个添加 |
| 函数返回  | `return`       | 返回处理结果         |

## 十二、课后练习

建议在理解原代码后，尝试下面三个练习。

练习1：修改字母数字混合规则
现在要求：

- 必须包含至少一个字母。
- 必须包含至少一个数字。
- 允许出现下划线 `_`。
- 长度限制为 4～12 位。

提示： `r'(?=.*[a-zA-Z])(?=.*\d)[a-zA-Z\d_-]{4,12}'`

练习2：修改纯数字规则
现在要求纯数字长度为 3～10 位，应该如何修改：
`pattern_digits = re.compile(...)`

练习3：统计匹配数量
在最终结果中，统计一共提取到了多少个符合要求的字符串。

提示： `len(ylist)`

## 十三、总结

这段程序最核心的逻辑并不是正则表达式本身，而是一个常见的数据处理流程：

字符串切分
↓
遍历字符串片段
↓
正则表达式匹配
↓
提取符合条件的内容
↓
保存到局部列表
↓
合并到最终列表

其中最值得掌握的是以下三个部分：

1. 正则表达式：能够根据业务需求编写匹配规则。
2. 函数封装：将重复的数据处理逻辑封装成函数，提高代码复用性。
3. 列表操作：理解 `append()` 和 `extend()` 的区别，能够正确合并提取结果。

这些知识在 Python 爬虫、文本清洗、数据预处理以及日志信息提取等场景中都非常常见。掌握这套流程后，就可以将其迁移到很多实际的数据处理任务中。