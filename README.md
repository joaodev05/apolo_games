# Jarvis — assistente pessoal de voz

Assistente pessoal que roda no meu notebook (Windows): abre sozinho ao ligar,
cumprimenta, ouve minha voz, responde direto e executa comandos.

## O que ele faz

- Conversa por voz em português (segure ESPAÇO para falar)
- Toca música no Spotify, abre programas e pastas, controla volume
- Lembra recados, marca lembretes e checa a saúde do notebook
- Modo treino de inglês e modo treinador de Python
- Ação arriscada (desligar, reiniciar) ele pergunta antes e mostra o risco
- Se atualiza sozinho baixando a versão nova deste repositório

## Como funciona

O notebook é ouvido, voz e tela (leve, não pesa na máquina). O cérebro é
uma IA gratuita na nuvem, com um modelo local de reserva sem internet.

## Rodar

```powershell
uv run --with edge-tts python assistente_hud.py 1 pf_dora 1.0 0.05 qwen3.5:2b
```
