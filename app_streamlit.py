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

st.set_page_config(page_title="Conversor DOC/PDF", page_icon="📄", layout="centered")

st.title("📄 Conversor e Organizador de Documentos")
st.divider()

# Upload de arquivos
uploaded_files = st.file_uploader(
    "Envie seus arquivos (.doc, .docx ou .pdf)",
    type=["doc", "docx", "pdf"],
    accept_multiple_files=True
)

# Seleção de opções
st.subheader("Escolha as operações desejadas:")
opcoes = {
    "1. Converter Word → PDFs Individuais e Compactar (ZIP)": "1",
    "2. Converter Word → PDFs e Unir em um Único PDF": "2",
    "3. Apenas Unir PDFs Existentes": "3",
    "4. Apenas Converter Word → PDFs Individuais (sem unir ou compactar)": "4"
}

opcao_escolhida = st.radio(
    "Selecione uma opção:",
    list(opcoes.keys())
)

executar = st.button("🚀 Executar Operação")

if executar:
    if not uploaded_files:
        st.warning("Por favor, envie pelo menos um arquivo para continuar.")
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

        # Enviar entrada (a opção escolhida) ao script
        stdout_buffer = io.StringIO()
        process.stdin.write(opcoes[opcao_escolhida] + "\n")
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
        
        # --- LÓGICA PARA ENCONTRAR OS ARQUIVOS E INICIAR DOWNLOAD AUTOMÁTICO ---
        st.subheader("Resultados:")
        
        chosen_option_number = opcoes[opcao_escolhida]
        outputs = []

        if chosen_option_number == "1":
            # Opção 1: Procura apenas pelo arquivo ZIP final.
            outputs = list(temp_path.glob("*.zip"))
        elif chosen_option_number in ["2", "3"]:
            # Opções 2 e 3: Procura apenas pelo PDF unido final.
            merged_pdf_path = temp_path / "documentos_unidos.pdf"
            if merged_pdf_path.exists():
                outputs = [merged_pdf_path]
        elif chosen_option_number == "4":
            # Opção 4: Procura por todos os PDFs individuais na subpasta de resultados.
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
                
                # JavaScript para acionar o download automático
                js_download_code = f"""
                    <html>
                        <body>
                            <a href="data:application/octet-stream;base64,{b64_file}" download="{file_name}" id="auto-download-link" style="display:none;"></a>
                            <script>
                                setTimeout(function() {{
                                    document.getElementById('auto-download-link').click();
                                }}, 500);
                            </script>
                        </body>
                    </html>
                """
                
                st.html(js_download_code)

                # Botão de download manual como alternativa
                st.download_button(
                    label=f"📥 Baixar {file_name} (se não iniciar)",
                    data=file_bytes,
                    file_name=file_name,
                    key=f"download_{file_name}" 
                )
        else:
            st.warning("Nenhum arquivo final encontrado. Verifique os logs acima para entender o motivo.")
        
        # Bloco de depuração, útil para verificar o que foi criado
        with st.expander("🔍 Conteúdo do diretório de processamento (para depuração)"):
            if temp_path.exists():
                st.write([str(p.relative_to(temp_path)) for p in temp_path.rglob("*")])
            else:
                st.write("Diretório temporário não encontrado.")

        temp_dir.cleanup()

