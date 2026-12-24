#[[ Adds ASan/UBSan to a target.  Usage:
       spatialai_enable_sanitizers(<target>) ]]
function(spatialai_enable_sanitizers target)
  # float-cast-overflow is explicit: GCC's -fsanitize=undefined omits it
  # (Clang includes it), which would hide NaN/Inf -> int cast UB.
  target_compile_options(${target} INTERFACE
    -fsanitize=address,undefined,float-cast-overflow -fno-omit-frame-pointer -fno-sanitize-recover=all)
  target_link_options(${target} INTERFACE
    -fsanitize=address,undefined,float-cast-overflow)
endfunction()
