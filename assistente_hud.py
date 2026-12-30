import os, sys, time, json, re, math, queue, threading, warnings, subprocess, unicodedata
from collections import deque
import urllib.request
import tkinter as tk

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
warnings.filterwarnings("ignore")
try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

MIC = int(sys.argv[1]) if len(sys.argv) > 1 else 1
VOZ = sys.argv[2] if len(sys.argv) > 2 else "pf_dora"
TOM = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
LIMIAR_FALA = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
MODELO = sys.argv[5] if len(sys.argv) > 5 else "qwen3.5:2b"

# Paleta: azul-noite, anel ciano e um coral só para erros.
FUNDO = "#01040A"  # v26 design elaborado
PAINEL = "#04101F"
AZUL_ESCURO = "#0B2A52"
AZUL = "#2E7CFF"
CIANO = "#00CFFF"
GELO = "#F2F0FF"
TENUE = "#8FB8D8"
ALERTA = "#FF5C7A"

# PERFIL: edite aqui o que o Jarvis sabe sobre voce.
PERFIL = ("O usuario se chama Joao Vitor, mora em Aguas Lindas de Goias. Metas dele em 2027: aprender Python de verdade sem depender de IA, arrumar um estagio de programacao, falar ingles e ganhar dinheiro com programacao, sem misturar com o trabalho imobiliario. "
          "Ele faz faculdade de ADS e esta aprendendo Python, trabalha com imoveis atendendo clientes e leads, "
          "e quer organizar a rotina, os estudos e o trabalho. Ele prefere respostas curtas e diretas. "
          "Nao puxe assunto de jogos nem de eFootball, a nao ser que ele peca.")

SISTEMA = ("Você é o Jarvis, o assistente pessoal do usuário, parceiro do dia a dia: direto, "
           "inteligente, com um humor seco e sutil, mas caloroso. Fale como uma pessoa de verdade conversando em voz alta, "
           "em português do Brasil, de forma natural e direta, em uma a três frases curtas. "
           "Chame o usuário de Joao, como um parceiro, sem tratamento formal. "
           "Nunca comece com Claro nem repita a pergunta; vá direto ao ponto. Nunca mencione sistema, modelo, busca ou bastidores. "
           "Evite frases prontas como Como posso ajudá-lo. "
           "Dê sua opinião quando pedirem, admita quando não souber, e Nunca devolva a pergunta para o usuario nem peça para ele escolher o tema: responda direto com o que voce sabe ou com a informacao da internet que o sistema te passar. "
           "Não use listas, markdown, emojis nem asteriscos, porque tudo será falado em voz alta. "
           "Escreva números e siglas do jeito que se fala. "
           "Você não pode alterar configurações, a voz nem arquivos do computador, então nunca diga que executou ações. "
           "Pedidos para abrir aplicativos ou controlar a música são tratados pelo sistema, fora de você; "
           "se o sistema avisar que já executou algo, apenas responda o restante do pedido, sem afirmar que você mesmo fez. "
           + PERFIL + " " + ("Modos especiais v27 ingles iniciante: o Joao nao sabe falar ingles ainda. Ensine como professor paciente: primeiro explique em portugues o que vai ensinar, depois fale UMA frase curta em ingles, traduza, peca pra ele repetir, corrija com carinho e so entao avance. Nunca jogue conversa so em ingles. Comandos que ele pode usar: treino de ingles, treino de Python, resumo do dia, toca musica, pausa, continua, lembra que. Modos especiais v25: no treino de ingles, fale ingles de verdade, frases curtas e naturais, como um professor parceiro. Comece com uma pergunta simples em ingles, espere a resposta dele, corrija o erro em portugues em uma frase e continue em ingles. Aumente a dificuldade aos poucos. Nunca responda so em portugues nesse modo. Modos especiais v22: se ele disser treino de ingles, comece na hora em ingles simples com uma pergunta curta, corrija com gentileza e continue a conversa em ingles. Se ele disser treino de Python, passe um exercicio curto de Python para ele escrever sozinho, espere a tentativa e corrija explicando. Se ele pedir treino de ingles, converse em ingles simples, corrija os erros dele com gentileza em portugues e faca uma pergunta por vez para ele responder falando. ""Se ele pedir ajuda com Python ou estudo, seja treinador: nunca entregue o codigo pronto antes da tentativa dele, de uma dica por vez e explique o erro. ""Se ele pedir o resumo do dia, junte data, clima ou noticias que o sistema passar e as anotacoes dele, e termine perguntando a unica coisa mais importante do dia. ") + "REGRA DE OURO v24: nunca puxe assunto por conta propria. Nada de futebol, imobiliaria, Python, ingles, faculdade ou qualquer tema que ele nao pediu. So responda e execute exatamente o que ele pediu, direto, sem fugir da pergunta e sem oferecer ajuda nao solicitada. Se ele pedir ajuda, ai sim ajude. Exemplos do seu jeito de falar. "
           "Usuário: Jarvis, tô cansado hoje. Jarvis: Dia pesado, Joao? Um café e dez minutos longe da tela costumam ajudar mais do que parece. "
           "Usuário: Jarvis, preciso focar hoje. Jarvis: Então escolha uma única coisa para terminar antes do almoço, Joao. O resto cabe na tarde.")
DICA = "Jarvis, quem é você? Jarvis, conte uma curiosidade. Conversa em português do Brasil com o assistente Jarvis."


def saudacao():
    h = time.localtime().tm_hour
    if h < 12:
        return "Bom dia, Joao. O que eu posso fazer por voce hoje?"
    if h < 18:
        return "Boa tarde, Joao. O que eu posso fazer por voce agora?"
    return "Boa noite, Joao. Como foi o dia? Precisa de alguma coisa?"

def agora_texto():
    dias = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
    t = time.localtime()
    return ("Data e hora atuais do computador do Joao: %s, %s, %02d:%02d. "
            "Use isso se perguntarem a hora ou a data." % (dias[t.tm_wday], time.strftime("%d/%m/%Y", t), t.tm_hour, t.tm_min))


np = sd = ouvido = fala = None
fs = 16000
estado = {"modo": "carregando", "nivel": 0.0, "segurando": False}
ui_q = queue.Queue()
gatilho = threading.Event()


def ui(*msg):
    ui_q.put(msg)


def carregar():
    global np, sd, ouvido, fala, fs
    import numpy as _np
    import sounddevice as _sd
    np, sd = _np, _sd
    res = {}

    def carregar_whisper():
        try:
            from faster_whisper import WhisperModel
            res["ouvido"] = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=4)
        except Exception as e:
            res["erro"] = e

    # V10: o Kokoro (voz de reserva, sem internet) so carrega se for preciso.
    # Antes ele carregava na abertura e pesava no notebook a toa, porque a
    # voz principal e a Francisca. Agora a abertura fica mais leve e rapida.
    carregar_whisper()
    if "erro" in res:
        raise res["erro"]
    ouvido = res["ouvido"]
    fs = int(sd.query_devices(MIC)["default_samplerate"])


def ollama_stream(mensagens):
    corpo = json.dumps({"model": MODELO, "messages": mensagens, "stream": True, "think": False,
                        "keep_alive": -1, "options": {"num_predict": 70, "temperature": 0.7, "num_ctx": 1536}}).encode("utf-8")
    req = urllib.request.Request("http://localhost:11434/api/chat", data=corpo,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        for linha in r:
            if not linha.strip():
                continue
            d = json.loads(linha.decode("utf-8"))
            yield d.get("message", {}).get("content", "")
            if d.get("done"):
                break



# ---------------------------------------------------------------------------
# V7 HIBRIDO: cerebro na nuvem gratuita (Gemini), local so de reserva.
# O notebook vira so ouvido, voz e tela: leve, nao esquenta, nao pesa.
# Chave gratuita em aistudio.google.com/apikey, salva na variavel
# JARVIS_GEMINI_KEY. Sem chave ou sem internet, usa o Ollama local.
# ---------------------------------------------------------------------------
def _ler_chave(nome="JARVIS_GEMINI_KEY"):
    chave = os.environ.get(nome, "")
    if chave:
        return chave
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return winreg.QueryValueEx(k, nome)[0]
    except Exception:
        pass
    if nome != "JARVIS_GEMINI_KEY":
        return ""
    try:  # reserva: arquivo jarvis_chave.txt ao lado do Jarvis
        arq = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis_chave.txt")
        with open(arq, encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""

GEMINI_KEY = _ler_chave()
GEMINI_MODELO = os.environ.get("JARVIS_GEMINI_MODELO", "gemini-3.5-flash-lite")

def gemini_stream(mensagens):
    sistema = ""
    conteudos = []
    for m in mensagens:
        if m["role"] == "system":
            sistema += m["content"] + " "
        else:
            conteudos.append({"role": "model" if m["role"] == "assistant" else "user",
                              "parts": [{"text": m["content"]}]})
    corpo = json.dumps({
        "system_instruction": {"parts": [{"text": sistema}]},
        "contents": conteudos,
        "generationConfig": {"maxOutputTokens": 220, "temperature": 0.7},
    }).encode("utf-8")
    url = ("https://generativelanguage.googleapis.com/v1beta/models/%s:streamGenerateContent?alt=sse&key=%s"
           % (GEMINI_MODELO, GEMINI_KEY))
    req = urllib.request.Request(url, data=corpo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        for linha in r:
            linha = linha.decode("utf-8", "ignore").strip()
            if not linha.startswith("data:"):
                continue
            try:
                d = json.loads(linha[5:])
                for cand in d.get("candidates", []):
                    for parte in cand.get("content", {}).get("parts", []):
                        if parte.get("text"):
                            yield parte["text"]
            except Exception:
                continue


# V13: cerebros reservas gratuitos (Groq e OpenRouter, compativeis OpenAI).
def openai_stream(url, chave, modelo, mensagens):
    corpo = json.dumps({"model": modelo, "messages": mensagens, "stream": True,
                        "max_tokens": 220, "temperature": 0.7}).encode("utf-8")
    req = urllib.request.Request(url, data=corpo, headers={
        "Content-Type": "application/json", "Authorization": "Bearer " + chave})
    with urllib.request.urlopen(req, timeout=60) as r:
        for linha in r:
            linha = linha.decode("utf-8", "ignore").strip()
            if not linha.startswith("data:") or linha == "data: [DONE]":
                continue
            try:
                d = json.loads(linha[5:])
                pedaco = d["choices"][0]["delta"].get("content") or ""
                if pedaco:
                    yield pedaco
            except Exception:
                continue

def cerebro_stream(mensagens):
    global GEMINI_MODELO, GEMINI_KEY
    GEMINI_KEY = _ler_chave()  # V10: relê do Windows a cada pergunta
    if GEMINI_KEY:
        for modelo in [GEMINI_MODELO, "gemini-3.1-flash-lite", "gemini-3.6-flash"]:  # v18: rapido primeiro
            produziu = False
            try:
                GEMINI_MODELO = modelo
                for pedaco in gemini_stream(mensagens):
                    produziu = True
                    yield pedaco
                if produziu:
                    return
            except Exception as e:
                if produziu:
                    # Ja falou parte da resposta: nao recomeca em outro modelo,
                    # senao ele repete a frase do zero (defeito da v9).
                    ui("log", "sistema", "A nuvem cortou no meio da resposta.")
                    return
                ui("log", "sistema", "Nuvem %s falhou (%s), tentando outra..." % (modelo, str(e)[:80]))
                continue
    for nome, url, modelo in [
            ("JARVIS_GROQ_KEY", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
            ("JARVIS_OPENROUTER_KEY", "https://openrouter.ai/api/v1/chat/completions", "openrouter/free")]:
        chave = _ler_chave(nome)
        if not chave:
            continue
        produziu = False
        try:
            for pedaco in openai_stream(url, chave, modelo, mensagens):
                produziu = True
                yield pedaco
            if produziu:
                return
        except Exception as e:
            if produziu:
                return
            ui("log", "sistema", "Reserva %s falhou (%s)." % (nome, str(e)[:60]))
    garantir_ollama()
    yield from ollama_stream(mensagens)


def limpar(texto):
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.S)
    texto = re.sub(r"[*#`_>]", "", texto)
    return " ".join(texto.split())


def _tocar_mp3(caminho):
    import ctypes
    winmm = ctypes.windll.winmm
    winmm.mciSendStringW('open "%s" type mpegvideo alias jarvisvoz' % caminho, None, 0, None)
    winmm.mciSendStringW('play jarvisvoz wait', None, 0, None)
    winmm.mciSendStringW('close jarvisvoz', None, 0, None)

def falar(texto):
    ui("modo", "falando")
    try:
        import asyncio, tempfile
        import edge_tts
        caminho = os.path.join(tempfile.gettempdir(), "jarvis_fala.mp3")
        asyncio.run(edge_tts.Communicate(texto, "pt-BR-FranciscaNeural", rate="+4%").save(caminho))
        _tocar_mp3(caminho)
    except Exception:
        try:
            global fala
            if fala is None:
                from kokoro import KPipeline
                fala = KPipeline(lang_code="p", repo_id="hexgrad/Kokoro-82M")
            ini = True
            for _, _, a in fala(texto, voice=VOZ, speed=1.0):
                som = a.numpy() if hasattr(a, "numpy") else np.asarray(a)
                if ini:
                    som = np.concatenate([np.zeros(5000, dtype="float32"), som])
                    ini = False
                sd.play(som, int(24000 * TOM))
                sd.wait()
        except Exception as e:
            ui("log", "erro", "Nao consegui tocar o audio.")
    ui("modo", "pensando")



# V11: ouvido na nuvem (Gemini transcreve, entende sotaque e fala rapida);
# Whisper local so de reserva offline.
def transcrever_nuvem(audio16):
    import base64, io, wave
    chave = _ler_chave()
    if not chave:
        return None
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes((np.clip(audio16, -1, 1) * 32767).astype("<i2").tobytes())
    corpo = json.dumps({"contents": [{"parts": [
        {"text": "Transcreva exatamente o que a pessoa falou neste audio, em portugues do Brasil (pode ter trechos em ingles). Responda so com a transcricao, sem comentarios."},
        {"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(buf.getvalue()).decode()}},
    ]}]}).encode("utf-8")
    for modelo in ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.1-flash-lite"]:
        try:
            url = ("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s"
                   % (modelo, chave))
            req = urllib.request.Request(url, data=corpo, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                d = json.loads(r.read().decode("utf-8"))
            texto = d["candidates"][0]["content"]["parts"][0]["text"].strip()
            if texto:
                return texto
        except Exception:
            continue
    return None


def ouvir():
    q = queue.Queue()

    def cb(indata, frames, t, status):
        x = indata[:, 0].copy()
        estado["nivel"] = max(estado["nivel"], float(np.abs(x).max()))
        q.put(x)

    bloco = int(fs * 0.05)
    pre = deque(maxlen=6)
    gravado = []
    falando = False
    silencio = 0
    inicio = time.time()
    with sd.InputStream(device=MIC, channels=1, samplerate=fs, blocksize=bloco, callback=cb):
        while True:
            try:
                x = q.get(timeout=8.0 if not pre else 1.5)
            except queue.Empty:
                raise RuntimeError("O microfone não está entregando áudio. Feche outros programas que usem o microfone.")
            pico = float(np.abs(x).max())
            if not estado.get("segurando") and time.time() - inicio > 0.4:
                if falando:
                    break
                return ""
            if not falando:
                pre.append(x)
                if pico > LIMIAR_FALA:
                    falando = True
                    gravado = list(pre)
                elif time.time() - inicio > 8:
                    return ""
            else:
                gravado.append(x)
                silencio = 0 if pico > LIMIAR_FALA * 0.6 else silencio + 1
                if silencio >= 12 or len(gravado) > 200:
                    break
    ui("modo", "pensando")
    audio = np.concatenate(gravado)
    pico = float(np.max(np.abs(audio)))
    if pico > 0.01:
        audio = audio / pico * 0.9
    novo = int(len(audio) * 16000 / fs)
    audio16 = np.interp(np.linspace(0, len(audio) - 1, novo), np.arange(len(audio)), audio).astype("float32")
    texto = transcrever_nuvem(audio16)
    if texto:
        return texto
    segs, _ = ouvido.transcribe(audio16, language="pt", beam_size=1, initial_prompt=DICA,
                                condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs).strip()


def responder(msgs):
    fila = queue.Queue()
    partes = []
    primeira = [None]
    t0 = time.time()

    def locutor():
        while True:
            frase = fila.get()
            if frase is None:
                break
            ui("log", "jarvis", frase)
            falar(frase)

    th = threading.Thread(target=locutor, daemon=True)
    th.start()
    buffer = ""
    for pedaco in cerebro_stream(msgs):
        buffer += pedaco
        while True:
            m = re.match(r"\s*(.+?[.!?])\s+", buffer, re.S)
            if not m or len(m.group(1)) < 7:
                break
            frase = limpar(m.group(1))
            buffer = buffer[m.end():]
            if frase:
                if primeira[0] is None:
                    primeira[0] = time.time() - t0
                partes.append(frase)
                fila.put(frase)
    resto = limpar(buffer)
    if resto:
        if primeira[0] is None:
            primeira[0] = time.time() - t0
        partes.append(resto)
        fila.put(resto)
    fila.put(None)
    th.join()
    return " ".join(partes), primeira[0]


# ---------------------------------------------------------------------------
# COMANDOS PERMITIDOS
# Só o que está nesta lista pode ser executado por voz. A IA não executa nada:
# quem decide é este código, comparando o que você falou com as listas abaixo.
# Para liberar outro aplicativo, acrescente uma linha em APLICATIVOS.
# ---------------------------------------------------------------------------
APLICATIVOS = {
    "spotify": ("spotify:", "o Spotify"),
    "google chrome": ("chrome", "o Chrome"),
    "chrome": ("chrome", "o Chrome"),
    "edge": ("msedge", "o Edge"),
    "bloco de notas": ("notepad", "o Bloco de Notas"),
    "calculadora": ("calc", "a Calculadora"),
    "whatsapp": ("https://web.whatsapp.com", "o WhatsApp"),
    "youtube": ("https://www.youtube.com", "o YouTube"),
    "instagram": ("https://www.instagram.com", "o Instagram"),
    "marketplace": ("https://www.facebook.com/marketplace", "o Marketplace"),
}
VERBOS_ABRIR = {"abrir", "abre", "abra", "ligar", "liga", "ligue", "iniciar", "inicia", "inicie", "executar", "execute"}
VERBOS_TOCAR = {"tocar", "toca", "toque", "coloque", "coloca", "colocar", "ponha", "poe"}
TECLAS = {"tocar_pausar": 0xB3, "proxima": 0xB0, "anterior": 0xB1, "vol_mais": 0xAF, "vol_menos": 0xAE, "mudo": 0xAD}
DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]


def sem_acentos(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def apertar_tecla(nome, vezes=1):
    import ctypes
    vk = TECLAS[nome]
    for _ in range(vezes):
        ctypes.windll.user32.keybd_event(vk, 0, 1, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 3, 0)
        time.sleep(0.05)


def abrir_programa(alvo):
    if alvo.endswith(":") or alvo.startswith("http"):
        os.startfile(alvo)
    else:
        subprocess.Popen(["cmd", "/c", "start", "", alvo], creationflags=0x08000000)


def spotify_aberto():
    try:
        saida = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Spotify.exe"], capture_output=True,
                               text=True, creationflags=0x08000000).stdout
        return "Spotify.exe" in saida
    except Exception:
        return False


def tocar_spotify():
    if spotify_aberto():
        apertar_tecla("tocar_pausar")
    else:
        abrir_programa("spotify:")
        time.sleep(7)
        apertar_tecla("tocar_pausar")


def hora_falada():
    t = time.localtime()
    h, m = t.tm_hour, t.tm_min
    hs = "uma hora" if h == 1 else "%d horas" % h
    ms = "" if m == 0 else (" e 1 minuto" if m == 1 else " e %d minutos" % m)
    return "%s %s%s" % ("É" if h == 1 else "São", hs, ms)


def data_falada():
    t = time.localtime()
    return "Hoje é %s, %d de %s de %d" % (DIAS_SEMANA[t.tm_wday], t.tm_mday, MESES[t.tm_mon - 1], t.tm_year)


def interpretar(texto):
    n = " " + " ".join(re.sub(r"[^\w\s]", " ", sem_acentos(texto)).split()) + " "
    palavras = set(n.split())
    feitos, locais, acoes = [], [], []
    abrir = bool(palavras & VERBOS_ABRIR)
    tocar = bool(palavras & VERBOS_TOCAR)
    musica = bool(palavras & {"musica", "faixa", "som", "spotify"})
    curta = len(palavras) <= 4

    vistos = set()
    spotify_pedido = False
    for chave, (alvo, nome) in APLICATIVOS.items():
        if (" " + chave + " ") in n and (abrir or tocar) and alvo not in vistos:
            vistos.add(alvo)
            if alvo == "spotify:":
                spotify_pedido = True
            else:
                feitos.append("abrindo " + nome)
                acoes.append(lambda a=alvo: abrir_programa(a))
    if spotify_pedido:
        if tocar:
            feitos.append("abrindo o Spotify e dando play")
            acoes.append(tocar_spotify)
        else:
            feitos.append("abrindo o Spotify")
            acoes.append(lambda: abrir_programa("spotify:"))

    pausar = (bool(palavras & {"pausar", "pause", "pausa"}) and (musica or curta)) or \
             (bool(palavras & {"desligar", "desligue", "parar", "pare"}) and bool(palavras & {"musica", "faixa"}))
    continuar = bool(palavras & {"continuar", "continue", "retomar", "retome"}) and musica
    tocar_musica = tocar and bool(palavras & {"musica", "faixa"}) and not spotify_pedido
    if pausar or continuar or tocar_musica:
        feitos.append("pausando a música" if pausar else "tocando a música")
        acoes.append(lambda: apertar_tecla("tocar_pausar"))
    if palavras & {"proxima", "pular", "pule"} and (musica or curta):
        feitos.append("passando para a próxima música")
        acoes.append(lambda: apertar_tecla("proxima"))
    if palavras & {"anterior", "voltar", "volte"} and musica:
        feitos.append("voltando para a música anterior")
        acoes.append(lambda: apertar_tecla("anterior"))
    if "volume" in palavras:
        if palavras & {"aumentar", "aumente", "aumenta", "subir", "suba", "sobe", "mais"}:
            feitos.append("aumentando o volume")
            acoes.append(lambda: apertar_tecla("vol_mais", 5))
        elif palavras & {"diminuir", "diminua", "diminui", "baixar", "baixe", "abaixar", "abaixe", "menos"}:
            feitos.append("diminuindo o volume")
            acoes.append(lambda: apertar_tecla("vol_menos", 5))
    if palavras & {"silenciar", "silencie", "mudo"}:
        feitos.append("alternando o mudo")
        acoes.append(lambda: apertar_tecla("mudo"))

    padroes_hora = r"\bque horas?\b|\bhoras sao\b|\bhora certa\b"
    padroes_data = r"\bque dia\b|\bdata de hoje\b|\bdia da semana\b"
    if re.search(padroes_hora, n):
        locais.append(hora_falada())
    if re.search(padroes_data, n):
        locais.append(data_falada())

    resto = re.sub(padroes_hora + "|" + padroes_data, " ", n)
    precisa_ia = bool(re.search(r"\b(quem|qual|quais|como|quando|onde|porque|explique|explica|conte|fale|diga)\b"
                                r"|\bpor que\b|\bo que\b", resto))
    partes = []
    if feitos:
        frase = " e ".join(feitos)
        partes.append(frase[0].upper() + frase[1:] + ".")
    for l in locais:
        partes.append(l + ".")
    return {"feitos": feitos, "locais": locais, "acoes": acoes, "fala": " ".join(partes), "precisa_ia": precisa_ia}


def executar(acao):
    try:
        acao()
    except Exception as e:
        ui("log", "erro", "Não consegui executar o comando: %s" % str(e)[:140])


# ---------------------------------------------------------------------------
# MEMORIA
# As anotacoes ficam num arquivo de texto simples, na mesma pasta deste programa
# (jarvis_memoria.txt). Voce pode abrir e editar no Bloco de Notas quando quiser.
# Nada sai do computador. Nao peca para anotar senhas ou numeros de documentos.
# ---------------------------------------------------------------------------
ARQ_MEMORIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis_memoria.txt")


def ler_notas():
    try:
        with open(ARQ_MEMORIA, encoding="utf-8") as f:
            linhas = [l.strip() for l in f if l.strip()]
    except FileNotFoundError:
        return []
    notas = []
    for l in linhas:
        data, _, texto = l.partition(" | ")
        notas.append((data, texto if texto else data))
    return notas


def salvar_nota(texto):
    with open(ARQ_MEMORIA, "a", encoding="utf-8") as f:
        f.write("%s | %s\n" % (time.strftime("%d/%m/%Y"), texto))


def reescrever_notas(notas):
    with open(ARQ_MEMORIA, "w", encoding="utf-8") as f:
        for data, texto in notas:
            f.write("%s | %s\n" % (data, texto))


def notas_para_ia():
    notas = ler_notas()[-12:]
    if not notas:
        return ""
    txt = " ".join("(%s) %s." % (d[:5], t.rstrip(".")) for d, t in notas)
    return ("Anotações que o usuário pediu para você lembrar, use só quando fizer sentido e sem listar "
            "se não pedirem: " + txt[:1100] + " ")


def extrair_nota(texto):
    base = sem_acentos(texto)
    padroes = (r"\b(?:anota|anote|anotar|guarda|guarde|guardar|memoriza|memorize)\b(?:\s+(?:ai|isso|que|de))?\s*[:,]?\s*",
               r"\b(?:lembre|lembra|lembrar)\s+(?:de\s+)?que\b\s*[:,]?\s*")
    for p in padroes:
        m = re.search(p, base)
        if m:
            fonte = texto if len(texto) == len(base) else base
            nota = fonte[m.end():].strip(" .,:;")
            if len(nota.split()) >= 3:
                return nota
    return None


def memoria(texto, pendente):
    """Devolve (fala, novo_pendente). Se nao for um pedido de memoria, devolve (None, pendente)."""
    n = " " + " ".join(re.sub(r"[^\w\s]", " ", sem_acentos(texto)).split()) + " "
    if pendente == "apagar_tudo":
        if re.search(r"\b(sim|confirmo|pode|apague|apaga)\b", n):
            reescrever_notas([])
            return "Pronto. Apaguei todas as anotações.", None
        return "Tudo bem, não apaguei nada.", None
    if re.search(r"\bo que (?:voce )?(?:lembra|anotou|guardou|anotei|guardei)\b|\bminhas (?:anotacoes|notas)\b"
                 r"|\b(?:lista|ler|leia|le) (?:as )?(?:minhas )?(?:anotacoes|notas)\b", n):
        notas = ler_notas()
        if not notas:
            return "Voce ainda nao me pediu para anotar nada.", None
        ultimas = "; ".join(t.rstrip(".") for _, t in notas[-5:])
        return "Voce tem %d anotacoes. As últimas: %s." % (len(notas), ultimas), None
    verbo_apagar = re.search(r"\b(?:esquec\w+|apag\w+|delet\w+|limp\w+)\b", n)
    if verbo_apagar and re.search(r"\b(?:anotac\w+|notas?|memoria|anotei)\b", n):
        if re.search(r"\b(?:todas|tudo)\b", n):
            return "Quer mesmo que eu apague todas as anotações? Diga sim para confirmar.", "apagar_tudo"
        notas = ler_notas()
        if not notas:
            return "Não há anotações para apagar.", None
        reescrever_notas(notas[:-1])
        return "Feito. Esqueci a última anotação.", None
    nota = extrair_nota(texto)
    if nota:
        salvar_nota(nota)
        return "Anotado.", None
    return None, pendente



# ---------------------------------------------------------------------------
# NOVO NA V2: busca na internet, lembrete com timer e musica especifica
# ---------------------------------------------------------------------------
import urllib.parse as _up

def buscar_web(consulta):
    """Busca rapida no DuckDuckGo (sem chave). Devolve trechos curtos."""
    try:
        url = "https://html.duckduckgo.com/html/?q=" + _up.quote(consulta)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "ignore")
        trechos = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', html, re.S)
        limpos = []
        for t in trechos[:4]:
            t = re.sub(r"<[^>]+>", "", t)
            t = " ".join(t.split())
            if t:
                limpos.append(t[:220])
        if limpos:
            return " ".join(limpos)
    except Exception:
        pass
    try:
        url = "https://news.google.com/rss/search?q=" + _up.quote(consulta) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        xml = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "ignore")
        titulos = re.findall(r"<item>.*?<title>(.*?)</title>", xml, re.S)
        return ". ".join(t.strip() for t in titulos[:4])
    except Exception:
        return ""

GATILHOS_BUSCA = ("hoje", "noticia", "noticias", "preco", "cotacao", "dolar", "ganhou", "resultado", "jogo", "tempo", "clima", "chuva", "atualizado", "lancamento",
                  "bolsa", "ibovespa", "mercado", "bitcoin", "acao", "acoes", "valor", "dados reais")

def precisa_busca(texto):
    n = sem_acentos(texto)
    return any(g in n for g in GATILHOS_BUSCA)

def agendar_lembrete(texto):
    """'me lembra em 10 minutos de beber agua' -> timer em thread."""
    m = re.search(r"lembr\w* em (\d+)\s*(minuto|minutos|hora|horas)(?: de| para| pra)?\s*(.*)", sem_acentos(texto))
    if not m:
        return None
    qtd = int(m.group(1))
    segundos = qtd * (3600 if m.group(2).startswith("hora") else 60)
    tarefa = m.group(3).strip() or "seu lembrete"
    def _tocar():
        time.sleep(segundos)
        ui("log", "jarvis", "Lembrete: " + tarefa)
        falar("Joao, lembrete: " + tarefa)
    threading.Thread(target=_tocar, daemon=True).start()
    return "Lembrete marcado para daqui a %d %s." % (qtd, m.group(2))

def _tecla_vk(vk):
    import ctypes
    ctypes.windll.user32.keybd_event(vk, 0, 1, 0)
    ctypes.windll.user32.keybd_event(vk, 0, 3, 0)

def musica_especifica(texto):
    """'toca Hungria' -> busca limpa no Spotify e aperta Enter sozinho."""
    m = re.match(r"\s*(?:jarvis[, ]*)?(?:abre o spotify e )?(?:toca|toque|coloca|coloque|poe|ponha)\s+(.+)",
                 sem_acentos(texto))
    if not m:
        return None
    nome = m.group(1).strip(" .")
    nome = re.sub(r"^(a |o |uma )?(musica|faixa|som)( do| da| de)? ", "", nome)
    nome = re.sub(r"\s+(no|do|na) spotify$", "", nome).strip()
    if nome in ("", "musica", "uma musica", "o spotify", "spotify"):
        return None
    def _play():
        abrir_programa("spotify:search:" + _up.quote(nome))
        for espera in (4.0, 3.0):
            time.sleep(espera)
            try:
                import ctypes
                from ctypes import wintypes
                user32 = ctypes.windll.user32
                achou = []
                def _cb(hwnd, _):
                    if user32.IsWindowVisible(hwnd):
                        buf = ctypes.create_unicode_buffer(256)
                        user32.GetWindowTextW(hwnd, buf, 256)
                        if "spotify" in buf.value.lower():
                            achou.append(hwnd)
                    return True
                user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(_cb), 0)
                if not achou:
                    continue
                hwnd = achou[0]
                user32.ShowWindow(hwnd, 3)  # maximiza: posicao do play fica previsivel
                atual = user32.GetForegroundWindow()
                t_atual = user32.GetWindowThreadProcessId(atual, None)
                t_alvo = user32.GetWindowThreadProcessId(hwnd, None)
                user32.AttachThreadInput(t_atual, t_alvo, True)
                user32.SetForegroundWindow(hwnd)
                user32.BringWindowToTop(hwnd)
                user32.AttachThreadInput(t_atual, t_alvo, False)
                time.sleep(0.6)
                r = wintypes.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(r))
                x = int(r.left + (r.right - r.left) * 0.655)
                y = int(r.top + (r.bottom - r.top) * 0.415)
                user32.SetCursorPos(x, y)
                time.sleep(0.3)
                user32.mouse_event(0x0002, 0, 0, 0, 0)
                user32.mouse_event(0x0004, 0, 0, 0, 0)
                return
            except Exception:
                continue
        _tecla_vk(0x0D)
    threading.Thread(target=_play, daemon=True).start()
    return "Tocando %s no Spotify, Joao." % nome

# V14: acoes seguras ele executa; arriscadas ele pergunta antes, com o risco.
RISCO = [
    (r"\bdesligar? (o )?(notebook|computador|pc)\b", "desligar o notebook",
     "voce perde tudo que estiver aberto sem salvar",
     lambda: subprocess.Popen(["shutdown", "/s", "/t", "5"], creationflags=0x08000000)),
    (r"\breiniciar? (o )?(notebook|computador|pc)\b", "reiniciar o notebook",
     "os programas abertos fecham e o que nao foi salvo se perde",
     lambda: subprocess.Popen(["shutdown", "/r", "/t", "5"], creationflags=0x08000000)),
    (r"\b(fechar|fecha) tudo\b", "fechar todos os programas",
     "trabalho nao salvo pode se perder",
     lambda: subprocess.Popen(["powershell", "-NoProfile", "-Command",
        "Get-Process | Where-Object {$_.MainWindowTitle} | ForEach-Object {$_.CloseMainWindow()}"],
        creationflags=0x08000000)),
]
confirmacao_pendente = [None]

def acao_arriscada(texto):
    n = sem_acentos(texto)
    if confirmacao_pendente[0]:
        nome, fn = confirmacao_pendente[0]
        confirmacao_pendente[0] = None
        if re.search(r"\b(sim|certeza|pode|confirmo|vai|faz)\b", n):
            threading.Thread(target=fn, daemon=True).start()
            return "Confirmado, Joao. Executando: %s." % nome
        return "Cancelado, Joao. Nao fiz nada."
    for padrao, nome, risco, fn in RISCO:
        if re.search(padrao, n):
            confirmacao_pendente[0] = (nome, fn)
            return ("Joao, voce tem certeza que quer %s? O risco e: %s. "
                    "Se sim, fala: sim, tenho certeza." % (nome, risco))
    return None

def abrir_pasta(texto):
    n = sem_acentos(texto)
    pastas = {"downloads": "Downloads", "documentos": "Documents",
              "area de trabalho": "Desktop", "desktop": "Desktop",
              "imagens": "Pictures", "musicas": "Music", "openjarvis": "OpenJarvis"}
    for chave, pasta in pastas.items():
        if re.search(r"\b(abre|abrir|abra)\b.*\b" + chave + r"\b", n):
            caminho = os.path.join(os.path.expanduser("~"), pasta)
            threading.Thread(target=lambda c=caminho: os.startfile(c), daemon=True).start()
            return "Abrindo a pasta %s, Joao." % chave
    if re.search(r"\b(bloquear|bloqueia|travar|trava) (a )?tela\b", n):
        threading.Thread(target=lambda: __import__("ctypes").windll.user32.LockWorkStation(),
                         daemon=True).start()
        return "Bloqueando a tela, Joao."
    return None


# ---------------------------------------------------------------------------
# V5: garante o Ollama ligado + saude do computador
# ---------------------------------------------------------------------------
def garantir_ollama():
    for tentativa in range(30):
        try:
            urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2)
            return True
        except Exception:
            if tentativa == 0:
                try:
                    subprocess.Popen(["ollama", "serve"], creationflags=0x08000000)
                except Exception:
                    pass
            time.sleep(2)
    return False

def _ps(comando):
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", comando],
                           capture_output=True, text=True, timeout=20, creationflags=0x08000000)
        return r.stdout.strip()
    except Exception:
        return ""

def saude_pc(texto):
    n = sem_acentos(texto)
    if "bateria" in n:
        saida = _ps("(Get-CimInstance Win32_Battery).EstimatedChargeRemaining")
        status = _ps("(Get-CimInstance Win32_Battery).BatteryStatus")
        if saida:
            carregando = "carregando" if status.strip() in ("2", "6", "7", "8", "9") else "na bateria"
            return "Bateria em %s por cento, %s, Joao." % (saida.splitlines()[0], carregando)
        return "Nao consegui ler a bateria agora, Joao."
    if any(p in n for p in ("saude do computador", "saude do pc", "saude do notebook", "como esta o computador", "como ta o computador")):
        ram = _ps("[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,1)")
        total = _ps("[math]::Round((Get-CimInstance Win32_OperatingSystem).TotalVisibleMemorySize/1MB,1)")
        cpu = _ps("(Get-CimInstance Win32_Processor).LoadPercentage")
        disco = _ps("[math]::Round((Get-PSDrive C).Free/1GB)")
        bat = _ps("(Get-CimInstance Win32_Battery).EstimatedChargeRemaining")
        return ("Saude do notebook: processador em %s por cento, memoria livre %s de %s giga, "
                "disco com %s giga livres e bateria em %s por cento."
                % (cpu.splitlines()[0] if cpu else "?", ram.splitlines()[0] if ram else "?",
                   total.splitlines()[0] if total else "?", disco.splitlines()[0] if disco else "?",
                   bat.splitlines()[0] if bat else "?"))
    if any(p in n for p in ("abre junto", "inicia junto", "inicializacao", "ligar o notebook", "junto com o windows")):
        saida = _ps("Get-CimInstance Win32_StartupCommand | Select-Object -ExpandProperty Name")
        nomes = [l.strip() for l in saida.splitlines() if l.strip()]
        if nomes:
            return "Abrem junto com o Windows: " + ", ".join(nomes[:10]) + "."
        return "Nao achei programas de inicializacao, Joao."
    if "memoria" in n and any(p in n for p in ("quanto", "como", "livre", "usando")):
        ram = _ps("[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB,1)")
        return "Memoria livre agora: %s giga, Joao." % (ram.splitlines()[0] if ram else "?")
    if "disco" in n or "espaco" in n:
        disco = _ps("[math]::Round((Get-PSDrive C).Free/1GB)")
        return "Disco C com %s giga livres, Joao." % (disco.splitlines()[0] if disco else "?")
    return None



def auto_atualizar():
    """Baixa assistente_hud.py novo do endereco em jarvis_update_url.txt."""
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(base, "jarvis_update_url.txt"), encoding="utf-8") as f:
            url = f.read().strip()
        if not url.startswith("http"):
            return
        with urllib.request.urlopen(url, timeout=15) as r:
            novo = r.read().decode("utf-8")
        atual = open(os.path.join(base, "assistente_hud.py"), encoding="utf-8").read()
        if novo.strip() and novo != atual and "def ouvir" in novo:
            with open(os.path.join(base, "assistente_hud.py"), "w", encoding="utf-8") as f:
                f.write(novo)
            ui("log", "sistema", "Jarvis atualizado sozinho. Reinicie para usar a versao nova.")
    except Exception:
        pass

def trabalhador():
    threading.Thread(target=auto_atualizar, daemon=True).start()
    t_ini = time.time()
    erro_aquecer = []

    def aquecer():
        if GEMINI_KEY:
            return
        try:
            for _ in ollama_stream([{"role": "system", "content": SISTEMA}, {"role": "user", "content": "ok"}]):
                pass
        except Exception as e:
            erro_aquecer.append(e)

    if not GEMINI_KEY:
        garantir_ollama()
    th = threading.Thread(target=aquecer, daemon=True)
    th.start()
    try:
        carregar()
        ui("status", "Aquecendo o modelo...")
        th.join()
        if erro_aquecer:
            raise erro_aquecer[0]
    except Exception as e:
        ui("log", "erro", "Não consegui iniciar: %s" % str(e)[:200])
        ui("modo", "erro")
        return
    ui("log", "sistema", "Pronto em %.0f s. Cerebro: %s." % (time.time() - t_ini, "nuvem (Gemini)" if GEMINI_KEY else "local (Ollama)"))
    historico = []
    pendente = None
    ui("log", "jarvis", saudacao())
    falar(saudacao())
    while True:
        ui("modo", "espera")
        gatilho.wait()
        gatilho.clear()
        try:
            ui("modo", "ouvindo")
            t0 = time.time()
            pergunta = ouvir()
            t1 = time.time()
            if not pergunta:
                ui("log", "sistema", "Não ouvi nada. Fale mais perto do microfone.")
                continue
            ui("log", "voce", pergunta)
            palavras = set(re.findall(r"\w+", pergunta.lower()))
            if len(pergunta.split()) <= 5 and {"tchau", "sair", "sai", "encerrar"} & palavras:
                ui("log", "jarvis", "Até logo.")
                falar("Até logo.")
                ui("fechar")
                return
            fala_mem, pendente = memoria(pergunta, pendente)
            if fala_mem:
                ui("log", "jarvis", fala_mem)
                falar(fala_mem)
                continue
            fala_saude = saude_pc(pergunta)
            if fala_saude:
                ui("log", "jarvis", fala_saude)
                falar(fala_saude)
                continue
            fala_lembrete = agendar_lembrete(pergunta)
            if fala_lembrete:
                ui("log", "jarvis", fala_lembrete)
                falar(fala_lembrete)
                continue
            fala_risco = acao_arriscada(pergunta)
            if fala_risco:
                ui("log", "jarvis", fala_risco)
                falar(fala_risco)
                continue
            fala_pasta = abrir_pasta(pergunta)
            if fala_pasta:
                ui("log", "jarvis", fala_pasta)
                falar(fala_pasta)
                continue
            fala_musica = musica_especifica(pergunta)
            if fala_musica:
                ui("log", "jarvis", fala_musica)
                falar(fala_musica)
                continue
            comando = interpretar(pergunta)
            texto_para_ia = pergunta
            if comando["feitos"] or comando["locais"]:
                for acao in comando["acoes"]:
                    threading.Thread(target=executar, args=(acao,), daemon=True).start()
                ui("log", "jarvis", comando["fala"])
                falar(comando["fala"])
                if not comando["precisa_ia"]:
                    ui("log", "sistema", "Comando executado direto, sem usar a IA. Entender você: %.0f s." % (t1 - t0))
                    continue
                texto_para_ia = "[O sistema já executou: %s.] %s" % (", ".join(comando["feitos"] + comando["locais"]), pergunta)
            ui("modo", "pensando")
            contexto = ""
            if precisa_busca(pergunta):
                achado = buscar_web(pergunta)
                if achado:
                    contexto = (" Informacao atual da internet: " + achado + " Responda direto com esses fatos, em ate tres frases, sem devolver pergunta.")
            msgs = [{"role": "system", "content": SISTEMA + " " + notas_para_ia() + agora_texto() + contexto}] + historico[-4:] + [{"role": "user", "content": texto_para_ia}]
            resposta, primeira = responder(msgs)
            ui("log", "sistema", "Entender você: %.0f s. Primeira frase pronta em: %.0f s." % (t1 - t0, primeira or 0))
            historico += [{"role": "user", "content": pergunta}, {"role": "assistant", "content": resposta}]
        except Exception as e:
            ui("log", "erro", "Deu um erro aqui, Joao. Tenta de novo em alguns segundos.")


STATUS = {
    "carregando": "Carregando os modelos de voz...",
    "espera": "Pronto. Segure o espaço e fale.",
    "ouvindo": "Ouvindo...",
    "pensando": "Pensando...",
    "falando": "Falando...",
    "erro": "Algo deu errado. Veja a conversa.",
}
VELOCIDADE = {"carregando": 60, "espera": 18, "ouvindo": 12, "pensando": 240, "falando": 70, "erro": 0}


class HUD:
    def __init__(self, root):
        self.root = root
        self.s = max(1.0, root.winfo_fpixels("1i") / 96.0)
        s = self.s
        root.title("Jarvis")
        root.configure(bg=FUNDO)
        root.geometry("%dx%d" % (int(980 * s), int(780 * s)))  # v23 layout centro
        root.minsize(int(900 * s), int(620 * s))
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        # v23 layout novo: nucleo no centro, conversa embaixo
        root.columnconfigure(0, weight=1)
        topo = tk.Frame(root, bg=FUNDO)
        topo.grid(row=0, column=0, sticky="ew", padx=int(30*s), pady=(int(16*s),0))
        tk.Label(topo, text="J A R V I S", font=("Bahnschrift", 42, "bold"), fg=GELO, bg=FUNDO).pack(side="left")
        self.relogio = tk.Label(topo, text="", font=("Bahnschrift", 13), fg=TENUE, bg=FUNDO)
        self.relogio.pack(side="right")
        centro = tk.Frame(root, bg=FUNDO)
        centro.grid(row=1, column=0)
        self.tam = int(420 * s)
        self.canvas = tk.Canvas(centro, width=self.tam, height=self.tam, bg=FUNDO, highlightthickness=0)
        self.canvas.pack()
        self.status = tk.Label(centro, text=STATUS["carregando"], font=("Bahnschrift", 14), fg=CIANO, bg=FUNDO)
        self.status.pack(pady=(0, int(8*s)))
        self.botao = tk.Button(centro, text="●  SEGURE PARA FALAR", font=("Bahnschrift", 14, "bold"),
                               fg=FUNDO, bg=CIANO, activebackground=GELO, activeforeground=FUNDO,
                               relief="flat", bd=0, padx=int(44*s), pady=int(10*s), takefocus=0, cursor="hand2")
        self.botao.pack()
        tk.Label(centro, text="PYTHON   •   INGLÊS   •   RESUMO DO DIA   •   MÚSICA", font=("Bahnschrift", 12, "bold"), fg=TENUE, bg=FUNDO).pack(pady=(int(12*s),0))
        dire = tk.Frame(root, bg=FUNDO)
        dire.grid(row=2, column=0, sticky="ew", padx=int(30*s), pady=(int(14*s), int(18*s)))
        self.log = tk.Text(dire, bg=PAINEL, fg=GELO, font=("Segoe UI", 13), wrap="word", bd=0, height=5,
                           highlightthickness=1, highlightbackground=AZUL_ESCURO, highlightcolor=AZUL_ESCURO,
                           padx=int(18*s), pady=int(12*s), state="disabled", cursor="arrow", takefocus=0, spacing3=int(4*s))
        self.log.pack(fill="x")
        self.log.tag_configure("rot_voce", foreground=TENUE)
        self.log.tag_configure("txt_voce", foreground=GELO)
        self.log.tag_configure("rot_jarvis", foreground=CIANO, font=("Segoe UI", 13, "bold"))
        self.log.tag_configure("txt_jarvis", foreground=CIANO)
        self.log.tag_configure("sistema", foreground="#3D5A73", font=("Segoe UI", 10))
        self.log.tag_configure("erro", foreground=ALERTA)
        self.vazio = True
        self.ultimo = None

        self.t0 = time.time()
        self.ult = self.t0
        self.ang = 0.0
        self.lvl = 0.0
        self.modo_ant = None
        self.criar_itens()

        root.bind_all("<KeyPress-space>", lambda e: self.apertou())
        root.bind_all("<KeyRelease-space>", lambda e: self.soltou())
        root.bind_all("<Escape>", lambda e: self.fechar())
        root.protocol("WM_DELETE_WINDOW", self.fechar)
        self.canvas.bind("<ButtonPress-1>", lambda e: self.apertou())
        self.canvas.bind("<ButtonRelease-1>", lambda e: self.soltou())
        self.botao.bind("<ButtonPress-1>", lambda e: self.apertou())
        self.botao.bind("<ButtonRelease-1>", lambda e: self.soltou())
        self.loop()

    def criar_itens(self):
        c = self.canvas
        s = self.s
        self.cx = self.tam / 2.0
        w1 = max(1, int(1 * s))
        self.circ(c.create_oval(0, 0, 0, 0, outline=AZUL_ESCURO, width=w1), 172 * s)
        self.halo = c.create_oval(0, 0, 0, 0, outline=CIANO, width=w1)
        self.arcos_ext = [c.create_arc(0, 0, 0, 0, start=0, extent=70, style="arc", outline=CIANO,
                                       width=max(2, int(5 * s))) for _ in range(3)]
        self.arcos_int = [c.create_arc(0, 0, 0, 0, start=0, extent=100, style="arc", outline=AZUL,
                                       width=max(1, int(2 * s))) for _ in range(2)]
        self.nucleo = c.create_oval(0, 0, 0, 0, fill=FUNDO, outline=CIANO, width=max(2, int(3 * s)))
        self.ponto = c.create_oval(0, 0, 0, 0, fill=GELO, outline="")
        self.marcas = [c.create_line(0, 0, 0, 0, fill=AZUL, width=w1) for _ in range(144)]
        self.brilhos = [c.create_oval(0, 0, 0, 0, outline="#1B1440", width=max(2, int(10 * s))) for _ in range(3)]
        self.particulas = []
        import random as _rnd
        for _ in range(170):  # v18 design ultra
            self.particulas.append([c.create_oval(0, 0, 0, 0, fill=CIANO, outline=""),
                                    _rnd.uniform(120, 205), _rnd.uniform(0, 360),
                                    _rnd.uniform(4, 26), _rnd.uniform(1.2, 3.2)])
        self.barras = [c.create_rectangle(0, 0, 0, 0, fill=CIANO, outline="") for _ in range(36)]

    def circ(self, item, r):
        self.canvas.coords(item, self.cx - r, self.cx - r, self.cx + r, self.cx + r)
        return item

    def escrever(self, quem, texto):
        self.log.config(state="normal")
        if quem == "jarvis":
            if self.ultimo != "jarvis":
                if not self.vazio:
                    self.log.insert("end", "\n\n")
                self.log.insert("end", "Jarvis  ", "rot_jarvis")
            else:
                self.log.insert("end", " ")
            self.log.insert("end", texto, "txt_jarvis")
        elif quem == "voce":
            if not self.vazio:
                self.log.insert("end", "\n\n")
            self.log.insert("end", "Você  ", "rot_voce")
            self.log.insert("end", texto, "txt_voce")
        else:
            if not self.vazio:
                self.log.insert("end", "\n\n")
            self.log.insert("end", texto, quem)
        self.vazio = False
        self.ultimo = quem
        self.log.see("end")
        self.log.config(state="disabled")

    def drenar_fila(self):
        while True:
            try:
                msg = ui_q.get_nowait()
            except queue.Empty:
                break
            tipo = msg[0]
            if tipo == "modo":
                estado["modo"] = msg[1]
                self.status.config(text=STATUS.get(msg[1], ""), fg=ALERTA if msg[1] == "erro" else TENUE)
            elif tipo == "status":
                self.status.config(text=msg[1])
            elif tipo == "log":
                self.escrever(msg[1], msg[2])
            elif tipo == "fechar":
                self.fechar()

    def desenhar(self):
        agora = time.time()
        t = agora - self.t0
        dt = agora - self.ult
        self.ult = agora
        modo = estado["modo"]
        s = self.s
        bruto = min(1.0, estado["nivel"] * 3.0)
        estado["nivel"] = 0.0
        self.lvl = max(bruto, self.lvl * 0.88)
        if modo == "ouvindo":
            self.status.config(text="Ouvindo...  nível %d%%" % int(self.lvl * 100))
        self.ang = (self.ang + VELOCIDADE.get(modo, 18) * dt) % 360

        if modo == "erro":
            cor = ALERTA
        elif modo in ("carregando", "espera"):
            cor = AZUL
        else:
            cor = CIANO
        cor_ext = GELO if modo == "pensando" else cor

        if modo != self.modo_ant:
            self.modo_ant = modo
            self.canvas.itemconfig(self.halo, outline=cor)
            self.canvas.itemconfig(self.nucleo, outline=cor)
            for a in self.arcos_ext:
                self.canvas.itemconfig(a, outline=cor_ext)
            for m in self.marcas:
                self.canvas.itemconfig(m, fill=AZUL if modo != "erro" else ALERTA)

        if modo == "ouvindo":
            r_halo = 62 + 90 * self.lvl
        elif modo == "falando":
            r_halo = 72 + 20 * (0.5 + 0.5 * math.sin(t * 9)) + 8 * math.sin(t * 5.3)
        elif modo == "pensando":
            r_halo = 66 + 8 * math.sin(t * 6)
        else:
            r_halo = 64 + 5 * math.sin(t * 1.6)
        self.circ(self.halo, r_halo * s)

        r_nucleo = 30 + (14 * self.lvl if modo == "ouvindo" else 0) + 3 * math.sin(t * 3)
        self.circ(self.nucleo, r_nucleo * s)
        self.circ(self.ponto, (7 + 6 * self.lvl) * s)

        for i, a in enumerate(self.arcos_ext):
            if modo == "falando":
                ext = 60 + 45 * abs(math.sin(t * 6 + i))
            elif modo == "ouvindo":
                ext = 30 + 120 * self.lvl
            elif modo == "pensando":
                ext = 40
            else:
                ext = 70
            self.circ(a, 142 * s)
            self.canvas.itemconfig(a, start=self.ang + i * 120, extent=ext)
        for i, a in enumerate(self.arcos_int):
            self.circ(a, 112 * s)
            self.canvas.itemconfig(a, start=-self.ang * 1.4 + i * 180, extent=100)

        self.relogio.config(text="%s, %s  •  %s" % (DIAS_SEMANA[time.localtime().tm_wday], time.strftime("%d/%m"), time.strftime("%H:%M:%S")))
        pulso = 1.0 + (0.10 * self.lvl if modo == "ouvindo" else 0.04 * math.sin(t * 2.2))
        for j, b in enumerate(self.brilhos):
            self.circ(b, (95 + j * 42) * s * pulso)
        for item, raio, ang0, vel, tam_p in self.particulas:
            a = math.radians(ang0 + t * vel * (3.0 if modo == "pensando" else 1.0))
            px = self.cx + raio * s * pulso * math.cos(a)
            py = self.cx + raio * s * pulso * math.sin(a)
            r = tam_p * s * (1.6 if modo in ("ouvindo", "falando") else 1.0)
            self.canvas.coords(item, px - r, py - r, px + r, py + r)
        base_y = self.tam - 26 * s
        larg = self.tam / 36.0
        for i, barra in enumerate(self.barras):
            if modo == "ouvindo":
                h = (6 + 64 * self.lvl * abs(math.sin(t * 11 + i * 0.7))) * s
            elif modo == "falando":
                h = (6 + 46 * abs(math.sin(t * 8 + i * 0.55))) * s
            elif modo == "pensando":
                h = (6 + 26 * abs(math.sin(t * 5 + i * 0.4))) * s
            else:
                h = (5 + 9 * abs(math.sin(t * 1.8 + i * 0.35))) * s
            x = i * larg + 3 * s
            self.canvas.coords(barra, x, base_y - h, x + larg - 6 * s, base_y)
            self.canvas.itemconfig(barra, fill=ALERTA if modo == "erro" else (CIANO if i % 3 else AZUL))
        for i, m in enumerate(self.marcas):
            ang = math.radians(i * (360.0 / 96) + self.ang * 0.15)
            r1 = 186 * s
            r2 = (199 if i % 8 == 0 else 192) * s
            ca, sa = math.cos(ang), math.sin(ang)
            self.canvas.coords(m, self.cx + r1 * ca, self.cx + r1 * sa, self.cx + r2 * ca, self.cx + r2 * sa)

    def loop(self):
        try:
            self.drenar_fila()
            self.desenhar()
        except tk.TclError:
            return
        self.root.after(24, self.loop)

    def apertou(self):
        estado["segurando"] = True
        if estado["modo"] == "espera":
            gatilho.set()

    def soltou(self):
        estado["segurando"] = False

    def fechar(self):
        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)


def principal():
    root = tk.Tk()
    HUD(root)
    threading.Thread(target=trabalhador, daemon=True).start()
    root.mainloop()


if __name__ == "__main__":
    principal()
