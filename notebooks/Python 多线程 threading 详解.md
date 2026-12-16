# Python 多线程 threading 详解

## 一、代码功能概述

这段代码主要演示 Python 中 `threading` 模块的基本用法，包括：

1. 创建并启动线程
2. 向线程传递参数
3. 使用 `join()` 等待线程执行结束
4. 多个线程同时执行耗时任务

> 核心知识点：多线程可以让程序同时执行多个任务，提高程序在 **I/O 密集型**场景下的执行效率。

## 二、导入模块

```python
import threading
import time
```

- `threading`：Python 多线程模块，用于创建、启动和管理线程
- `time`：时间模块，使用 `time.sleep()` 模拟耗时任务

## 三、第一种用法：创建并启动线程

```python
def worker():
    print("线程开始执行")
    # 模拟耗时任务
    for i in range(5):
        print(f"线程正在工作: {i}")
    print("线程执行完毕")


# 创建线程
thread = threading.Thread(target=worker)
# 启动线程
thread.start()

# 主线程继续执行
print("***主线程继续执行***")
```

### 1. 定义线程任务

```python
def worker():
    print("线程开始执行")
    for i in range(5):
        print(f"线程正在工作: {i}")
    print("线程执行完毕")
```

`worker()` 是普通函数，函数内部代码就是线程要执行的任务。

### 2. 创建线程

```python
thread = threading.Thread(target=worker)
```

`threading.Thread()` 用来创建线程对象

- `target`：指定线程执行的目标函数
- ⚠️ 注意：传入**函数对象**，不要写 `worker()`，否则函数会立刻执行，而不是交给子线程运行

### 3. 启动线程

```python
thread.start()
```

调用 `start()` 后开启新线程，在子线程中运行 `worker()`。
> `start()` 不会阻塞等待线程结束，主线程会继续往下跑。

```python
print("***主线程继续执行***")
```

主线程、子线程并发执行，因此每次运行输出顺序可能不一样。

## 四、第二种用法：向线程传递参数 + join()

```python
def worker(name):
    print(f"{name} 线程开始执行")
    for i in range(5):
        print(f"{name} 正在工作: {i}")
        time.sleep(0.5)
    print(f"{name} 线程执行完毕")


thread1 = threading.Thread(target=worker, args=("线程1",))
thread2 = threading.Thread(target=worker, args=("线程2",))

thread1.start()
thread2.start()

# thread1.join()
# thread2.join()

print("***主线程继续执行***")
```

### 1. args 参数传参

```python
thread1 = threading.Thread(target=worker, args=("线程1",))
thread2 = threading.Thread(target=worker, args=("线程2",))
```

`args` 用来传递位置参数，**必须是元组**

- 只传一个参数时，末尾逗号不能省：`args=("线程1",)`
- 写成 `args=("线程1")` 只是字符串，不是元组

等价在线程内部执行：`worker("线程1")`

### 2. time.sleep()

```python
time.sleep(0.5)
```

让**当前线程**暂停指定秒数，不会影响其他线程。
本例两个线程交替输出，直观看到并发效果。

### 3. join() 等待线程结束

```python
thread1.start()
thread2.start()
thread1.join()
thread2.join()
print("***主线程继续执行***")
```

执行流程：

1. 启动线程1
2. 启动线程2
3. 主线程阻塞，等待线程1完成
4. 主线程继续等待线程2完成
5. 全部子线程结束后，主线程才执行后续代码

| 方法        | 作用               |
|-----------|------------------|
| `start()` | 启动线程，不阻塞、不等待线程结束 |
| `join()`  | 阻塞主线程，等待指定线程执行完毕 |
| `sleep()` | 暂停**当前线程**指定时长   |

## 五、第三种用法：不同线程执行不同任务

```python
def run(t):
    time.sleep(t)
    print(f'我等了{t}秒')


t1 = threading.Thread(target=run, args=(3,))
t2 = threading.Thread(target=run, args=(6,))

t1.start()
print('开始计时')
t2.start()
```

### 执行时间线

1. 0秒：启动 `t1`，t1 开始休眠3秒
2. 紧接着：主线程打印「开始计时」，启动 `t2`，t2 开始休眠6秒
3. 第3秒左右：t1 休眠结束，打印 `我等了3秒`
4. 第6秒左右：t2 休眠结束，打印 `我等了6秒`

> 重点：两个线程的计时从**各自start的时刻**开始，不是串行等待。

## 六、核心知识点总结

### 1. 什么是多线程

多线程：一个进程内部，多个执行单元（线程）并发执行任务。
示例场景：

- 主线程：界面/主流程
- 子线程1：下载文件
- 子线程2：日志采集
- 子线程3：状态监控

### 2. 进程与线程对比

| 对比项  | 进程           | 线程          |
|------|--------------|-------------|
| 定义   | 程序运行实例       | 进程内部的最小执行单元 |
| 资源   | 拥有独立内存、资源    | 共享所属进程资源    |
| 切换开销 | 大            | 小           |
| 包含关系 | 一个进程可以包含多个线程 | 线程隶属于某一个进程  |

### 3. 适用场景与GIL说明

✅ 适合：**I/O密集型任务**
网络请求、文件读写、爬虫、等待监听等。

❌ 短板（CPython）：受 **GIL全局解释器锁** 限制，多线程无法实现CPU密集任务的真正并行。
> CPU密集型计算优先选择 `multiprocessing` 多进程。

## 七、速记清单

| API                  | 功能          |
|----------------------|-------------|
| `threading.Thread()` | 创建线程对象      |
| `target`             | 指定线程执行函数    |
| `args`               | 给目标函数传参（元组） |
| `start()`            | 启动线程        |
| `join()`             | 阻塞等待线程结束    |
| `time.sleep()`       | 暂停当前线程      |

> 重中之重：`start()` 负责开启线程；`join()` 负责等待线程跑完。

## 八、配套mermaid流程图（基础流程）

```mermaid
flowchart TD
    A[定义任务函数] --> B[Thread创建线程对象]
    B --> C["start()启动子线程"]
C --> D{是否调用join?}
D -- 是 --> E[主线程阻塞，等待子线程结束]
D -- 否 --> F[主线程和子线程并发执行]
E --> G[子线程执行完毕，主线程继续]
F --> H[各自独立运行，顺序不确定]
```