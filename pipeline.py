"""
pipeline.py
-----------
Lógica do seu pipeline. Troque o conteúdo do run() para cada projeto.
"""

from datetime import datetime


def run():
    agora = datetime.now()
    hora = agora.strftime("%H:%M")
    data = agora.strftime("%d de %B de %Y")

    # Meses em português
    meses = {
        "January": "janeiro", "February": "fevereiro", "March": "março",
        "April": "abril", "May": "maio", "June": "junho",
        "July": "julho", "August": "agosto", "September": "setembro",
        "October": "outubro", "November": "novembro", "December": "dezembro"
    }
    for en, pt in meses.items():
        data = data.replace(en, pt)

    mensagem = f"Mensagem: são {hora} de {data}"
    print(mensagem)
    return mensagem


if __name__ == "__main__":
    run()
