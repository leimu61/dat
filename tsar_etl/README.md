# Tsar 四表：ER / 时间戳解析 / 小时汇总

数据：4 张以 TSV 存储的 `.dat` 表（Tsar 监控采集）。

| 文件 | 角色 | 关键字段 |
|------|------|---------|
| `host_detail.dat` | 主机维度表 | `hostid`(PK) |
| `mod_detail.dat`  | 指标字典表 | `mod`(PK) |
| `disk_tsar.dat`   | 磁盘时序(事实) | `ts, hostid(FK), mod(FK), value` |
| `pref_tsar.dat`   | 性能时序(事实) | `ts, hostid(FK), mod(FK), value` |

## 关联关系（ER）

```
host_detail 1 ──< disk_tsar   (hostid)
host_detail 1 ──< pref_tsar   (hostid)
mod_detail  1 ──< disk_tsar   (mod / type / tag)
mod_detail  1 ──< pref_tsar   (mod / type / tag)
```

两张事实表通过 `hostid` 挂到主机维度，通过 `mod`(+`type`/`tag`) 挂到指标字典。
`ts` 为毫秒级大整数时间戳。

---

## 三件事的三种实现方案

> 统一用 **Python + Pandas**，同一套模块化代码里用「策略模式」把三种方案都落地了，
> 运行时通过命令行参数切换；表关系与字段外置为 `config/schema.py`（配置驱动）。

### 方案 A：分层模块化 ETL 管道（默认 / 推荐）
职责单一、可测试、可替换任一层。
```
io/readers     读取 .dat（编码回退 utf-8→gbk→gb18030）
model/tables   4 张表的领域模型
tasks/er_*     任务1：ER 图
tasks/timestamp 任务2：时间戳解析
tasks/hourly   任务3：小时聚合
pipeline       编排
cli            入口
```
**适用**：长期维护、团队协作、要扩展新表/新指标。

### 方案 B：策略模式（Strategy）可插拔
每个子任务定义统一接口，提供多种实现，运行时选型：
- ER：`mermaid` / `graphviz` / `dbml`
- 时间戳：`stdlib` / `pandas` / `zone`(时区感知)
- 聚合：`resample` / `groupby` / `pure`(纯 Python)
```bash
python -m tsar_etl.cli --er mermaid --ts zone --agg groupby
python -m tsar_etl.cli --er graphviz --ts stdlib --agg resample
python -m tsar_etl.cli --er dbml    --ts pandas  --agg pure
```
**适用**：需要输出多种格式、对性能/依赖有不同约束的场景。

### 方案 C：配置驱动（Config-driven）
表结构、关联、聚合维度全部写在 `config/schema.py`。引擎只写一次，
新增表或指标**零代码改动**——典型的「元数据即代码」。
**适用**：表结构经常变化、想用 UI/配置生成管线的中台场景。

---

## 运行

```bash
pip install -r tsar_etl/requirements.txt
python -m tsar_etl.cli                      # 默认：mermaid + zone + groupby
python -m tsar_etl.cli --out results        # 结果落盘（ER 文本 + 各表 CSV）
```

输出：
1. **ER 关系图**（mermaid/graphviz/dbml 任选，可直接贴 GitHub 或 dbdiagram.io）
2. **时间戳解析**：`ts` → `dt`(datetime) / `ymd` / `hhmm` / `hour_bucket`
3. **按小时汇总**：每个 (hostid, mod, 小时) 的 `avg` / `max` / `samples`(分钟级采样数)

### 调整聚合维度
```bash
python -m tsar_etl.cli --group-keys hostid mod type
```
默认按 `hostid + mod` 聚合；去掉 `--group-keys` 某项即可只看全局小时指标。
