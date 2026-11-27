$base = 'https://elevenlabsusercontent.com/database/workspace/aa25050745d4461cb368a978da30141b/content_generation'
$files = @(
@('ep01_scene01_line01', "$base/3W1d9bcpEbhfnNrXYfLe/G92uCqPjxMzrI5PDpcjx/content.mp3?Expires=1795831200&KeyName=assets-cdn-key-1&Signature=2a6-pfJRRVCZf_rdBW8bRumohBc="),
@('ep01_scene01_line02', "$base/7t7fW6gDIZZwHy62uw44/nACLHJTa2D2wQKeIWZKV/content.mp3?Expires=1795831200&KeyName=assets-cdn-key-1&Signature=hQE6vIXVqliHnzKFeysjkJeMjFQ="),
@('ep01_scene02_line04', "$base/awoGsi720b7RHc77ynyI/pWT8XW5zianRlvkAkLK6/content.mp3?Expires=1795831200&KeyName=assets-cdn-key-1&Signature=58LDA1SLWc6lpb0dFUdMqX0FwyM="),
@('ep01_scene04_line06', "$base/aFWFwWZoOQ8XbXDif53J/sgbucR3rT2t40nusyhnY/content.mp3?Expires=1795831200&KeyName=assets-cdn-key-1&Signature=MX0J7xF2VDFZ6rBN_aKjU2twWV0="),
@('ep01_scene04_line07', "$base/HMIMCv3W5QdODi0bwwA5/FWH59nuf97Nd8PqC1tSm/content.mp3?Expires=1795831200&KeyName=assets-cdn-key-1&Signature=n0j93OXvhu-0rYzs5ebPvB4BQos="),
@('ep01_scene05_line08', "$base/MhCWAH4cGgEZFlzey0i4/NnOfVINpg7U37UWKeLgj/content.mp3?Expires=1795831200&KeyName=assets-cdn-key-1&Signature=DXGndHLMeZrseFj2gcqlZp7MQJM="),
@('ep01_scene05_line09', "$base/U92koAhoReOgB8pSgc3j/AChnXt9uGB3iv21fHqbg/content.mp3?Expires=1795831200&KeyName=assets-cdn-key-1&Signature=mnztKUU-c0V7Y93RYAu1Cw_c5_c="),
@('ep01_scene06_line11', "$base/mHJfGvgQqKq5vphOZSVU/kd2r7gvEYWbzWitcitDk/content.mp3?Expires=1795831200&KeyName=assets-cdn-key-1&Signature=3ZqGa48Ai_vJ8ysYWlfNjk86qgY=")
)
foreach ($f in $files) { curl.exe -s -L -o "assets\audio\$($f[0]).mp3" $f[1]; Write-Output $f[0] }
.\.venv\Scripts\python src\_writeback_audio.py