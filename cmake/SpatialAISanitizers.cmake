#[[ Adds ASan/UBSan to a target.  Usage:
       spatialai_enable_sanitizers(<target>) ]]
function(spatialai_enable_sanitizers target)
  target_compile_options(${target} INTERFACE
    -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all)
  target_link_options(${target} INTERFACE
    -fsanitize=address,undefined)
endfunction()
