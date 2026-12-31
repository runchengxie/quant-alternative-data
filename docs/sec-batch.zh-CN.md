# 按清单下载 SEC 财务数据

[English](sec-batch.md) · [申报索引](filings.zh-CN.md) · [SEC 接口](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) · [访问规范](https://www.sec.gov/about/developer-resources)

在 Linux 上用 `sec-batch` 下载一批获准使用的 CompanyFacts 数据。每个 JSON 文件包含一个主体多次申报的财务数字。统计可用年报时还要核对原始申报编号、报告期和申报日。此命令不下载 10-K 全文，不重启其他来源，也不创建定时任务。

## 启动一批

先确认目标硬盘已经挂载。把 `BATCH` 设为该盘已有的任务专用目录，使用仓库外的真实绝对路径，限制目录权限。`PLAN` 指向已复核的文本清单，每行一个十位 CIK，保留前导零。清单允许 1 至 200 个不同主体。在下载进程的私有环境中用 `SEC_IDENTITY` 提供姓名和联系邮箱。同一网络还有其他程序访问 SEC 时要协调频率，写入锁只管当前目录。

~~~sh
umask 077
set -o pipefail
python3 -B -m src.quant_alternative_data sec-batch \
  --plan "$PLAN" --archive "$BATCH" |
  python3 -B -m src.quant_alternative_data sec-watch --desktop
~~~

程序把清单顺序固定在 `batch.txt`。每次只向 SEC 的 CompanyFacts 接口请求一家，开始下一家前至少等 3.1 秒。断网、短传或 HTTP 500、502、503、504 时，算上首次最多尝试三次。两次重试前至少等 5 秒、10 秒。服务器要求更长时按 Retry-After 等待。超过 120 秒或无法识别时停止。遇到 403、429、重定向、内容不符或证书错误立即停。单份上限 64 MiB，预留 100 GiB 空间。超时按单次网络等待计算。

## 收到提示后怎么处理

| 信号 | 操作 |
|---|---|
| `retry` | 等当前下载器重试，无需另开进程。 |
| `blocked`，提醒程序退出码 2 | 看 `status.json` 中的主体、已完成数、原因、可用的 HTTP 状态码和建议。先查访问条件或磁盘状态。 |
| 进度流中断，退出码 3 | 先重新连接查看状态，远端可能还在下载。 |
| `complete`，退出码 0 | 核对所需的申报记录和覆盖情况，再用数据。 |

要暂停时，在任务目录创建空文件 `STOP`。正在传输的文件可能仍会收完，下一次请求前停止。问题解决后移除自己创建的标记，在原命令的下载端加 `--resume`。若服务器指定了等待时间，必须等到期。保留 `events.jsonl` 和 `status.json`。遇拒不要切换线路重试。

提醒程序需要保持连接。需要介入时会输出终端响铃字符。加上 `--desktop` 后，会用本机的 `notify-send` 请求 Linux 桌面通知。需要图形会话和通知服务，无法调用时看终端。不会向外部账号发消息。关闭提醒程序后不会继续监控。连接卡住时，可能要等连接断开才能收到提示。

## 从另一台电脑重新连接

两台机器都要有可信的项目代码。在本机仓库运行下列命令。本地设置 `HOST`，远端登录环境要能解析 `CODE_ROOT` 和同一个任务目录的绝对路径 `BATCH`。SSH 不会自动传递本地变量。转发命令只读当前状态并检查写入锁，短暂的中间状态可能跳过。

~~~sh
set -o pipefail
ssh -o ServerAliveInterval=20 -o ServerAliveCountMax=3 "$HOST" \
  "bash -lc 'cd \"\$CODE_ROOT/quant/quant-fundamental-research\" && python3 -B -m src.quant_alternative_data sec-watch --relay \"\$BATCH\"'" |
  python3 -B -m src.quant_alternative_data sec-watch --desktop
~~~

## 检查归档

`facts/CIK##########.json` 和配套的 `.json.meta` 回执沿用 [Java 读取程序](../src/java/src/main/java/filings/us/CompanyFacts.java)的格式。回执记录原网址、UTC 收取时间、字节数和 SHA-256。收取时间只代表本次取得副本的时间。重启时先核对已有文件和回执，再取尚未完成的项目。清单变化、多出未知文件、已保存的文件丢失或只写完一半时，保留现场并检查。需要新快照时另建目录。

离线运行 `python3 -B -m unittest tests.test_sec_batch tests.test_sec_watch`。
