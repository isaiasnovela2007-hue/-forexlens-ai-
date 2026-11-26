import os
import base64
from flask import Flask, request, jsonify
from flask_cors import CORS
from openai import OpenAI

app = Flask(__name__)
CORS(app)  # For production, restrict origins to your hosted website.

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

@app.get("/")
def home():
    return "ForexLens AI API is running"

@app.post("/analyze")
def analyze():
    uploaded = request.files.get("image")
    pair = request.form.get("pair", "Forex")
    timeframe = request.form.get("timeframe", "H1")

    if not uploaded:
        return jsonify({"error": "Envie uma imagem do gráfico."}), 400

    mime = uploaded.mimetype or "image/jpeg"
    if mime not in ("image/jpeg", "image/png", "image/webp"):
        return jsonify({"error": "Formato não suportado. Use JPG, PNG ou WEBP."}), 400

    raw = uploaded.read()
    if len(raw) > 12 * 1024 * 1024:
        return jsonify({"error": "A imagem deve ter menos de 12 MB."}), 413

    encoded = base64.b64encode(raw).decode("utf-8")
    data_url = f"data:{mime};base64,{encoded}"

    prompt = f"""Analisa esta captura de gráfico de Forex.
Ativo: {pair}. Timeframe: {timeframe}.
Responde em português, com:
1. O que consegues observar (sem inventar valores ilegíveis)
2. Tendência/estrutura provável
3. Suportes e resistências aproximados, se visíveis
4. Cenário bullish e bearish, com condições de confirmação
5. Riscos e dados que faltam.
Não afirmes certeza, não prometas lucro e não apresentes a análise como aconselhamento financeiro.
Se a imagem estiver ilegível, diz isso claramente."""

    try:
        response = client.responses.create(
            model=os.environ.get("OPENAI_MODEL", "gpt-5.5"),
            input=[{
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt},
                    {"type": "input_image", "image_url": data_url}
                ]
            }]
        )
        return jsonify({"analysis": response.output_text})
    except Exception as exc:
        app.logger.exception("Erro na análise")
        return jsonify({"error": "Falha ao analisar. Verifique a API key, saldo e configuração do servidor."}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
