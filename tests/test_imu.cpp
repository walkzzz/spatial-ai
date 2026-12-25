/// @file test_imu.cpp
/// @brief 【中】S10 IMU 预积分与 GTSAM IMU 因子图测试（零依赖 + GTSAM 守卫）。
/// @brief 【EN】S10 tests for IMU preintegration and the GTSAM IMU factor graph.

#include "spatialai/core/status.hpp"
#include "spatialai/core/types.hpp"
#include "spatialai/geometry/se3.hpp"
#include "spatialai/slam/imu.hpp"

#include <cmath>
#include <cstddef>
#include <limits>
#include <memory>
#include <string>
#include <vector>

#include "spatialai_test.hpp"

#if defined(SPATIALAI_TEST_HAS_GTSAM)
#include <gtsam/geometry/Rot3.h>
#include <gtsam/navigation/ImuBias.h>
#include <gtsam/navigation/ImuFactor.h>
#include <gtsam/navigation/PreintegrationParams.h>
#endif

namespace {

using namespace spatialai;

std::vector<ImuSample> constant_samples(int steps, Scalar dt, const Vec3& gyro, const Vec3& accel) {
  std::vector<ImuSample> out;
  out.reserve(static_cast<std::size_t>(steps) + 1);
  for (int i = 0; i <= steps; ++i) {
    out.push_back(ImuSample{static_cast<Scalar>(i) * dt, gyro, accel});
  }
  return out;
}

Scalar max_abs_matrix_diff(const Mat3& a, const Mat3& b) {
  Scalar worst = 0.0;
  for (std::size_t r = 0; r < 3; ++r) {
    for (std::size_t c = 0; c < 3; ++c) {
      worst = std::fmax(worst, std::fabs(a(r, c) - b(r, c)));
    }
  }
  return worst;
}

#if defined(SPATIALAI_TEST_HAS_GTSAM)
/// Z-up helix: p(t) = (r cos wt, r sin wt, h t), R(t) = Rz(w t): body-frame rate and
/// specific force are constant, so the IMU stream has a closed-form ground truth.
struct HelixSpec {
  Scalar radius{2.0};
  Scalar omega{0.4};
  Scalar rise{0.5};
  Scalar imu_dt{0.01};
  Scalar pose_dt{0.25};
  int intervals{16};
  Vec3 gravity{0.0, 0.0, -9.81};
  Vec3 gyro_bias{0.02, -0.015, 0.03};
  Vec3 accel_bias{0.08, -0.05, 0.06};

  int poses() const { return intervals + 1; }
  Scalar time_of(int i) const { return static_cast<Scalar>(i) * pose_dt; }

  Pose truth_pose(int i) const {
    const Scalar t = time_of(i);
    Pose pose;
    pose.R = Quat::from_axis_angle(Vec3{0.0, 0.0, 1.0}, omega * t).to_rotation_matrix();
    pose.t = {radius * std::cos(omega * t), radius * std::sin(omega * t), rise * t};
    return pose;
  }

  Vec3 truth_velocity(int i) const {
    const Scalar t = time_of(i);
    return {-radius * omega * std::sin(omega * t), radius * omega * std::cos(omega * t), rise};
  }

  Vec3 measured_gyro() const { return Vec3{0.0, 0.0, omega} + gyro_bias; }
  Vec3 measured_accel() const {
    return Vec3{-radius * omega * omega, 0.0, -gravity.z} + accel_bias;
  }

  std::vector<ImuSample> imu_samples(int from) const {
    const Scalar t0 = time_of(from);
    const Scalar t1 = time_of(from + 1);
    const int steps = static_cast<int>(std::lround((t1 - t0) / imu_dt));
    std::vector<ImuSample> out;
    out.reserve(static_cast<std::size_t>(steps) + 1);
    for (int k = 0; k <= steps; ++k) {
      out.push_back(
          ImuSample{t0 + static_cast<Scalar>(k) * imu_dt, measured_gyro(), measured_accel()});
    }
    return out;
  }

  Pose noisy_pose(int i) const {
    Pose out = truth_pose(i);
    const Scalar s = static_cast<Scalar>(i);
    out.t.x += 0.12 * std::sin(0.9 * s + 0.4);
    out.t.y += 0.10 * std::cos(0.7 * s + 1.1);
    out.t.z += 0.08 * std::sin(1.3 * s + 2.0);
    const Vec3 rotation_error{0.03 * std::sin(0.5 * s + 0.2), 0.025 * std::cos(0.8 * s + 0.9),
                              0.035 * std::sin(1.1 * s + 1.7)};
    out.R = out.R * so3_exp(rotation_error);
    return out;
  }
};

ImuPreintegrationParams helix_params(const HelixSpec& spec) {
  ImuPreintegrationParams params;
  params.gravity = spec.gravity;
  params.gyro_noise = 1e-3;
  params.accel_noise = 1e-2;
  params.integration_noise = 1e-4;
  params.gyro_bias_sigma = 0.1;
  params.accel_bias_sigma = 0.5;
  params.velocity_sigma = 1.0;
  return params;
}

/// Sparse keyframe pose edges with small deterministic noise; rotation precision 400
/// (sigma 0.05 rad) and translation precision 100 (sigma 0.1 m) stay much weaker than
/// the IMU factors so the optimiser is anchored rather than overridden.
Mat6 keyframe_information() {
  Mat6 info = Mat6::scaled(1.0);
  for (std::size_t i = 0; i < 3; ++i) {
    info(i, i) = 400.0;
    info(i + 3, i + 3) = 100.0;
  }
  return info;
}

void add_helix_pose_edges(ImuPoseGraph& graph, const HelixSpec& spec) {
  for (int from = 0; from + 4 <= spec.intervals; from += 4) {
    const int to = from + 4;
    Pose relative = spec.truth_pose(from).inverse().compose(spec.truth_pose(to));
    const Scalar s = static_cast<Scalar>(from);
    relative.t.x += 0.010 * std::sin(0.7 * s + 0.5);
    relative.t.y += 0.012 * std::cos(0.6 * s + 0.2);
    relative.t.z += 0.008 * std::sin(0.9 * s + 1.3);
    relative.R =
        relative.R * so3_exp(Vec3{0.004 * std::sin(0.8 * s + 0.1), 0.003 * std::cos(0.5 * s + 0.6),
                                  0.002 * std::sin(1.1 * s + 1.4)});
    graph.add_edge(from, to, relative, keyframe_information());
  }
}

ImuPoseGraph make_helix_graph(const HelixSpec& spec, bool with_imu) {
  ImuPoseGraph graph(make_imu_factor_graph_solver());
  graph.params = helix_params(spec);
  for (int i = 0; i < spec.poses(); ++i) {
    if (i == 0) {
      graph.add_node(spec.truth_pose(0), /*fixed=*/true);
    } else {
      graph.add_node(spec.noisy_pose(i), /*fixed=*/false);
    }
  }
  add_helix_pose_edges(graph, spec);
  if (with_imu) {
    for (int i = 0; i < spec.intervals; ++i) {
      graph.add_imu_edge(i, i + 1, spec.imu_samples(i));
    }
  }
  return graph;
}

Scalar translation_ate(const std::vector<PoseGraphNode>& nodes, const HelixSpec& spec) {
  Scalar sum_sq = 0.0;
  for (std::size_t i = 0; i < nodes.size(); ++i) {
    const Pose truth = spec.truth_pose(static_cast<int>(i));
    const Vec3 delta = nodes[i].pose.t - truth.t;
    sum_sq += dot(delta, delta);
  }
  return nodes.empty() ? 0.0 : std::sqrt(sum_sq / static_cast<Scalar>(nodes.size()));
}

bool same_pose(const Pose& a, const Pose& b) {
  if (a.t.x != b.t.x || a.t.y != b.t.y || a.t.z != b.t.z)
    return false;
  for (std::size_t r = 0; r < 3; ++r) {
    for (std::size_t c = 0; c < 3; ++c) {
      if (a.R(r, c) != b.R(r, c))
        return false;
    }
  }
  return true;
}
#endif  // SPATIALAI_TEST_HAS_GTSAM

}  // namespace

SPATIALAI_TEST(imu_preintegration_zero_measurements_identity) {
  ImuPreintegrationParams params;
  CHECK_NEAR(params.gravity.z, -9.81, 1e-12);
  const std::vector<ImuSample> samples = constant_samples(100, 0.01, Vec3{0, 0, 0}, Vec3{0, 0, 0});
  ImuPreintegration out;
  const Status status = preintegrate_imu_samples(samples, params, out);
  CHECK(status.ok());
  CHECK(out.valid);
  CHECK(out.samples == samples.size());
  CHECK_NEAR(out.duration, 1.0, 1e-12);
  CHECK(max_abs_matrix_diff(out.delta_R, Mat3::identity()) <= 1e-12);
  CHECK(norm(out.delta_v) <= 1e-12);
  CHECK(norm(out.delta_p) <= 1e-12);
}

SPATIALAI_TEST(imu_preintegration_constant_rotation_analytic) {
  const Vec3 omega{0.1, -0.2, 0.3};
  const Scalar total = 2.0;
  const std::vector<ImuSample> samples = constant_samples(200, 0.01, omega, Vec3{0, 0, 0});
  ImuPreintegration out;
  CHECK(preintegrate_imu_samples(samples, ImuPreintegrationParams{}, out).ok());
  const Mat3 expected = so3_exp(omega * total);
  CHECK(max_abs_matrix_diff(out.delta_R, expected) <= 1e-9);
  CHECK(norm(out.delta_v) <= 1e-12);
  CHECK(norm(out.delta_p) <= 1e-12);
  CHECK_NEAR(out.duration, total, 1e-12);
}

SPATIALAI_TEST(imu_preintegration_constant_translation_analytic) {
  const Vec3 accel{0.4, -0.3, 0.2};
  const Scalar total = 1.0;
  const std::vector<ImuSample> samples = constant_samples(100, 0.01, Vec3{0, 0, 0}, accel);
  ImuPreintegration out;
  CHECK(preintegrate_imu_samples(samples, ImuPreintegrationParams{}, out).ok());
  CHECK(max_abs_matrix_diff(out.delta_R, Mat3::identity()) <= 1e-12);
  const Vec3 expected_v = accel * total;
  const Vec3 expected_p = accel * (0.5 * total * total);
  CHECK(norm(out.delta_v - expected_v) <= 1e-12);
  CHECK(norm(out.delta_p - expected_p) <= 1e-12);
}

SPATIALAI_TEST(imu_preintegration_subtracts_bias) {
  const Vec3 omega{0.2, 0.05, -0.15};
  const Vec3 accel{0.3, -0.4, 9.81};
  const Vec3 bias_gyro{0.02, -0.01, 0.015};
  const Vec3 bias_accel{-0.05, 0.03, 0.07};
  const std::vector<ImuSample> unbiased = constant_samples(80, 0.0125, omega, accel);
  const std::vector<ImuSample> biased =
      constant_samples(80, 0.0125, omega + bias_gyro, accel + bias_accel);
  ImuPreintegrationParams params;
  params.bias_gyro = bias_gyro;
  params.bias_accel = bias_accel;
  ImuPreintegration reference;
  ImuPreintegration corrected;
  CHECK(preintegrate_imu_samples(unbiased, ImuPreintegrationParams{}, reference).ok());
  CHECK(preintegrate_imu_samples(biased, params, corrected).ok());
  CHECK(max_abs_matrix_diff(reference.delta_R, corrected.delta_R) <= 1e-12);
  CHECK(norm(reference.delta_v - corrected.delta_v) <= 1e-12);
  CHECK(norm(reference.delta_p - corrected.delta_p) <= 1e-12);
  CHECK_NEAR(reference.duration, corrected.duration, 1e-12);
}

SPATIALAI_TEST(imu_preintegration_rejects_bad_input) {
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  const std::vector<ImuSample> good = constant_samples(4, 0.01, Vec3{0, 0, 0}, Vec3{0, 0, 9.81});
  ImuPreintegration out;
  const ImuPreintegrationParams params;

  auto expect_invalid = [&](const std::vector<ImuSample>& samples,
                            const ImuPreintegrationParams& p) {
    ImuPreintegration scratch;
    CHECK(preintegrate_imu_samples(samples, p, scratch).code() == StatusCode::kInvalidArgument);
  };

  expect_invalid({}, params);
  expect_invalid({good.front()}, params);

  std::vector<ImuSample> equal_time = good;
  equal_time[2].timestamp = equal_time[1].timestamp;
  expect_invalid(equal_time, params);

  std::vector<ImuSample> reversed = good;
  reversed[3].timestamp = reversed[2].timestamp - 0.005;
  expect_invalid(reversed, params);

  std::vector<ImuSample> bad_gyro = good;
  bad_gyro[1].gyro.y = nan;
  expect_invalid(bad_gyro, params);

  std::vector<ImuSample> bad_accel = good;
  bad_accel[2].accel.z = std::numeric_limits<Scalar>::infinity();
  expect_invalid(bad_accel, params);

  ImuPreintegrationParams bad_params = params;
  bad_params.gravity.x = nan;
  expect_invalid(good, bad_params);

  bad_params = params;
  bad_params.gyro_noise = -1e-3;
  expect_invalid(good, bad_params);

  bad_params = params;
  bad_params.accel_noise = nan;
  expect_invalid(good, bad_params);

  bad_params = params;
  bad_params.bias_gyro.z = nan;
  expect_invalid(good, bad_params);

  CHECK(preintegrate_imu_samples(good, params, out).ok());
  CHECK(out.valid);
}

SPATIALAI_TEST(imu_pose_graph_container_validates_inputs) {
  ImuPoseGraph graph;
  CHECK_NEAR(graph.params.gravity.z, -9.81, 1e-12);
  CHECK_NEAR(graph.params.gyro_noise, 1e-3, 1e-12);
  CHECK(graph.add_node(Pose::identity(), /*fixed=*/true) == 0);
  CHECK(graph.add_node(Pose::identity(), /*fixed=*/false) == 1);

  Pose relative;
  relative.t = {1.0, 0.0, 0.0};
  CHECK(graph.add_edge(0, 1, relative, 5.0));
  CHECK_FALSE(graph.add_edge(0, 9, relative, 5.0));
  CHECK_FALSE(graph.add_edge(-1, 1, relative, 5.0));
  Mat6 bad_info = Mat6::scaled(1.0);
  bad_info(0, 0) = std::numeric_limits<Scalar>::quiet_NaN();
  CHECK_FALSE(graph.add_edge(0, 1, relative, bad_info));
  Pose bad_relative = relative;
  bad_relative.t.x = std::numeric_limits<Scalar>::infinity();
  CHECK_FALSE(graph.add_edge(0, 1, bad_relative, 5.0));

  const std::vector<ImuSample> samples{{0.0, {0, 0, 0}, {0, 0, 9.81}},
                                       {0.01, {0, 0, 0}, {0, 0, 9.81}}};
  CHECK(graph.add_imu_edge(0, 1, samples));
  CHECK_FALSE(graph.add_imu_edge(0, 5, samples));
  CHECK_FALSE(graph.add_imu_edge(-1, 1, samples));
  CHECK_FALSE(graph.add_imu_edge(1, 1, samples));

  CHECK(graph.nodes().size() == 2u);
  CHECK(graph.edges().size() == 1u);
  CHECK(graph.imu_edges().size() == 1u);

  // Empty node set fails before any backend can run (zero-dependency and GTSAM alike).
  ImuPoseGraph empty;
  CHECK(empty.optimize(5).code() == StatusCode::kFailedPrecondition);
}

SPATIALAI_TEST(imu_solver_factory_contract) {
  auto solver = make_imu_factor_graph_solver();
#if defined(SPATIALAI_TEST_HAS_GTSAM)
  CHECK(solver != nullptr);
  if (solver) {
    CHECK(std::string(solver->name()) == "gtsam-imu");
  }
#else
  CHECK(solver == nullptr);
  ImuPoseGraph graph;
  graph.add_node(Pose::identity(), /*fixed=*/true);
  CHECK(graph.optimize(5).code() == StatusCode::kFailedPrecondition);
#endif
}

#if defined(SPATIALAI_TEST_HAS_GTSAM)

SPATIALAI_TEST(imu_preintegration_matches_gtsam) {
  auto solver = make_imu_factor_graph_solver();
  CHECK(solver != nullptr);
  const Vec3 bg{0.01, -0.02, 0.015};
  const Vec3 ba{-0.05, 0.03, 0.07};
  const int steps = 100;
  const Scalar dt = 0.01;
  std::vector<ImuSample> samples;
  samples.reserve(static_cast<std::size_t>(steps) + 1);
  for (int i = 0; i <= steps; ++i) {
    const Scalar t = static_cast<Scalar>(i) * dt;
    const Vec3 gyro{0.1 * std::sin(0.7 * t) + bg.x, 0.2 * std::cos(0.5 * t) + bg.y,
                    0.15 * std::sin(0.3 * t) + bg.z};
    const Vec3 accel{-0.8 * std::cos(0.9 * t) + ba.x, 0.3 * std::sin(0.4 * t) + ba.y,
                     9.81 + 0.2 * std::sin(0.6 * t) + ba.z};
    samples.push_back(ImuSample{t, gyro, accel});
  }
  ImuPreintegrationParams params;
  params.bias_gyro = bg;
  params.bias_accel = ba;
  ImuPreintegration zero;
  CHECK(preintegrate_imu_samples(samples, params, zero).ok());

  auto p = boost::make_shared<gtsam::PreintegrationParams>(
      gtsam::Vector3{params.gravity.x, params.gravity.y, params.gravity.z});
  p->setGyroscopeCovariance(gtsam::Matrix3::Identity() * (params.gyro_noise * params.gyro_noise));
  p->setAccelerometerCovariance(gtsam::Matrix3::Identity() *
                                (params.accel_noise * params.accel_noise));
  p->setIntegrationCovariance(gtsam::Matrix3::Identity() *
                              (params.integration_noise * params.integration_noise));
  const gtsam::imuBias::ConstantBias bias_hat(gtsam::Vector3{ba.x, ba.y, ba.z},
                                              gtsam::Vector3{bg.x, bg.y, bg.z});
  gtsam::PreintegratedImuMeasurements pim(p, bias_hat);
  for (std::size_t i = 1; i < samples.size(); ++i) {
    const double step = samples[i].timestamp - samples[i - 1].timestamp;
    pim.integrateMeasurement(
        gtsam::Vector3{samples[i].accel.x, samples[i].accel.y, samples[i].accel.z},
        gtsam::Vector3{samples[i].gyro.x, samples[i].gyro.y, samples[i].gyro.z}, step);
  }

  const gtsam::Matrix3 gtsam_r = pim.deltaRij().matrix();
  Mat3 reference_r;
  for (std::size_t r = 0; r < 3; ++r) {
    for (std::size_t c = 0; c < 3; ++c) {
      reference_r(r, c) =
          gtsam_r(static_cast<gtsam::DenseIndex>(r), static_cast<gtsam::DenseIndex>(c));
    }
  }
  const gtsam::Vector3 gtsam_v = pim.deltaVij();
  const gtsam::Vector3 gtsam_p = pim.deltaPij();
  const Vec3 reference_v{gtsam_v[0], gtsam_v[1], gtsam_v[2]};
  const Vec3 reference_p{gtsam_p[0], gtsam_p[1], gtsam_p[2]};

  // Both integrate the same right-endpoint Euler rule; GTSAM's TangentPreintegration
  // differs only through its internal bias-tangent series, measured on this varying
  // stream as |dR|max=3.7e-7, |dV|=9.1e-7, |dP|=1.8e-7 (constant input agrees to 2e-15).
  CHECK(max_abs_matrix_diff(zero.delta_R, reference_r) <= 1e-5);
  CHECK(norm(zero.delta_v - reference_v) <= 1e-5);
  CHECK(norm(zero.delta_p - reference_p) <= 1e-5);
  CHECK_NEAR(zero.duration, pim.deltaTij(), 1e-12);
}

SPATIALAI_TEST(imu_solver_rejects_invalid_arguments) {
  auto solver = make_imu_factor_graph_solver();
  CHECK(solver != nullptr);
  if (!solver)
    return;
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  ImuPreintegrationParams params;
  std::vector<PoseGraphNode> nodes;
  nodes.push_back(PoseGraphNode{0, Pose::identity(), true});
  nodes.push_back(PoseGraphNode{1, Pose::identity(), false});

  std::vector<PoseGraphNode> empty;
  CHECK(solver->optimize(empty, {}, {}, params, 10, nullptr).code() ==
        StatusCode::kFailedPrecondition);
  CHECK(solver->optimize(nodes, {}, {}, params, -1, nullptr).code() ==
        StatusCode::kInvalidArgument);

  std::vector<PoseGraphNode> free_nodes = nodes;
  free_nodes[0].fixed = false;
  CHECK(solver->optimize(free_nodes, {}, {}, params, 5, nullptr).code() ==
        StatusCode::kFailedPrecondition);

  ImuPreintegrationParams bad = params;
  bad.gravity.z = nan;
  CHECK(solver->optimize(nodes, {}, {}, bad, 5, nullptr).code() == StatusCode::kInvalidArgument);
  bad = params;
  bad.gyro_noise = -1e-3;
  CHECK(solver->optimize(nodes, {}, {}, bad, 5, nullptr).code() == StatusCode::kInvalidArgument);
  bad = params;
  bad.accel_noise = 0.0;
  CHECK(solver->optimize(nodes, {}, {}, bad, 5, nullptr).code() == StatusCode::kInvalidArgument);
  bad = params;
  bad.velocity_sigma = 0.0;
  CHECK(solver->optimize(nodes, {}, {}, bad, 5, nullptr).code() == StatusCode::kInvalidArgument);
  bad = params;
  bad.accel_bias_sigma = nan;
  CHECK(solver->optimize(nodes, {}, {}, bad, 5, nullptr).code() == StatusCode::kInvalidArgument);
}

SPATIALAI_TEST(imu_solver_skips_invalid_imu_edges) {
  auto solver = make_imu_factor_graph_solver();
  CHECK(solver != nullptr);
  if (!solver)
    return;
  const Scalar nan = std::numeric_limits<Scalar>::quiet_NaN();
  HelixSpec spec;
  spec.intervals = 2;
  std::vector<PoseGraphNode> nodes;
  for (int i = 0; i < spec.poses(); ++i) {
    nodes.push_back(PoseGraphNode{i, spec.truth_pose(i), i == 0});
  }
  std::vector<PoseGraphEdge> edges;
  for (int i = 0; i + 1 < spec.poses(); ++i) {
    PoseGraphEdge edge;
    edge.from = i;
    edge.to = i + 1;
    edge.relative = spec.truth_pose(i).inverse().compose(spec.truth_pose(i + 1));
    edge.information = Mat6::scaled(10.0);
    edges.push_back(edge);
  }

  std::vector<ImuEdge> imu_edges;
  imu_edges.push_back(ImuEdge{0, 1, spec.imu_samples(0)});            // valid
  imu_edges.push_back(ImuEdge{1, 9, spec.imu_samples(1)});            // out of range
  imu_edges.push_back(ImuEdge{1, 1, spec.imu_samples(1)});            // self loop
  imu_edges.push_back(ImuEdge{1, 2, {spec.imu_samples(1).front()}});  // fewer than two samples
  std::vector<ImuSample> equal_time = spec.imu_samples(1);
  equal_time[2].timestamp = equal_time[1].timestamp;
  imu_edges.push_back(ImuEdge{1, 2, equal_time});  // non-increasing timestamps
  std::vector<ImuSample> nan_sample = spec.imu_samples(1);
  nan_sample[3].gyro.x = nan;
  imu_edges.push_back(ImuEdge{1, 2, nan_sample});  // non-finite sample

  const ImuPreintegrationParams params = helix_params(spec);
  ImuGraphResult result;
  const Status status = solver->optimize(nodes, edges, imu_edges, params, 20, &result);
  CHECK(status.ok());
  CHECK(result.imu_edges_used == 1u);
  CHECK(result.imu_edges_skipped == 5u);
  CHECK(result.velocities.size() == nodes.size());
  for (const Vec3& v : result.velocities) {
    CHECK(std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z));
  }
  CHECK(std::isfinite(result.gyro_bias.x) && std::isfinite(result.accel_bias.z));

  // A null result pointer must be accepted.
  const Status null_status = solver->optimize(nodes, edges, imu_edges, params, 20, nullptr);
  CHECK(null_status.ok());
}

SPATIALAI_TEST(imu_pose_graph_recovers_helix_pose_and_bias) {
  HelixSpec spec;
  ImuPoseGraph graph = make_helix_graph(spec, /*with_imu=*/true);
  const Scalar ate_initial = translation_ate(graph.nodes(), spec);
  CHECK(ate_initial > 0.08);

  const Status status = graph.optimize(40);
  CHECK(status.ok());
  const ImuGraphResult& result = graph.last_result();
  CHECK(result.imu_edges_used == static_cast<std::size_t>(spec.intervals));
  CHECK(result.imu_edges_skipped == 0u);
  CHECK(result.velocities.size() == graph.nodes().size());

  const Scalar ate_imu = translation_ate(graph.nodes(), spec);
  CHECK(ate_imu < ate_initial * 0.25);
  CHECK(ate_imu < 0.03);
  CHECK(norm(result.gyro_bias - spec.gyro_bias) < 0.01);
  CHECK(norm(result.accel_bias - spec.accel_bias) < 0.08);
  CHECK(norm(result.velocities.front() - spec.truth_velocity(0)) < 0.05);
}

SPATIALAI_TEST(imu_factor_graph_beats_pose_only_and_anchors) {
  HelixSpec spec;
  ImuPoseGraph pose_only = make_helix_graph(spec, /*with_imu=*/false);
  const Scalar ate_initial = translation_ate(pose_only.nodes(), spec);
  CHECK(pose_only.optimize(40).ok());
  const Scalar ate_pose_only = translation_ate(pose_only.nodes(), spec);

  ImuPoseGraph with_imu = make_helix_graph(spec, /*with_imu=*/true);
  const Pose fixed_before = with_imu.nodes().front().pose;
  CHECK(with_imu.optimize(40).ok());
  const Scalar ate_imu = translation_ate(with_imu.nodes(), spec);

  CHECK(ate_imu < ate_initial * 0.25);
  CHECK(ate_imu < ate_pose_only * 0.5);
  CHECK(same_pose(with_imu.nodes().front().pose, fixed_before));
  CHECK(with_imu.last_result().imu_edges_used == static_cast<std::size_t>(spec.intervals));
}

#endif  // SPATIALAI_TEST_HAS_GTSAM