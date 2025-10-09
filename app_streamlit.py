# app_streamlit.py
# Interface Streamlit para o script original doc_pdf.py

import streamlit as st
import subprocess
import tempfile
import os
import io
import shutil
import base64
from pathlib import Path
import re

st.set_page_config(page_title="Conversor DOC/PDF", page_icon="📄", layout="centered")

st.title("📄 Conversor e Organizador de Documentos")
st.write("Siga os 3 passos para processar seus documentos.")
st.divider()


# --- PASSO 1: ESCOLHER A OPERAÇÃO ---
st.subheader("1. Escolha a operação desejada")
opcoes = {
    "1. Converter Word → PDFs Individuais e Compactar (ZIP)": "1",
    "2. Converter Word → PDFs e Unir em um Único PDF": "2",
    "3. Apenas Unir PDFs Existentes": "3",
    "4. Apenas Converter Word → PDFs Individuais (sem unir ou compactar)": "4"
}
opcao_escolhida = st.radio(
    "Selecione uma das opções:",
    list(opcoes.keys()),
    label_visibility="collapsed"
)

# --- PASSO 2: NOMEAR O ARQUIVO FINAL ---
chosen_option_number = opcoes[opcao_escolhida]
default_filename = ""
if chosen_option_number == "1":
    default_filename = "documentos_convertidos.zip"
elif chosen_option_number in ["2", "3"]:
    default_filename = "documentos_unidos.pdf"

output_filename = ""
# O campo de nome só aparece para as opções que geram um único arquivo.
if chosen_option_number in ["1", "2", "3"]:
    st.subheader("2. Dê um nome ao arquivo final")
    output_filename = st.text_input(
        "Nome do arquivo:",
        value=default_filename,
        label_visibility="collapsed"
    )

# --- PASSO 3: FAZER UPLOAD DOS ARQUIVOS ---
st.subheader("3. Envie seus arquivos")
uploaded_files = st.file_uploader(
    "Selecione os arquivos (.doc, .docx ou .pdf)",
    type=["doc", "docx", "pdf"],
    accept_multiple_files=True,
    label_visibility="collapsed"
)

st.divider()

# --- BOTÃO DE EXECUÇÃO ---
executar = st.button("🚀 Executar Operação")

if executar:
    # Validações antes de iniciar o processo
    if chosen_option_number in ["1", "2", "3"] and not output_filename.strip():
        st.error("ERRO: Por favor, forneça um nome para o arquivo de saída no Passo 2.")
        st.stop()
    if not uploaded_files:
        st.warning("ATENÇÃO: Por favor, envie pelo menos um arquivo no Passo 3 para continuar.")
        st.stop()

    with st.spinner("Processando, aguarde..."):
        # Criar diretório temporário
        temp_dir = tempfile.TemporaryDirectory()
        temp_path = Path(temp_dir.name)

        for file in uploaded_files:
            dest = temp_path / file.name
            with open(dest, "wb") as f:
                f.write(file.getbuffer())

        # Encontre e copie o script doc_pdf.py para o diretório temporário
        source_script_path = Path(__file__).parent / "doc_pdf.py"
        if source_script_path.exists():
            shutil.copy(source_script_path, temp_path)
        else:
            st.error("Erro crítico: O arquivo doc_pdf.py não foi encontrado no repositório.")
            st.stop()

        # Executar o script original com subprocess
        command = ["python", "doc_pdf.py"]
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=temp_path
        )

        # Enviar entrada (a opção escolhida e o nome do arquivo) ao script
        stdout_buffer = io.StringIO()
        process.stdin.write(opcoes[opcao_escolhida] + "\n")
        if chosen_option_number in ["1", "2", "3"]:
            process.stdin.write(output_filename + "\n")
        process.stdin.flush()

        # Exibe o status fora do expander e a área de log dentro
        progress_placeholder = st.empty()
        log_expander = st.expander("📜 Ver logs de execução...")
        log_text_area = log_expander.empty()
        
        while True:
            line = process.stdout.readline()
            if not line:
                break
            stdout_buffer.write(line)
            progress_placeholder.info(f"Processando... {line.strip()}")
            log_text_area.text_area("Log:", value=stdout_buffer.getvalue(), height=300)
        
        process.wait()
        progress_placeholder.success("✅ Processo concluído!")
        
        st.subheader("Resultados:")
        
        outputs = []

        if chosen_option_number == "1":
            final_path = temp_path / output_filename
            if final_path.exists(): outputs = [final_path]
        elif chosen_option_number in ["2", "3"]:
            final_path = temp_path / output_filename
            if final_path.exists(): outputs = [final_path]
        elif chosen_option_number == "4":
            individual_pdf_dir = temp_path / "temp_pdfs_individuais"
            if individual_pdf_dir.is_dir():
                outputs = list(individual_pdf_dir.glob("*.pdf"))
        
        if outputs:
            st.balloons()
            st.success("Seus arquivos estão prontos! O download iniciará automaticamente.")
            
            for out in outputs:
                with open(out, "rb") as f:
                    file_bytes = f.read()
                
                b64_file = base64.b64encode(file_bytes).decode()
                file_name = out.name
                
                unique_id = f"auto-download-link-{re.sub(r'[^a-zA-Z0-9]', '', file_name)}"

                js_download_code = f"""
                    <html>
                        <body>
                            <a href="data:application/octet-stream;base64,{b64_file}" download="{file_name}" id="{unique_id}" style="display:none;"></a>
                            <script>
                                setTimeout(function() {{
                                    document.getElementById('{unique_id}').click();
                                }}, 800);
                            </script>
                        </body>
                    </html>
                """
                st.html(js_download_code)

                st.download_button(
                    label=f"📥 Baixar {file_name} (se não iniciar)",
                    data=file_bytes,
                    file_name=file_name,
                    key=f"download_{file_name}" 
                )
        else:
            st.warning("Nenhum arquivo final encontrado. Verifique os logs acima para entender o motivo.")
        
        temp_dir.cleanup()

