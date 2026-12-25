# 用 Java 核对年报原件

[English](java-audit.md) · [运行示例](getting-started.zh-CN.md) · [本地归档](local-archive.zh-CN.md)

这个工具离线核对磁盘上的文件和巨潮登记表里的 SHA-256 指纹是否一致。第一次练习直接跑测试就行，测试会自己生成临时文件，不用下载年报。

## 在仓库根目录运行

准备 JDK 21 和 Maven 3.9。第一次构建会下载依赖。打包后只需 Java 21 就能运行。

```sh
mvn -B -ntp -f src/java/pom.xml clean verify
java -jar src/java/target/filing-audit.jar --help
```

核对[开发集的 100 份年报](../artifacts/studies/filings.csv)时，把 `PDF_ROOT` 设为存放 `1212667588.pdf` 等原件的目录，把 `RESULTS` 设为 Git 仓库外单独的空目录。

```sh
java -jar src/java/target/filing-audit.jar artifacts/studies/filings.csv "$PDF_ROOT" > "$RESULTS/audit.csv"
```

只在 Linux 区分大小写的可信目录运行，核对期间不要改动文件或替换目录。工具拒绝根目录下的符号链接，只读清单列出的文件，不会下载、修复或删除文件。盲审集继续单独存放。

## 怎么看结果

每行列出股票代码、财年、公告编号、核对状态和能读到的实际指纹。退出码 0 表示全部相符。退出码 1 表示有文件缺失、内容不符（`mismatch`）、路径不安全或无法读取。退出码 2 表示输入有误或运行失败，此时不要使用部分输出。

终端会对核对通过的文件分别统计不同指纹数和公司年度数。同一家公司同一年的两个版本，可能有两个指纹。指纹相符不能证明每一页都能读，也无法说明历史披露时间或样本代表性。

## 换一批文件试试

准备带表头的 UTF-8 CSV。保留六位股票代码 `code`、四位财年 `year`、巨潮静态站点 finalpage 下以数字公告编号和 .PDF 或 .pdf 结尾的 `url`，以及小写的 `sha256`。其他列中只有 `path` 会被读取。没有这一列时，用公告编号加 .pdf 找文件。有这一列时，每行都要填相对路径，用 / 分隔。每段只能用英文字母、数字、下划线、连字符和点，首尾不能是点。公告编号和文件路径各自不能重复。

先看 [Registry.java](../src/java/src/main/java/filings/Registry.java) 怎么用 record 表示一条记录，怎么检查 CSV。再看 [Audit.java](../src/java/src/main/java/filings/Audit.java) 怎么分块计算指纹、用集合去重。最后试着修改 [AuditTest.java](../src/java/src/test/java/filings/AuditTest.java) 重复文件测试中的第二份文件，先猜哪些计数会变，再跑测试。
