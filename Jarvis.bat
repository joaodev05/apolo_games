@echo off
cd /d %USERPROFILE%\OpenJarvis
start "" /min uv run --with edge-tts python assistente_hud.py 1 pf_dora 1.0 0.05 qwen3.5:2b
