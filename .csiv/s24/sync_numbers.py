from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
files = [
    'docs/s24-ourairports-second-dataset-report.md',
    'docs/value-ledger.json',
    '.csiv/s24/执行报告.md',
    '.csiv/s24/update_ledger.py',
    '.csiv/s24/update_state.py',
    'docs/design-development-process-overview.md',
]
repls = [
    ('0.991763 ms', '0.929264 ms'),
    ('10.510834 ms', '9.622770 ms'),
    ('insert 1.115135 + finalize 9.395699', 'insert 0.908227 + finalize 8.714543'),
    ('4.072628 ms', '4.001182 ms'),
    ('insert 0.751146 + finalize 3.321482', 'insert 1.056895 + finalize 2.944287'),
    ('build_speedup=2.580848042', 'build_speedup=2.404981828'),
    ('radius_speedup=12.32588348', 'radius_speedup=24.49877412'),
    ('bbox_speedup=16.17453064', 'bbox_speedup=14.46715777'),
    ('0.064526/0.0814145/0.06492', '0.1149115/0.0824845/0.065445'),
    ('0.005235/0.0050335/0.0078605', '0.0046905/0.0057015/0.0071795'),
    ('0.0078455/0.007443/0.0098445', '0.005031/0.0065705/0.0162445'),
    ('Flat build 0.923861 ms', 'Flat build 0.922676 ms'),
    ('RStarTree build 9.667618 ms', 'RStarTree build 8.643916 ms'),
    ('Bulk build 3.571667 ms', 'Bulk build 3.222127 ms'),
    ('metric_build_speedup=2.706752337', 'metric_build_speedup=2.682673898'),
    ('metric_radius_speedup=22.6431631', 'metric_radius_speedup=15.02262757'),
    ('metric_bbox_speedup=12.00565135', 'metric_bbox_speedup=15.67381664'),
    ('0.103083/0.082851/0.067407', '0.065063/0.0759945/0.065343'),
    ('0.0045525/0.006901/0.0088485', '0.004331/0.0048485/0.0072935'),
    ('0.007/0.0067695/0.008715', '0.00511/0.0052015/0.0084775'),
    ('Flat build 0.922676 ms、RStarTree 9.667618 ms、Bulk 3.571667 ms', 'Flat build 0.922676 ms、RStarTree 8.643916 ms、Bulk 3.222127 ms'),
    ('build_ms=959.108321', 'build_ms=894.584122'),
    ('build 959.108321 ms', 'build 894.584122 ms'),
    ('(0.560812 + finalize 958.547509)', '(0.478314 + finalize 894.105808)'),
    ('（insert 0.560812 + finalize 958.547509）', '（insert 0.478314 + finalize 894.105808）'),
    ('insert 0.560812 + finalize 958.547509', 'insert 0.478314 + finalize 894.105808'),
    ('0.287026/0.255936/0.21815 ms', '0.3062595/0.2799145/0.241286 ms'),
    ('0.287026/0.255936/0.21815', '0.3062595/0.2799145/0.241286'),
    ('PostGIS 平面构建约 0.96 s、查询 P50 约 0.22–0.29 ms', 'PostGIS 平面构建约 0.89 s、查询 P50 约 0.24–0.31 ms'),
    ('PostGIS 平面构建约 0.96 s（主要耗时在 `COPY`/GiST 构建 finalize）、查询 P50 约 0.22–0.29 ms，慢于进程内 Flat/RStarTree 约 0.26–0.29 ms/0.005 ms',
     'PostGIS 平面构建约 0.89 s（主要耗时在 `COPY`/GiST 构建 finalize）、查询 P50 约 0.24–0.31 ms，慢于进程内 Flat/RStarTree 约 0.06–0.11 ms/0.004–0.007 ms'),
    ('PostGIS 平面构建约 0.96 s、查询 P50 约 0.22–0.29 ms，慢于进程内 Flat/RStarTree',
     'PostGIS 平面构建约 0.89 s、查询 P50 约 0.24–0.31 ms，慢于进程内 Flat/RStarTree'),
    ('约 0.96 s（主要耗时在 `COPY`/GiST 构建 finalize）、查询 P50 约 0.22–0.29 ms，慢于进程内 Flat/RStarTree 约 0.26–0.29 ms/0.005 ms',
     '约 0.89 s（主要耗时在 `COPY`/GiST 构建 finalize）、查询 P50 约 0.24–0.31 ms，慢于进程内 Flat/RStarTree 约 0.06–0.11 ms/0.004–0.007 ms'),
    ('约 0.96 s、查询 P50 约 0.22–0.29 ms', '约 0.89 s、查询 P50 约 0.24–0.31 ms'),
    ('0.560812', '0.478314'),
    ('958.547509', '894.105808'),
    ('959.108321', '894.584122'),
    ('0.287026', '0.3062595'),
    ('0.255936', '0.2799145'),
    ('0.21815', '0.241286'),
    ('0.991763', '0.929264'),
    ('10.510834', '9.622770'),
    ('4.072628', '4.001182'),
    ('0.923861', '0.922676'),
    ('9.667618', '8.643916'),
    ('3.571667', '3.222127'),
]
for f in files:
    p = ROOT / f
    t = p.read_text(encoding='utf-8')
    orig = t
    for a, b in repls:
        t = t.replace(a, b)
    if t != orig:
        p.write_text(t, encoding='utf-8')
        print('updated', f)
    else:
        print('unchanged', f)