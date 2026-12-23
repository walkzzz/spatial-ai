/// @file vln_sim.cpp
/// @brief 【中】VLN 仿真任务示例：对照视觉引导 VLA 策略与仅位置基线的任务成功率。
/// @brief 【EN】VLN simulation example comparing vision-guided VLA against a position-only
/// baseline.

#include "spatialai/embodied/vla.hpp"

#include <iostream>
#include <string>

namespace {

void report(const std::string& label, const std::vector<spatialai::VLNEpisodeConfig>& suite,
            const spatialai::NavigationPolicy& policy) {
  for (std::size_t i = 0; i < suite.size(); ++i) {
    const auto r = spatialai::run_vln_episode(suite[i], policy);
    std::cout << "episode=" << i << " policy=" << label << " success=" << (r.success ? 1 : 0)
              << " steps=" << r.steps << " reason=" << r.reason
              << " valid_observations=" << r.valid_observations << "\n";
  }
  const auto s = spatialai::evaluate_vln_suite(suite, policy);
  std::cout << "summary policy=" << label << " episodes=" << s.episodes
            << " successes=" << s.successes << " success_rate=" << s.success_rate
            << " total_steps=" << s.total_steps << "\n";
}

}  // namespace

int main() {
  const auto suite = spatialai::make_vln_episode_suite();
  const spatialai::BeaconVLAPolicy visual;
  const spatialai::PositionOnlyBaseline baseline({1.0, 0.0});
  report("beacon-vla", suite, visual);
  report("position-only-baseline", suite, baseline);
  const auto v = spatialai::evaluate_vln_suite(suite, visual);
  const auto b = spatialai::evaluate_vln_suite(suite, baseline);
  std::cout << "value_gap=" << (v.success_rate - b.success_rate) << " criterion="
            << (v.successes > b.successes && v.success_rate >= 0.75 ? "ok" : "fail") << "\n";
  return (v.successes > b.successes && v.success_rate >= 0.75) ? 0 : 1;
}
