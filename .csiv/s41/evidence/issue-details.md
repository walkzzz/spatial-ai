# S41 local issue evidence notes

1. New test test_mcp_schema_dependent_schemas_min_max_contains initially asserted minContains=0,maxContains=0 on [1] should pass; 1 matches integer contains so max=0 must fail. Corrected case to ["x"]; production contract unchanged. RED before implementation: green-target.log after fix; red-target.log before implementation.
2. RAG vocabulary drifted 23002 -> 23004 when measured S41 stats replaced placeholder tokens in docs; converged by rebuilding rag index/eval summary and updating docs to sources=66 chunks=1369 vocabulary=23004; metrics 0.9167/0.5972/0.6769.
3. Local wsl.exe -l -v rc=-1 (no distro installed); verify.sh executed via Git Bash portable and C++ baseline left to remote CI build-and-test.
4. Initial S41 doc_audit template had residual old S40 report filename/tokens after bulk substitution; corrected to s41 report filename, 1.15.0/1.14.0, 26/56 tokens and checks=558.
