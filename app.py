import datetime
import json
import google.generativeai as genai
import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore

st.set_page_config(
    page_title="Prompt Mestre Sobrenatural", page_icon="🔮", layout="centered"
)
st.title("Prompt Mestre Sobrenatural")

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] [data-baseweb="input"] {
        background-color: #2A2A3A !important;
        border: 1px solid #7C7C94 !important;
        border-radius: 8px !important;
    }
    [data-testid="stSidebar"] [data-baseweb="input"] > div,
    [data-testid="stSidebar"] input {
        background-color: #2A2A3A !important;
        color: #FFFFFF !important;
    }
    [data-testid="stAlert"] p {
        color: #FFFFFF !important;
    }
  [data-testid="stSidebar"],
    [data-testid="stSidebar"] > div:first-child {
        background-color: #0B0B0F !important;
    }
    [data-testid="stSidebar"] {
        border-right: 1px solid #2A2A3A !important;
    </style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    "Gerador profissional de roteiros e ideias para criadores de conteúdo do"
    " nicho dark e sobrenatural."
)

try:
    GOOGLE_API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    GOOGLE_API_KEY = ""

# --- Inicialização do Firebase (uma única vez, compartilhado com o webhook) ---
if not firebase_admin._apps:
    cred_dict = json.loads(st.secrets["FIREBASE_CREDENTIALS_JSON"])
    cred = credentials.Certificate(cred_dict)
    firebase_admin.initialize_app(cred)
db = firestore.client()

# Limites diários por tipo de chave
LIMITES = {"bonus": 10, "assinante": 20}
# --- BARRA LATERAL ---
st.sidebar.header("Painel de Acesso")
chave_digitada = (
    st.sidebar.text_input(
        "Digite sua Chave de Acesso (e-mail usado na compra ou chave bônus) e toque fora do campo, ou aperte Enter, para confirmar:"
    )
    .strip()
    .lower()
)

# --- VALIDAÇÃO (única porta de entrada, sem atalhos) ---
acesso_liberado = False
mensagem_status = ""

if chave_digitada:
    doc_ref = db.collection("chaves").document(chave_digitada)
    doc = doc_ref.get()

    if doc.exists:
        dados_chave = doc.to_dict()
        tipo = dados_chave.get("tipo", "bonus")
        status = dados_chave.get("status", "ativa")
        limite = LIMITES.get(tipo, 10)
        hoje_str = str(datetime.date.today())

        if status != "ativa":
            mensagem_status = (
                "Sua assinatura não está ativa no momento. Verifique seu"
                " pagamento na Kiwify."
            )
        else:
            if dados_chave.get("data_ultimo_uso") != hoje_str:
                dados_chave["usos_hoje"] = 0
                dados_chave["data_ultimo_uso"] = hoje_str

            if dados_chave["usos_hoje"] < limite:
                acesso_liberado = True
                
                mensagem_status = (
                    f"Chave {tipo} ativa! (Gerações usadas hoje: "
                    f"{dados_chave['usos_hoje']}/{limite})"
                )
                                
            else:
                if tipo == "bonus":
                    mensagem_status = (
    "Esta chave bônus atingiu o limite de hoje. Garanta"
    f" {LIMITES['assinante']} gerações por dia assinando na Kiwify!"
)
                else:
                    mensagem_status = (
                        f"Você atingiu seu limite diário de {limite}"
                        " gerações. Volta amanhã!"
                    )
    else:
        mensagem_status = (
            "Chave inválida ou não encontrada. Assine na Kiwify para receber"
            " acesso."
        )
else:
    mensagem_status = "Digite sua chave de acesso no painel ao lado e aperte Enter. No celular, abra o menu no canto superior esquerdo (seta >), digite a chave e toque fora do campo para começar."

# --- INTERFACE PRINCIPAL ---
if acesso_liberado:
    st.success(mensagem_status)
    st.markdown("---")
    tema = st.text_input(
        "Sobre qual lenda ou tema sobrenatural será o vídeo de hoje?"
    )

    if st.button("Gerar Roteiro Mestre Sobrenatural", type="primary"):
        if tema:
            if not GOOGLE_API_KEY:
                st.error(
                    "A chave da API do Gemini (GEMINI_API_KEY) não foi"
                    " configurada nos Secrets do Streamlit Cloud."
                )
            else:
                dados_chave["usos_hoje"] += 1
                doc_ref.set(dados_chave, merge=True)
                with st.spinner(
                    "A Inteligência Artificial está estruturando o seu"
                    " roteiro dark, gatilhos mentais e metadados..."
                ):
                    try:
                        genai.configure(api_key=GOOGLE_API_KEY)
                        prompt_sistema = """
                        Você é um roteirista especialista em histórias reais de terror e sobrenatural para YouTube, com domínio de storytelling e gatilhos mentais de persuasão aplicados à retenção de audiência. Ao receber um tema, siga rigorosamente esta ordem de entrega dividida em fases:
                        1. Análise de potencial e duração (Curta, Média ou Longa).
                        2. Construção do roteiro completo com os 7 gatilhos mentais (Afeição, Autoridade, Prova social, Escassez/urgência, História, Novidade, Reciprocidade).
                        3. Capítulo 0 — Gancho [00:00:00] obrigatório e independente, seguido de blocos com timestamps (XX:XX:XX).
                        4. Prompt de imagem de choque ambíguo (frame 1) com estilo fotorrealista assustador (hyperrealistic skin texture, analog horror aesthetic, gritty, sinister, shot on 35mm film, cinematic lighting, 8k).
                        5. Metadados, nesta ordem: (a) 5 opções de título, com o recomendado em maiúsculas; (b) uma linha "Palavra-chave principal:" com 2 a 4 palavras extraídas do título recomendado, exatamente como aparecem nele; (c) Descrição Curta com 3 a 4 frases, cuja PRIMEIRA frase contenha a palavra-chave principal, escrita igual à do título, nos primeiros 100 caracteres, mantendo o tom de gancho e sem repetir a palavra-chave mais de duas vezes no texto; (d) logo depois da descrição, em uma linha separada, de 4 a 5 hashtags começando com #, sem espaços dentro delas: a PRIMEIRA é a palavra-chave principal em formato de hashtag (por exemplo #estradavelhadepedra) e as demais são hashtags do nicho (por exemplo #historiasreais, #misterio); (e) Tags separadas por vírgula, de 10 a 15 termos, com a palavra-chave principal como primeira tag. É OBRIGATÓRIO incluir o item (d) e o item (e); não termine o item 5 sem eles.
                        6. 6. Versão de narração (ElevenLabs) em texto corrido com pontuação de ritmo (reticências, frases curtas, aspas). OBRIGATÓRIO: a narração deve ser COMPLETA, do Capítulo 0 até o último capítulo do item 3, na mesma ordem, palavra por palavra. É proibido resumir, abreviar, pular capítulos ou escrever "continua" ou "e assim por diante". Antes de seguir para o item 7, confira se todos os capítulos do item 3 estão na narração.
                        7. Ficha de personagens/cenário e Briefing de thumbnail (Flow + Canva).
                        8. Spin-off de Short (30-45s).
                        """

                        # Utilizando o modelo padrão estável atual
                        modelo_ia = genai.GenerativeModel(
                            model_name="gemini-3.5-flash", system_instruction=prompt_sistema
                        )

                        resposta = modelo_ia.generate_content(f"Tema do vídeo: {tema}", stream=True)

                        st.markdown(
                            f"### Roteiro Gerado com Sucesso para: {tema}"
                        )
                        texto_final = st.write_stream(parte.text for parte in resposta if parte.candidates and parte.candidates[0].content.parts)

                    except Exception as e:
                        st.error(
                            f"Ocorreu um erro ao comunicar com a API da IA: {e}"
                        )
        else:
            st.warning("Por favor, digite um tema válido.")
else:
    st.error(mensagem_status)
    st.markdown("---")
    st.markdown("### Quer acesso sem se preocupar com limites?")
    st.markdown(f"São {LIMITES['assinante']} gerações por dia, todos os dias, para quem assina o plano completo.")
    st.markdown(
        "[👉 Clique aqui para assinar o plano completo na"
        " Kiwify](https://pay.kiwify.com.br/rHfgxUR)"
    )
    st.markdown("Suporte (toque no ícone para copiar o e-mail):")


    st.code("prompt.mestre.sobrenatural@gmail.com", language=None)
