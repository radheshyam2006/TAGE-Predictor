#include "bimodalp.h"
#include <cstdlib>

void bimodalp::init()
{
  if (const char* s = std::getenv("BP_LOGSIZE")) logsize = static_cast<unsigned>(std::atoi(s));
  table.assign(std::size_t{1} << logsize, 1); // weakly not-taken
  inited = true;
}
std::size_t bimodalp::index(champsim::address ip) const
{
  auto a = ip.to<uint64_t>();
  return static_cast<std::size_t>((a ^ (a >> logsize)) & ((uint64_t{1} << logsize) - 1));
}
bool bimodalp::predict_branch(champsim::address ip)
{
  if (!inited) init();
  return table[index(ip)] >= 2;
}
// Training policy: every branch passed to last_branch_result updates its counter, whatever its type.
// This is the same policy as TAGE and ChampSim's built-in predictors.
void bimodalp::last_branch_result(champsim::address ip, champsim::address, bool taken, uint8_t)
{
  if (!inited) init();
  auto& c = table[index(ip)];
  if (taken && c < 3) ++c;
  if (!taken && c > 0) --c;
}
