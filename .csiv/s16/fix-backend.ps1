$p = 'D:\forWorkbuddy\spatial-ai\modules\gis\src\spatial_index_backends.cpp'
$s = [IO.File]::ReadAllText($p)
$bad = "if (points_.empty())`r`n      return -1;`r`n    ensure_built();`r`n    if (tree_ == nullptr)`r`n      return -1;"
$good = "if (tree_ == nullptr || size_ == 0)`r`n      return -1;"
if ($s.IndexOf($bad) -lt 0) {
  $bad = "if (points_.empty())`n      return -1;`n    ensure_built();`n    if (tree_ == nullptr)`n      return -1;"
  $good = "if (tree_ == nullptr || size_ == 0)`n      return -1;"
}
$i = $s.IndexOf($bad)
if ($i -lt 0) { Write-Host 'nearest pattern missing' } else { $s = $s.Substring(0,$i) + $good + $s.Substring($i + $bad.Length) }
$s = $s.Replace('~RStarTreeSpatialIndex() override { release(); }', '~RStarTreeSpatialIndex() override { release_index(); }')
$old1 = 'reference consistent; duplicate/negative ids, empty index, clear and closed-boundary semantics match the `Flat` reference. The'
[IO.File]::WriteAllText($p, $s, [Text.UTF8Encoding]::new($false))
Select-String -Path $p -Pattern 'size_ == 0|release_index\(\);' | ForEach-Object { "$($_.LineNumber): $($_.Line.Trim())" }