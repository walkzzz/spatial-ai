import subprocess
import sys
from pathlib import Path

root = Path('/mnt/d/forWorkbuddy/spatial-ai')
cli = root / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
items = [
    {
        'phase': 'SPECIFY',
        'decision': 'S22 将 S20 的持久化业务表/显式事务契约（IPostGISPersistentIndex）直接扩展到 PostGISGeography 与 PostGISGeographySpheroid，新增两个显式枚举/工厂而不是设计新接口。',
        'alternatives': 'A：新增独立 geography 持久化接口；弃因：复制事务/表名白名单语义并让调用方多一套类型；B：只在 S18 临时表上增加事务开关；弃因：无法跨实例恢复且不满足业务表持久化目标。',
        'evidence': 'docs/s22-postgis-geography-persistent-txn-report.md 与 .csiv/s22/验证矩阵.md VM-2201/VM-2202；build/s22-postgis/tests/spatialai_tests 165/165',
        'revisit_if': '若需要 geography 与平面持久化共享同一事务或跨表原子迁移，应重新评估统一会话级事务接口。',
    },
    {
        'phase': 'PLAN',
        'decision': '普通持久表采用单表双几何列：geom geometry(Point,4326) + geog geography(Point,4326)，分别建 GiST <table>_geom / <table>_geog；默认表 spatialai_geo_persistent_points，表名白名单同 S20。',
        'alternatives': 'A：球面/椭球各建一张表或只存 geography 列；弃因：球面 use_spheroid=false 与椭球 true 的 GiST 索引访问路径不同，单表双索引能覆盖两模式并保持行数/事务一致。',
        'evidence': 'modules/gis/src/spatial_index_backends.cpp schema/索引创建分支；postgis_geography_persistent_survives_reopen / postgis_geography_spheroid_persistent_roundtrip 用例 PASS',
        'revisit_if': '若单表写入放大或索引维护成为瓶颈，应评估按模式分表并保留同名重开语义。',
    },
    {
        'phase': 'GREEN',
        'decision': '显式事务状态机沿用 S20：begin 记录 tx_saved_size_；事务内 build() 仅 COPY 刷待写并维护临时/持久索引但不 COMMIT；commit 先 flush_pending() 再 COMMIT，失败回滚并恢复快照；rollback 清 pending、恢复 size，临时表重置 index_ready_。',
        'alternatives': 'A：每次 build 自动提交仅靠 SQL 事务包装；弃因：无法让 clear()/插入在同一显式事务内回滚，且状态与 S20 不对称；B：用保存点嵌套事务；弃因：超出预登记的扁平显式事务契约。',
        'evidence': '.csiv/s22/evidence/s22-postgis-tests.log 165 test(s), 0 failure(s)，含 postgis_geography_persistent_transactions',
        'revisit_if': '若需要嵌套事务或跨表事务，应引入保存点/会话级事务设计并补用例。',
    },
    {
        'phase': 'VERIFY',
        'decision': 'S22 公开 GeoNames cities1000 基准预登记 parity/重开行数/可用性判据，不设速度阈值；100 查询（80 城市 + 20 均匀）对照同模式临时后端。',
        'alternatives': 'A：以相对临时后端加速比做硬阈值；弃因：本机 TCP+WAL 下持久化构建天然慢且 CI 抖动会制造假红；B：只测行数不测查询 parity；弃因：不能证明查询结果一致。',
        'evidence': '.csiv/s22/evidence/geo-persist-public.log：reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok；zero-geo-persist-public.log 同上',
        'revisit_if': '若后续把基准迁到固定性能机器并登记可复现基线，可再评估是否引入速度阈值。',
    },
    {
        'phase': 'RETRO',
        'decision': 'doc_audit 对“154 项”旧全量 token 的检查改为负向先行正则排除“零依赖[构建] 154 项”，并保留对非零依赖上下文 154 项及 159 项/零依赖 148 等旧 token 的拒绝。',
        'alternatives': 'A：直接从 stale 列表删除 154 项且不加替代检查；弃因：会放过双后端 154 项这类旧全量残留；B：把零依赖计数改词避免 154 项字面量；弃因：文档语义正确，不应为检查器让路。',
        'evidence': '.csiv/s22/evidence/doc-audit.log DOC AUDIT OK；.csiv/s22/evidence/verify-summary.txt 全 0',
        'revisit_if': '若测试计数再次变化，应同步更新正/负向 token 规则并为新旧边界补检查器自测。',
    },
]
for item in items:
    args = [sys.executable, str(cli), str(root), '--add', '--task-id', 'S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN',
            '--phase', item['phase'], '--decision', item['decision'], '--alternatives', item['alternatives'],
            '--evidence', item['evidence'], '--revisit-if', item['revisit_if']]
    r = subprocess.run(args, cwd=root, text=True, capture_output=True)
    print(item['phase'], r.returncode, r.stdout.strip(), r.stderr.strip())