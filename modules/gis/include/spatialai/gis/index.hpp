#pragma once
/// @file index.hpp
/// @brief 【中】2D 空间索引抽象与零依赖暴力实现；真实索引后端通过 ISpatialIndex 注入。
/// @brief 【EN】2D spatial-index abstraction and zero-dependency flat reference implementation.
/// @details 【中】默认构建只含暴力遍历；libspatialindex R*-tree 后端在探测到时编译，
///          提供兼容请求 `RTree`（点级 R*-tree，名称 `rtree`）与显式 L2 请求 `RStarTree`
///          （自适应分桶 + 批式收尾的 R*-tree 目录，名称 `rstar`）；PostGIS 后端在
///          `SPATIALAI_WITH_POSTGIS=ON` 且找到 libpq 时编译，提供显式 `PostGIS` 请求
///          （平面 SRID 0，名称 `postgis`）、显式 `PostGISGeography` 请求（经纬度
///          geography(Point,4326)，米制球面距离，名称 `postgis_geography`）与显式
///          `PostGISGeographySpheroid` 请求（WGS84 椭球 `use_spheroid=true` 距离，名称
///          `postgis_geography_spheroid`），连接串来自参数或环境变量
///          `SPATIALAI_POSTGIS_DSN`。自动工厂优先选择 `rtree`，显式请求未编译或连接不可用时
///          返回 nullptr。
///          【EN】The default build ships only the flat scan; a libspatialindex R*-tree backend
///          is compiled when discovered. It exposes the compatibility request `RTree` (point
///          R*-tree, name `rtree`) and the explicit L2 request `RStarTree` (adaptive buckets
///          with a batch-finalized R*-tree directory, name `rstar`). The PostGIS backends compile
///          when `SPATIALAI_WITH_POSTGIS=ON` and libpq is found, exposing the explicit `PostGIS`
///          request (planar SRID 0, name `postgis`), the explicit `PostGISGeography` request
///          (lon/lat geography(Point,4326), metre spherical distances, name `postgis_geography`)
///          and the explicit `PostGISGeographySpheroid` request (WGS84 ellipsoid
///          `use_spheroid=true` distances, name `postgis_geography_spheroid`), with connection
///          strings from the argument or `SPATIALAI_POSTGIS_DSN`. Auto prefers `rtree`; explicit
///          requests return nullptr when the backend was not compiled or cannot connect.

#include "spatialai/core/types.hpp"

#include <cstddef>
#include <memory>
#include <vector>

namespace spatialai {

/// @brief 【中】空间索引后端请求：自动选择、暴力遍历、兼容 R-tree、显式 R*-tree 或 PostGIS。
/// @brief 【EN】Requested spatial-index backend: automatic, flat scan, compatibility R-tree,
/// explicit R*-tree or PostGIS.
/// @details 【中】Auto 保持历史行为并优先 R*-tree（名称 `rtree`），未编译时回退暴力遍历；
///          Flat 始终可用且名称 `flat`；RTree 为 S3 兼容请求（点级 R*-tree，名称 `rtree`），
///          未编译时返回 nullptr；RStarTree 为 S15 显式 L2 生产后端请求（S16 起为自适应分桶 +
///          可选 `build()` 批式收尾的 `RV_RSTAR` 目录，名称 `rstar`），面向经纬度与米制等不同
///          坐标尺度，未编译时同样返回 nullptr；PostGIS 为 S17 显式 PostgreSQL/PostGIS
///          平面客户端后端请求（名称 `postgis`），连接串来自 `SPATIALAI_POSTGIS_DSN`；
///          PostGISGeography 为 S18 显式 SRID 4326 geography 测地后端请求（名称
///          `postgis_geography`，半径与 nearest 距离单位为米），未编译、缺连接串或连接/扩展
///          不可用时返回 nullptr；PostGISGeographySpheroid 为 S19 显式 WGS84 椭球
///          `use_spheroid=true` 后端请求（名称 `postgis_geography_spheroid`，半径与 nearest
///          距离单位为米），同样在不可用时返回 nullptr。
///          【EN】Auto preserves historical behavior and prefers `rtree`, falling back to flat
///          when it was not compiled. Flat is always available (name `flat`). RTree is the S3
///          compatibility request (point R*-tree, name `rtree`). RStarTree is the explicit S15
///          L2 production request (since S16 an adaptive-bucket `RV_RSTAR` directory with optional
///          `build()` batch finalization, name `rstar`) for lon/lat and metric coordinate scales;
///          both return nullptr when the optional backend was not compiled. PostGIS is the S17
///          explicit PostgreSQL/PostGIS planar client request (name `postgis`), configured through
///          `SPATIALAI_POSTGIS_DSN`; PostGISGeography is the S18 explicit SRID 4326 geography
///          geodesic request (name `postgis_geography`, radius/nearest distances in metres), and
///          PostGISGeographySpheroid is the S19 explicit WGS84 ellipsoid `use_spheroid=true`
///          request (name `postgis_geography_spheroid`, radius/nearest distances in metres), and
///          PostGISPersistent is the S20 explicit persistent business-table request with an
///          explicit transaction API (name `postgis_persistent`, default table
///          `spatialai_persistent_points`, overridable through `SPATIALAI_POSTGIS_TABLE`). They
///          return nullptr when not compiled, missing a DSN, or when the connection or PostGIS
///          extension is unavailable.
enum class SpatialIndexBackend {
  Auto,  ///< 【中】按编译期能力自动选择；【EN】pick by compile-time availability.
  Flat,  ///< 【中】零依赖暴力遍历参考实现；【EN】zero-dependency brute-force reference.
  RTree,  ///< 【中】S3 兼容点级 R-tree 请求（RV_RSTAR，名称 "rtree"）；
          ///< 【EN】S3 compatibility point R-tree request (RV_RSTAR, name "rtree").
  RStarTree,  ///< 【中】显式 L2 自适应分桶 R*-tree 后端（RV_RSTAR 目录，名称 "rstar"）；
              ///< 【EN】explicit L2 adaptive-bucket R*-tree backend (RV_RSTAR directory, name
              ///< "rstar").
  RStarTreeBulkLoad,  ///< 【中】S23 显式自适应分桶 + libspatialindex BLM_STR 批量装载 R*-tree
                      ///< 后端（RV_RSTAR 目录，名称 "rstar_bulk"）；【EN】S23 explicit
                      ///< adaptive-bucket R*-tree backend bulk-loaded with libspatialindex
                      ///< BLM_STR (RV_RSTAR directory, name "rstar_bulk").
  PostGIS,  ///< 【中】显式 PostGIS 平面客户端后端（SRID 0 临时表 + GiST，名称 "postgis"）；
            ///< 【EN】explicit PostGIS planar client backend (SRID 0 temp table + GiST, name
            ///< "postgis").
  PostGISGeography,  ///< 【中】显式 PostGIS geography 测地后端（SRID 4326，球面半径/最近邻米制，
                     ///< 名称 "postgis_geography"）；【EN】explicit PostGIS geography geodesic
                     ///< backend (SRID 4326, spherical metre radius/nearest, name
                     ///< "postgis_geography").
  PostGISGeographySpheroid,  ///< 【中】显式 PostGIS geography WGS84 椭球后端（SRID 4326，
                             ///< `use_spheroid=true` 米制半径/最近邻，名称
                             ///< "postgis_geography_spheroid"）；【EN】explicit PostGIS geography
                             ///< WGS84 ellipsoid backend (SRID 4326, `use_spheroid=true` metre
                             ///< radius/nearest, name "postgis_geography_spheroid").
  PostGISPersistent,  ///< 【中】S20 显式 PostGIS 持久化业务表后端（SRID 0 普通表 + GiST + 显式
                      ///< 事务，名称 "postgis_persistent"）；【EN】S20 explicit PostGIS persistent
                      ///< business-table backend (SRID 0 regular table + GiST + explicit
                      ///< transactions, name "postgis_persistent").
  PostGISGeographyPersistent,  ///< 【中】S22 显式 PostGIS geography 持久化业务表后端（SRID 4326
                               ///< 普通表 + GiST + 显式事务，球面距离，名称
                               ///< "postgis_geography_persistent"）；【EN】S22 explicit PostGIS
                               ///< geography persistent business-table backend (SRID 4326 regular
                               ///< table + GiST + explicit transactions, spherical metric, name
                               ///< "postgis_geography_persistent").
  PostGISGeographySpheroidPersistent,  ///< 【中】S22 显式 PostGIS geography WGS84 椭球持久化
                                       ///< 业务表后端（SRID 4326 普通表 + GiST + 显式事务，
                                       ///< `use_spheroid=true`，名称
                                       ///< "postgis_geography_spheroid_persistent"）；【EN】S22
                                       ///< explicit PostGIS geography WGS84 ellipsoid persistent
                                       ///< business-table backend (SRID 4326 regular table + GiST +
                                       ///< explicit transactions, `use_spheroid=true`, name
                                       ///< "postgis_geography_spheroid_persistent").
};

/// @brief 【中】空间索引抽象：按 id 维护 2D 点，支持半径、包围盒与最近邻查询。
/// @brief 【EN】Spatial-index contract: stores 2D points by id and answers range/NN queries.
/// @details 【中】@invariant 同一 id 可重复插入（每次插入视为独立条目）；半径与包围盒
///          边界均为闭区间（<=），结果顺序不作承诺；空索引 nearest 返回 -1 且不写 distance。
///          可替换后端：R-tree / R*-tree / PostGIS 客户端 / H3 球面索引。
/// @backend 【中】可替换真实后端：libspatialindex R-tree / R*-tree / PostGIS / H3；@see
/// docs/roadmap.md §3。
/// @thread_safety 【中】实现未承诺线程安全，调用方须自行同步并发读写。
/// @see docs/roadmap.md §3
class ISpatialIndex {
 public:
  virtual ~ISpatialIndex() = default;

  /// @brief 【中】后端名称，用于测试与诊断；【EN】Backend name for tests and diagnostics.
  /// @return 【中】"flat" / "rtree" / "rstar" / "postgis" / "postgis_geography"，自定义实现默认
  ///         "custom"。
  virtual const char* name() const { return "custom"; }

  /// @brief 【中】插入一个点条目；【EN】Insert one point entry.
  /// @param id 【中】调用方条目 id，可重复、可为负。
  /// @param position 【中】平面坐标，单位由调用方约定（通常为米）。
  virtual void insert(int id, const Vec2& position) = 0;

  /// @brief 【中】当前条目数；【EN】Number of stored entries.
  virtual std::size_t size() const = 0;

  /// @brief 【中】清空全部条目并回到初始状态；【EN】Remove all entries and reset state.
  virtual void clear() = 0;

  /// @brief 【中】批量导入收尾：允许后端构建/压缩索引；默认空操作。
  /// @brief 【EN】Finalize a batch import so a backend can build/compact its index; no-op default.
  /// @details 【中】可在批量 `insert` 后调用；实现必须在该调用被省略时仍保证查询正确（可惰性
  ///          构建），并保证重复调用幂等、`clear()` 后重新可插入。不改变本接口的查询语义。
  ///          【EN】Call after a batch of `insert`s; implementations must still answer queries
  ///          correctly when it is omitted (lazy build), and must be idempotent and reusable
  ///          after `clear()`. It does not change the query contract of this interface.
  virtual void build() {}

  /// @brief 【中】返回与 query 距离不超过 radius 的条目 id（闭区间）。
  /// @brief 【EN】Ids whose position is within `radius` of `query` (inclusive).
  /// @param query 【中】查询点。
  /// @param radius 【中】搜索半径；负值返回空结果。
  /// @return 【中】匹配的 id 列表，顺序不作承诺。
  virtual std::vector<int> within_radius(const Vec2& query, Scalar radius) const = 0;

  /// @brief 【中】返回落在轴对齐闭区间 [min, max] 内的条目 id。
  /// @brief 【EN】Ids whose position lies in the closed axis-aligned box [min, max].
  /// @param min 【中】包围盒下界；@param max 【中】包围盒上界。
  /// @return 【中】匹配的 id 列表；min 任一分量大于 max 时返回空。
  virtual std::vector<int> within_bbox(const Vec2& min, const Vec2& max) const = 0;

  /// @brief 【中】返回距 query 最近的条目 id。
  /// @brief 【EN】Id of the nearest entry, or -1 when empty.
  /// @param query 【中】查询点。
  /// @param distance 【中】非空时写入欧氏距离；空索引时保持原值不变。
  /// @return 【中】最近条目 id；空索引返回 -1；并列最近不保证确定性。
  virtual int nearest(const Vec2& query, Scalar* distance = nullptr) const = 0;
};

/// @brief 【中】S21 PostGIS 连接池配置：按规范化 DSN 分桶的进程级池参数。
/// @brief 【EN】S21 PostGIS connection-pool configuration for the process-wide per-DSN pool.
/// @details 【中】`max_connections` 是每个规范化 DSN 的最大活动+空闲连接数（默认 4）；
///          `checkout_timeout_ms` 为容量已满时等待归还的最长毫秒数（默认 3000，0 表示不等待）；
///          `idle_timeout_ms` 为空闲连接淘汰阈值（默认 60000，0 禁用）；`max_lifetime_ms`
///          为物理连接最大寿命（默认 300000，0 禁用）。配置在创建任何 PostGIS 后端前生效，
///          有活动租约时 `configure_postgis_connection_pool` 拒绝修改。
///          【EN】`max_connections` caps active+idle connections per normalized DSN (default 4);
///          `checkout_timeout_ms` bounds waiting for a returned connection (default 3000, 0 means
///          no wait); `idle_timeout_ms` evicts idle connections (default 60000, 0 disables);
///          `max_lifetime_ms` caps physical connection lifetime (default 300000, 0 disables).
struct PostGISConnectionPoolConfig {
  std::size_t max_connections = 4;
  int checkout_timeout_ms = 3000;
  int idle_timeout_ms = 60000;
  int max_lifetime_ms = 300000;
};

/// @brief 【中】S21 PostGIS 连接池快照统计；【EN】S21 PostGIS connection-pool snapshot counters.
/// @details 【中】`max_connections` 为当前配置上限；`idle`/`in_use` 为当前空闲/已租借连接数；
///          `created` 为成功新建的物理连接数，`reused` 为健康复用次数，`closed` 为池关闭的物理
///          连接数，`discarded` 为其中因失效/不健康被丢弃的次数，`timed_out` 为等待容量超时次数。
///          未编译 PostGIS 时所有字段为 0。
///          【EN】`max_connections` is the configured cap; `idle`/`in_use` are current idle and
///          leased connections; `created` counts successful physical connections, `reused`
///          healthy checkouts from idle, `closed` pool-side physical closes, `discarded` the
///          unhealthy subset, and `timed_out` capacity-wait timeouts. All fields are 0 when
///          PostGIS is not compiled.
struct PostGISConnectionPoolStats {
  std::size_t max_connections = 0;
  std::size_t idle = 0;
  std::size_t in_use = 0;
  std::size_t created = 0;
  std::size_t reused = 0;
  std::size_t closed = 0;
  std::size_t discarded = 0;
  std::size_t timed_out = 0;
};

/// @brief 【中】S20 持久化 PostGIS 索引接口：在 `ISpatialIndex` 之上暴露持久化业务表生命周期与
///        显式事务控制；【EN】S20 persistent PostGIS index interface extending `ISpatialIndex`
///        with persistent business-table lifecycle and explicit transaction control.
/// @details 【中】表为 SRID 0 普通表 `(entry_id integer, x double precision, y double precision,
///          geom geometry(Point,0))` 并建 GiST
///          索引，对象析构后数据保留，可由同名表的新实例重开复用。 `begin_transaction()` 后在事务内
///          `insert`/`build`/`clear` 参与该事务，直到 `commit_transaction()` 或
///          `rollback_transaction()`；回滚会撤销数据库行并把 `size()`
///          恢复到开始事务前的快照并清空待写入缓冲。方法失败不抛异常，以 `false` 表示。
///          【EN】The table is a regular SRID 0 table `(entry_id integer, x double precision, y
///          double precision, geom geometry(Point,0))` with a GiST index; rows survive object
///          destruction and a new instance reopening the same table name sees them. After
///          `begin_transaction()`, `insert`/`build`/`clear` participate in that transaction until
///          `commit_transaction()` or `rollback_transaction()`; rollback undoes database rows,
///          restores `size()` to the pre-transaction snapshot and clears pending rows. Failures
///          return `false` instead of throwing.
/// @thread_safety 【中】未承诺线程安全；【EN】Not thread-safe.
class IPostGISPersistentIndex : public ISpatialIndex {
 public:
  /// @brief 【中】受校验的持久化表名；【EN】Validated persistent table name.
  virtual const char* table_name() const = 0;

  /// @brief 【中】开启显式事务；【EN】Begin an explicit transaction.
  /// @return 【中】已在事务中、对象失效或 SQL BEGIN 失败时返回 false。
  virtual bool begin_transaction() = 0;

  /// @brief 【中】提交显式事务（剩余待写入行先刷入表）；【EN】Commit the explicit transaction
  ///        (staged pending rows are flushed first).
  /// @return 【中】无活动事务或提交失败（失败时安全回滚并恢复 size）返回 false。
  virtual bool commit_transaction() = 0;

  /// @brief 【中】回滚显式事务（撤销行、清空 pending、恢复 begin 前 size）；【EN】Roll back the
  ///        explicit transaction (undo rows, clear pending, restore pre-begin size).
  /// @return 【中】无活动事务或 SQL ROLLBACK 失败返回 false。
  virtual bool rollback_transaction() = 0;

  /// @brief 【中】是否处于显式事务中；【EN】Whether an explicit transaction is active.
  virtual bool in_transaction() const = 0;

  /// @brief 【中】尚未刷入数据库的缓冲行数；【EN】Number of buffered rows not yet flushed.
  virtual std::size_t pending_inserts() const = 0;

  /// @brief 【中】删除持久化表并使本对象失效；【EN】Drop the persistent table and invalidate this
  ///        object.
  /// @return 【中】事务中、对象已失效或 DROP 失败返回 false；【EN】False when in a transaction,
  ///         already invalid, or DROP fails.
  virtual bool drop_table() = 0;
};

/// @brief 【中】零依赖暴力遍历参考实现，作为回退后端与正确性基线。
/// @brief 【EN】Dependency-free brute-force reference implementation and fallback backend.
/// @details 【中】按插入顺序线性扫描，查询复杂度 O(n)；不依赖任何第三方库，
///          默认构建与所有跨后端契约测试都以它作为语义基准。
class SpatialIndex : public ISpatialIndex {
 public:
  /// @brief 【中】返回固定后端名 "flat"；【EN】Returns the fixed backend name "flat".
  const char* name() const override { return "flat"; }

  void insert(int id, const Vec2& position) override;
  std::size_t size() const override { return entries_.size(); }
  void clear() override { entries_.clear(); }

  std::vector<int> within_radius(const Vec2& query, Scalar radius) const override;
  std::vector<int> within_bbox(const Vec2& min, const Vec2& max) const override;
  int nearest(const Vec2& query, Scalar* distance = nullptr) const override;

 private:
  struct Entry {
    int id;
    Vec2 position;
  };
  std::vector<Entry> entries_;
};

/// @brief 【中】空间索引工厂：按请求返回可用后端。
/// @brief 【EN】Spatial-index factory returning an available backend for the request.
/// @param backend 【中】Auto（默认）优先 `rtree` 否则 `flat`；Flat 始终可用；RTree、
///                RStarTree、RStarTreeBulkLoad、PostGIS、PostGISGeography、PostGISGeographySpheroid
///                与 PostGISPersistent 未编译或不可用时返回 nullptr。
/// @return 【中】新索引实例；仅显式后端且未编译或不可用时为 nullptr。
/// @note 【中】调用方若传
/// RTree/RStarTree/RStarTreeBulkLoad/PostGIS/PostGISGeography/PostGISGeographySpheroid/
///       PostGISPersistent 应检查 nullptr 并回退 `SpatialIndex`（或直接用 Auto）。
std::unique_ptr<ISpatialIndex> make_spatial_index(
    SpatialIndexBackend backend = SpatialIndexBackend::Auto);

/// @brief 【中】创建显式 PostGIS 平面空间索引后端；【EN】Create an explicit PostGIS planar
/// spatial-index backend.
/// @param dsn 【中】libpq 连接串；nullptr 或空串时读取环境变量 `SPATIALAI_POSTGIS_DSN`。
/// @return 【中】成功连接且数据库已安装 PostGIS 时返回 `name()=="postgis"` 的索引；未编译、
///         缺少连接串、连接失败或缺少 PostGIS 扩展时返回 nullptr。
/// @details 【中】实例从 S21 进程级连接池租借一条 libpq 连接并持有独立临时表
///          `spatialai_points`，写入经 COPY 批量导入并建立 GiST 索引；对象析构时归还连接，
///          归还会话先回滚未决事务并 `DISCARD TEMP` 清理临时表，避免复用泄漏。不承诺线程安全。
///          【EN】Each instance leases a libpq connection from the S21 process-wide pool and
///          owns a temporary table `spatialai_points`; inserts are batch-loaded with COPY and
///          indexed by GiST. Closing rolls back any open transaction, `DISCARD TEMP`s session
///          tables and returns the connection to the pool. Not thread-safe.
std::unique_ptr<ISpatialIndex> make_postgis_spatial_index(const char* dsn = nullptr);

/// @brief 【中】创建显式 PostGIS geography（SRID 4326）测地空间索引后端；【EN】Create an
/// explicit PostGIS geography (SRID 4326) geodesic spatial-index backend.
/// @param dsn 【中】libpq 连接串；nullptr 或空串时读取环境变量 `SPATIALAI_POSTGIS_DSN`。
/// @return 【中】成功连接且数据库已安装 PostGIS 时返回 `name()=="postgis_geography"` 的索引；
///         未编译、缺少连接串、连接失败或缺少 PostGIS 扩展时返回 nullptr。
/// @details 【中】坐标约定：`Vec2{x=经度(度), y=纬度(度)}`，合法域 `lon∈[-180,180]`、
///          `lat∈[-90,90]`，越界或非有限插入被忽略。`within_radius` 的 `radius` 与 `nearest`
///          回写的距离单位均为**米**，采用球面半径 `6371008.8 m` 的 WGS84 球面大圆距离
///          （PostGIS `use_spheroid=false`），半径闭区间；`within_bbox` 仍为经纬度度制闭区间。
///          每个实例从 S21 进程级连接池租借 libpq 连接并持有独立临时表
///          `spatialai_geo_points(geog geography(Point, 4326))`，写入经 COPY 批量导入并建立
///          GiST 索引；析构时回滚未决事务、`DISCARD TEMP` 清理并归还连接。不承诺线程安全。
///          【EN】Coordinates are `Vec2{x=longitude degrees, y=latitude degrees}` in
///          `lon∈[-180,180]`, `lat∈[-90,90]`; out-of-range or non-finite inserts are ignored.
///          `within_radius` radii and distances written by `nearest` are in metres using a
///          spherical great-circle metric with radius `6371008.8 m` (PostGIS
///          `use_spheroid=false`), with an inclusive radius; `within_bbox` remains an inclusive
///          lon/lat degree box. Each instance leases a libpq connection from the S21
///          process-wide pool and owns a temporary table
///          `spatialai_geo_points(geog geography(Point,4326))`; inserts are batch-loaded with
///          COPY and indexed by GiST. Closing rolls back open transactions, `DISCARD TEMP`s and
///          returns the connection to the pool. Not thread-safe.
std::unique_ptr<ISpatialIndex> make_postgis_geography_spatial_index(const char* dsn = nullptr);

/// @brief 【中】创建显式 PostGIS geography WGS84 椭球（`use_spheroid=true`）空间索引后端；
///        【EN】Create an explicit PostGIS geography WGS84 ellipsoid (`use_spheroid=true`)
///        spatial-index backend.
/// @param dsn 【中】libpq 连接串；nullptr 或空串时读取环境变量 `SPATIALAI_POSTGIS_DSN`。
/// @return 【中】成功连接且数据库已安装 PostGIS 时返回
///         `name()=="postgis_geography_spheroid"` 的索引；未编译、缺少连接串、连接失败或
///         缺少 PostGIS 扩展时返回 nullptr。
/// @details 【中】坐标约定：`Vec2{x=经度(度), y=纬度(度)}`，合法域 `lon∈[-180,180]`、
///          `lat∈[-90,90]`，越界或非有限插入被忽略。`within_radius` 的 `radius` 与 `nearest`
///          回写的距离单位均为**米**，采用 WGS84 椭球（长半轴 6378137 m，扁率
///          1/298.257223563）的测地距离（PostGIS `use_spheroid=true`），半径闭区间；内部以
///          独立 Vincenty 反解做 C++ 闭区间精过滤，`within_bbox` 仍为经纬度度制闭区间。实例从
///          S21 进程级连接池租借 libpq 连接并持有独立临时表 `spatialai_geo_points`，写入经 COPY
///          批量导入并建立 geom/geog 双 GiST 索引；析构时回滚未决事务、`DISCARD TEMP` 清理并
///          归还连接。不承诺线程安全。
///          【EN】Coordinates are `Vec2{x=longitude degrees, y=latitude degrees}` in
///          `lon∈[-180,180]`, `lat∈[-90,90]`; out-of-range or non-finite inserts are ignored.
///          `within_radius` radii and distances written by `nearest` are in metres using WGS84
///          ellipsoidal geodesic distances (semi-major axis 6378137 m, flattening
///          1/298.257223563; PostGIS `use_spheroid=true`), with an inclusive radius; internal
///          exact closed-interval filtering uses an independent C++ Vincenty inverse solution,
///          and `within_bbox` remains an inclusive lon/lat degree box. Each instance leases a
///          libpq connection from the S21 process-wide pool and owns a temporary table
///          `spatialai_geo_points`; inserts are batch-loaded with COPY and indexed by geom/geog
///          GiST indexes. Closing rolls back open transactions, `DISCARD TEMP`s and returns the
///          connection to the pool. Not thread-safe.
std::unique_ptr<ISpatialIndex> make_postgis_geography_spheroid_spatial_index(
    const char* dsn = nullptr);

/// @brief 【中】创建 S20 显式 PostGIS 持久化业务表空间索引后端；【EN】Create the S20 explicit
///        PostGIS persistent business-table spatial-index backend.
/// @param dsn 【中】libpq 连接串；nullptr 或空串时读取环境变量 `SPATIALAI_POSTGIS_DSN`。
/// @param table 【中】持久化表名；nullptr 时读取环境变量 `SPATIALAI_POSTGIS_TABLE`（非空）
///              否则使用默认 `spatialai_persistent_points`；非 nullptr 值必须是小写 ASCII
///              标识符 `[a-z_][a-z0-9_]{0,57}`（最长 58，避免 `<table>_gist` 超 63 字节）且
///              不能以 `pg_` 开头。非法表名直接返回 nullptr，不拼接未校验 SQL。
/// @return 【中】成功建表/校验且数据库已安装 PostGIS 时返回 `name()=="postgis_persistent"`、
///         `table_name()==table` 的持久化接口；未编译、缺少 DSN、连接失败、缺 PostGIS、表名
///         非法或已有同名不兼容表时返回 nullptr。
/// @details 【中】普通表结构 `(entry_id integer NOT NULL, x double precision NOT NULL, y double
///          precision NOT NULL, geom geometry(Point, 0) NOT NULL)` + GiST 索引 `<table>_gist`；
///          对象析构后表和行保留，同名重开读取现有行数并直接查询；`clear()` 只 TRUNCATE 行；
///          `drop_table()` 显式删表并令对象失效。平面 SRID 0 查询语义与 `SpatialIndex` 一致。
///          【EN】Regular table schema `(entry_id integer NOT NULL, x double precision NOT NULL, y
///          double precision NOT NULL, geom geometry(Point, 0) NOT NULL)` plus a GiST index
///          `<table>_gist`; rows survive destruction and reopening the same table reads the
///          existing count and queries directly; `clear()` only TRUNCATEs rows; `drop_table()`
///          explicitly drops the table and invalidates the object. Planar SRID 0 query semantics
///          match `SpatialIndex`.
std::unique_ptr<IPostGISPersistentIndex> make_postgis_persistent_spatial_index(
    const char* dsn = nullptr, const char* table = nullptr);

/// @brief 【中】S22 创建显式 PostGIS geography 持久化业务表空间索引后端（球面距离）；
///        【EN】Create the S22 explicit PostGIS geography persistent business-table spatial-index
///        backend (spherical metric).
/// @param dsn 【中】libpq 连接串；nullptr 或空串时读取环境变量 `SPATIALAI_POSTGIS_DSN`。
/// @param table 【中】持久化表名；nullptr 时读取环境变量 `SPATIALAI_POSTGIS_TABLE`（非空）否则
///              使用默认 `spatialai_geo_persistent_points`；非 nullptr 值必须是小写 ASCII 标识符
///               `[a-z_][a-z0-9_]{0,57}`（最长 58，保证 `<table>_geom`/`<table>_geog` 不超 63
///              字节）且不能以 `pg_` 开头。非法表名直接返回 nullptr，不拼接未校验 SQL。
/// @return 【中】成功建表/校验且数据库已安装 PostGIS 时返回
///         `name()=="postgis_geography_persistent"`、`table_name()==table` 的持久化接口；未编译、
///         缺少 DSN、连接失败、缺 PostGIS、表名非法或已有同名不兼容表时返回 nullptr。
/// @details 【中】普通表结构 `(entry_id integer NOT NULL, lon double precision NOT NULL, lat double
///          precision NOT NULL, geom geometry(Point, 4326) NOT NULL, geog geography(Point, 4326)
///          NOT NULL)` + GiST 索引 `<table>_geom` 与 `<table>_geog`；坐标约定与 S18 相同（lon/lat
///          WGS84 度制，球面半径 6371008.8 m 闭区间，`use_spheroid=false`）；对象析构后表和行保留，
///          同名重开读取现有行数并直接查询；`clear()` 只 TRUNCATE 行；`drop_table()` 显式删表并令
///          对象失效；支持 `IPostGISPersistentIndex` 显式事务。
///          【EN】Regular table `(entry_id integer NOT NULL, lon double precision NOT NULL, lat
///          double precision NOT NULL, geom geometry(Point,4326) NOT NULL, geog
///          geography(Point,4326) NOT NULL)` with GiST indexes `<table>_geom` and `<table>_geog`.
///          Coordinates match S18 (lon/lat WGS84 degrees, closed spherical 6371008.8 m radius,
///          `use_spheroid=false`). Rows survive destruction and reopening the same table restores
///          the count and queries directly; `clear()` only TRUNCATEs rows; `drop_table()` drops the
///          table and invalidates the object; supports `IPostGISPersistentIndex` explicit
///          transactions.
std::unique_ptr<IPostGISPersistentIndex> make_postgis_geography_persistent_spatial_index(
    const char* dsn = nullptr, const char* table = nullptr);

/// @brief 【中】S22 创建显式 PostGIS geography WGS84 椭球持久化业务表空间索引后端；
///        【EN】Create the S22 explicit PostGIS geography WGS84 ellipsoid persistent business-table
///        spatial-index backend.
/// @param dsn 【中】libpq 连接串；nullptr 或空串时读取环境变量 `SPATIALAI_POSTGIS_DSN`。
/// @param table 【中】持久化表名，校验规则与默认值同
///               `make_postgis_geography_persistent_spatial_index`。
/// @return 【中】成功建表/校验且数据库已安装 PostGIS 时返回
///         `name()=="postgis_geography_spheroid_persistent"`、`table_name()==table` 的持久化接口；
///         未编译、缺少 DSN、连接失败、缺 PostGIS、表名非法或已有同名不兼容表时返回 nullptr。
/// @details 【中】表结构与索引同球面持久化后端；距离采用 S19 的 WGS84 椭球测地距离
///          （`use_spheroid=true`，Vincenty 精确闭区间过滤），`within_bbox` 仍为经纬度度制闭区间；
///          支持 `IPostGISPersistentIndex` 显式事务。
///          【EN】Table schema and indexes match the spherical persistent backend; distances use
///          the S19 WGS84 ellipsoidal geodesic metric (`use_spheroid=true`, exact Vincenty closed
///          interval filtering), with `within_bbox` remaining an inclusive lon/lat degree box;
///          supports `IPostGISPersistentIndex` explicit transactions.
std::unique_ptr<IPostGISPersistentIndex> make_postgis_geography_spheroid_persistent_spatial_index(
    const char* dsn = nullptr, const char* table = nullptr);

/// @brief 【中】S21 配置进程级 PostGIS 连接池；【EN】S21 configure the process-wide PostGIS
///        connection pool.
/// @param config 【中】新配置；必须 `max_connections >= 1` 且 `checkout_timeout_ms`、
///               `idle_timeout_ms`、`max_lifetime_ms` 均 `>= 0`。
/// @return 【中】成功应用到所有 DSN 桶并关闭既有空闲连接、清零统计后返回 true；未编译 PostGIS、
///         配置非法或仍有活动租约（`in_use > 0`）时返回 false 且不改变现有配置。
/// @details 【中】池配置为全局进程级，`max_connections` 按规范化 DSN 分桶各自生效；配置变更会
///          清除历史统计并关闭空闲连接，已有活动租约不受影响（但存在活动租约时本调用直接拒绝，
///          避免语义歧义）。【EN】Applies globally to every DSN bucket, closes idle connections
///          and resets counters. `max_connections` is enforced per normalized DSN. Returns false
///          without changing state when PostGIS is not compiled, the config is invalid, or any
///          lease is still active.
bool configure_postgis_connection_pool(const PostGISConnectionPoolConfig& config);

/// @brief 【中】S21 关闭全部空闲连接并清零连接池统计，保留当前配置；【EN】S21 close all idle
///        pooled connections and reset counters while keeping the current configuration.
/// @return 【中】成功返回 true；未编译 PostGIS 或仍有活动租约时返回 false 且不改变状态。
/// @details 【中】用于测试隔离或运维回收空闲连接；不会中断已租借给 PostGIS 后端的连接。
///          【EN】Intended for test isolation or idle reclamation; leased connections are never
///          interrupted and a call with active leases is rejected.
bool reset_postgis_connection_pool();

/// @brief 【中】S21 返回连接池当前快照统计；【EN】S21 return current connection-pool snapshot
///        counters.
/// @return 【中】聚合所有 DSN 桶的空闲/在用连接数与累计计数；未编译 PostGIS 时全 0。
/// @details 【中】空闲超时/最大寿命淘汰在下次租借时执行，因此快照中的 `idle` 可能包含尚未被
///          下一次 acquire 清理的过期连接；线程安全（内部加锁）。【EN】Aggregates idle/in-use
///          and cumulative counters across DSN buckets; all zero when PostGIS is not compiled.
///          Expired idle connections are pruned lazily on acquire, so `idle` may briefly include
///          not-yet-pruned connections; thread-safe.
PostGISConnectionPoolStats postgis_connection_pool_stats();

}  // namespace spatialai
