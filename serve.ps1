# Small local web server (no installation needed). Opens the map in the default browser.
param([int]$port=8377,[switch]$NoOpen,[switch]$NoPython)
$root=Join-Path $PSScriptRoot 'web'
$py=@((Join-Path $PSScriptRoot '.venv\Scripts\python.exe'))|Where-Object{Test-Path $_}|Select-Object -First 1
$url="http://localhost:$port/"
if($py -and !$NoPython){ if(!$NoOpen){Start-Process $url}; Write-Host "Odense 3D: $url  (close this window to stop)"; & $py -m http.server $port --bind 127.0.0.1 --directory $root; exit }
$l=New-Object System.Net.HttpListener; $l.Prefixes.Add($url); $l.Start(); if(!$NoOpen){Start-Process $url}
Write-Host "Odense 3D: $url  (close this window to stop)"
$mime=@{'.html'='text/html; charset=utf-8';'.js'='text/javascript';'.css'='text/css';'.json'='application/json';'.png'='image/png';'.jpg'='image/jpeg';'.glb'='model/gltf-binary'}
while($l.IsListening){ $c=$l.GetContext(); try{ $p=[Uri]::UnescapeDataString($c.Request.Url.AbsolutePath).TrimStart('/'); if(!$p){$p='index.html'}
 $f=[IO.Path]::GetFullPath((Join-Path $root $p)); if($f.StartsWith($root) -and (Test-Path $f -PathType Leaf)){ $b=[IO.File]::ReadAllBytes($f); $m=$mime[[IO.Path]::GetExtension($f)]; if(!$m){$m='application/octet-stream'}; $c.Response.ContentType=$m; $c.Response.ContentLength64=$b.Length; $c.Response.OutputStream.Write($b,0,$b.Length) } else { $c.Response.StatusCode=404 } }catch{} finally{ $c.Response.Close() } }
